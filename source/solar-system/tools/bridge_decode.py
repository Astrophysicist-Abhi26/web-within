"""Reassemble data sent from the built-in browser in parts: each javascript_tool result is 'Xnn|<base64 slice>' (optionally
'|PAD|xxx' at the end), saved by the harness as a tool-results JSON file. The joined text is 'name:base64' lines.
usage: bridge_decode.py PREFIX NPARTS OUTDIR [EXPECTED_TOTAL_CHARS]"""
import json, re, glob, os, base64, sys
D = '/root/.claude/projects/-home-claude/fa2e3cf1-4870-5d4d-bf56-6015666781ce/tool-results/'
pre, n, out = sys.argv[1], int(sys.argv[2]), sys.argv[3]
exp = int(sys.argv[4]) if len(sys.argv) > 4 else None
parts = {}
for f in sorted(glob.glob(D + 'mcp-remote-devices-Claude_Browser__javascript_tool-*.txt'), key=os.path.getmtime):
    try:
        t = json.load(open(f))[0]['text']
    except Exception:
        continue
    if not t.startswith('"' + pre): continue
    if 'truncated: content too large' in t: print('TRUNCATED', f); continue
    s = json.loads(t.split('\n\n(captured')[0])
    m = re.match(re.escape(pre) + r'(\d\d)\|', s)
    if not m: continue
    body = s[len(pre) + 3:]
    if '|PAD|' in body: body = body.split('|PAD|')[0]
    parts[int(m.group(1))] = body                      # the latest file wins
miss = [i for i in range(n) if i not in parts]
if miss: print('MISSING', miss); sys.exit(1)
allt = ''.join(parts[i] for i in range(n))
print('total', len(allt), 'expected', exp)
if exp and len(allt) != exp: print('LENGTH MISMATCH'); sys.exit(1)
os.makedirs(out, exist_ok=True)
for line in allt.split('\n'):
    if not line: continue
    k, v = line.split(':', 1)
    b = base64.b64decode(v); open(os.path.join(out, k + '.webp'), 'wb').write(b); print(k, len(b))
