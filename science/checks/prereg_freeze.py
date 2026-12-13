"""P2-PILOTB-FREEZE (task NOV-02): record the SHA-256 of every pre-registration before any fit that depends on it.

Run right after the commit that adds or amends a pre-registration; the evidence file then names that commit.
A later run that finds a different hash for a frozen file is a FAIL unless the file lists a dated amendment (a Markdown
file under '## Amendments'; a JSON file in its 'amendments' or 'errata' list, each with 'written'). Each file's first commit
is recorded too, since git dates the text independently of this check."""
import hashlib, json, glob, re, subprocess
from common import record, run, REPO

S = REPO / 'science'
FILES = [S / 'pilot_B' / 'PREREGISTRATION.md', *sorted((S / 'prereg').glob('*.json'))]

def main():
    res, ok = {}, True
    earlier = {}
    for f in sorted(glob.glob(str(S / 'evidence' / 'P2-PILOTB-FREEZE' / '*.json'))):
        for k, v in json.load(open(f))['results'].get('files', {}).items(): earlier.setdefault(k, v['sha256'])
    files = {}
    for f in FILES:
        rel = str(f.relative_to(REPO)); h = hashlib.sha256(f.read_bytes()).hexdigest()
        if f.suffix == '.md':
            amended = bool(re.search(r'^## Amendments\s+(?!None\.)\S', f.read_text(), re.M))
        else:                                                    # JSON pre-registrations list dated amendments and errata in the file
            j = json.loads(f.read_text()); amended = any(isinstance(a, dict) and a.get('written') for a in j.get('amendments', []) + j.get('errata', []))
        same = earlier.get(rel) in (None, h)
        first = subprocess.run(['git', '-C', str(REPO), 'log', '--diff-filter=A', '--format=%h %cI', '--', rel], capture_output=True, text=True).stdout.strip().splitlines()
        files[rel] = {'sha256': h, 'first_frozen_sha256': earlier.get(rel, h), 'unchanged_since_first_freeze': same, 'lists_amendment': amended,
                      'first_commit': first[-1] if first else None}
        ok &= same or amended
    res['files'] = files
    changed = [k for k, v in files.items() if not v['unchanged_since_first_freeze']]
    summary = (f"{len(files)} pre-registrations hashed; " + ('none changed since first frozen' if not changed else f"changed: {', '.join(changed)}"))
    record('P2-PILOTB-FREEZE', ['NOV-02', 'W4-02', 'W6-02'], 'PASS' if ok else 'FAIL', summary, res, inputs=FILES,
           tolerance='a frozen file keeps its first hash, or lists a dated amendment',
           limitations=['A hash proves the text did not change after this commit; it cannot prove what was looked at before it.'])

run('P2-PILOTB-FREEZE', ['NOV-02', 'W4-02', 'W6-02'], main)
