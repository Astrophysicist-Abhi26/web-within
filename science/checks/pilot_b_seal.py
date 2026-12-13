"""P2-PILOTB-SEAL (tasks NOV-02, DATA-04): pilot B's procedure step 2 (science/pilot_B/PREREGISTRATION.md, sections 4
and 7): the station split and the sealing of the primary test set T1, checked independently of the script that did it
(source/datasets/pilot_b_seal.py, run on the Mac).

Recomputes from the outputs: every name's group (SHA-256 of the name, as an integer, modulo 3; 0 = held-out); every IDA
file's set from its name and year (T1 = held-out x 2022-2025); that the sealed list is exactly the T1 files, each with
its SHA-256; that the Zenodo-era names are those of stations.csv. Reads no brightness value.

Verdict: PASS if the sealed files are exactly T1 by the rules, none is left outside and no other file was moved; FAIL
otherwise."""
import collections
import csv
import hashlib
import json

from common import REPO, find, record, run


def group(name):
    return int(hashlib.sha256(name.encode('utf-8')).hexdigest(), 16) % 3


def main():
    P = find('pilot_b')
    split = list(csv.DictReader(open(P / 'split_ida.tsv'), delimiter='\t'))
    sealed = list(csv.DictReader(open(P / 'sealed' / 'SEALED.tsv'), delimiter='\t'))
    rep = json.load(open(P / 'sealed' / 'seal_report.json'))
    index = [r for r in csv.DictReader(open(P / 'tess_ida' / 'index.tsv'), delimiter='\t') if r['path'].endswith('.dat')]
    stations = list(csv.DictReader(open(P / 'stations.csv')))
    want_set = lambda r: ('T1' if int(r['year']) >= 2022 else 'T2') if group(r['name']) == 0 else ('T3' if int(r['year']) >= 2022 else 'F')
    wrong_group = [r['path'] for r in split if int(r['group']) != group(r['name'])]
    wrong_set = [r['path'] for r in split if r['set'] != want_set(r)]
    t1 = {r['path'] for r in split if want_set(r) == 'T1'}
    sealed_paths = {r['path'] for r in sealed}
    idx = {r['path']: r for r in index}
    sha_mismatch = [r['path'] for r in sealed if idx.get(r['path'], {}).get('sha256') != r['raw_sha256']]
    names_zenodo = {s['name'] for s in stations}
    starts = collections.defaultdict(set)
    for r in split: starts[r['archive_name']].add(r['name'])
    res = {
        'files_in_index': len(index), 'files_in_split': len(split), 'files_per_set': dict(collections.Counter(want_set(r) for r in split)),
        'names_per_set': {s: len({r['name'] for r in split if want_set(r) == s}) for s in ('F', 'T1', 'T2', 'T3')},
        'group_recomputed_mismatches': wrong_group, 'set_recomputed_mismatches': wrong_set,
        'sealed': len(sealed_paths), 't1_by_rule': len(t1), 'sealed_not_t1': sorted(sealed_paths - t1), 't1_not_sealed': sorted(t1 - sealed_paths),
        'sealed_raw_sha256_vs_index_mismatch': sha_mismatch, 't1_left_outside_on_the_mac': rep.get('t1_left_outside'),
        'sealed_stored_bytes': sum(int(r['stored_bytes']) for r in sealed),
        'index_paths_missing_from_split': sorted(set(idx) - {r['path'] for r in split}),
        'ida_names_not_from_zenodo_or_a_move_INFO': sorted({n for a, ns in starts.items() for n in ns if n not in names_zenodo and '@' not in n and n != a}),
        'moves_in_ida_years_INFO': rep.get('moves_in_ida_years'), 'months_without_header_position_INFO': rep.get('months_without_header_position'),
        'zenodo_names_by_group_INFO': {g: sum(group(s['name']) == g for s in stations) for g in (0, 1, 2)},
        'sealed_utc': rep.get('sealed_utc'), 'sealed_tsv_sha256': rep.get('sealed_tsv_sha256'),
    }
    ok = not (wrong_group or wrong_set or res['sealed_not_t1'] or res['t1_not_sealed'] or sha_mismatch or rep.get('t1_left_outside')
              or res['index_paths_missing_from_split'])
    summary = (f"T1 sealed: {len(sealed_paths)} IDA files of {res['names_per_set']['T1']} held-out station names, 2022-2025 "
               f"({res['sealed_stored_bytes'] / 1e6:.0f} MB as stored), exactly the T1 files by the rules (recomputed: {len(t1)}), none left "
               f"outside; sets F {res['files_per_set'].get('F', 0)}, T2 {res['files_per_set'].get('T2', 0)}, T3 {res['files_per_set'].get('T3', 0)} files; "
               f"{len(rep.get('moves_in_ida_years') or [])} moves of more than 1 km found in the IDA headers")
    record('P2-PILOTB-SEAL', ['NOV-02', 'DATA-04'], 'PASS' if ok else 'FAIL', summary, res,
           inputs=[P / 'split_ida.tsv', P / 'sealed' / 'SEALED.tsv', P / 'sealed' / 'seal_report.json', P / 'tess_ida' / 'index.tsv',
                   P / 'stations.csv', REPO / 'source' / 'datasets' / 'pilot_b_seal.py', REPO / 'science' / 'pilot_B' / 'PREREGISTRATION.md'],
           tolerance='T1 = every IDA file whose station name (archive name, or archive name + move date for a move of more than 1 km) has '
                     'SHA-256 mod 3 = 0, in 2022-2025; sealed exactly, each with its SHA-256; nothing else moved (pre-registration, sections 4 and 7)',
           limitations=['A move inside a month is dated to the start of that month: a header gives one position per file.',
                        f"{rep.get('months_without_header_position')} IDA months carry no usable position in their header; they keep the current name, so a move first seen in such a month is missed.",
                        'The Zenodo files (to July 2020) are not split here: they hold fitting years only; code reading them must keep F (fitting names) and leave T2.',
                        'P2-PILOTB-IDA\'s re-read will now find the sealed files under sealed/tess_ida/, not under tess_ida/.'],
           notes=['Moving back to an earlier site is a move too: the rule gives each move a new name (stars382, stars383).',
                  'Only file headers were read, up to "# END OF HEADER".'])


run('P2-PILOTB-SEAL', ['NOV-02', 'DATA-04'], main)
