"""P2-PILOTB-IDA (NOV-03): the TESS-W monthly files from the UCM share (Aug 2020 - Dec 2025) that pilot B uses.

Inputs are staged copies from the Mac (CW_PILOT_B overrides the folder): tess_ida/index.tsv (one row per file: size,
SHA-256 of the raw file, gzipped size), tess_ida/listing.tsv (the share's own list), stations.csv (the 211 frozen
stations) and tess_ida/verify_20261210.json, written on the Mac by re-reading every gzipped file, hashing its
decompressed bytes and comparing with the index and the listing. The share's address is private and is not recorded.
Verdict PASS if every wanted file is indexed once, sizes match the listing, and the Mac's re-read found no missing,
corrupt or mismatched file; coverage of the stations is INFO."""
import os, re, csv, json, collections, pathlib
from common import record, REPO

D = pathlib.Path(os.environ.get('CW_PILOT_B', '/mnt/user-data/uploads/pilot_B'))
idx = [l.split('\t') for l in open(D / 'tess_ida/index.tsv').read().splitlines()[1:]]
lst = {l.split('\t')[0]: int(l.split('\t')[1]) for l in open(D / 'tess_ida/listing.tsv').read().splitlines()[1:]}
names = {r['name'] for r in csv.DictReader(open(D / 'stations.csv'))}
ver = json.load(open(D / 'tess_ida/verify_20261210.json'))
want = set()
share_months = collections.defaultdict(list)
for p in lst:
    m = re.match(r'([^/]+)/\1_(\d{4})-(\d{2})\.dat$', p)
    if m:
        share_months[m.group(1)].append((int(m.group(2)), int(m.group(3))))
        if m.group(1) in names and (int(m.group(2)), int(m.group(3))) >= (2020, 8) and int(m.group(2)) <= 2025:
            want.add(p)
want.add('geolist.csv')
paths = collections.Counter(r[0] for r in idx)
dups = [p for p, c in paths.items() if c > 1]
size_bad = [r[0] for r in idx if lst.get(r[0]) != int(r[1])]
missing_from_index = sorted(want - set(paths))
got_st = {p.split('/')[0] for p in paths if '/' in p}
early = [n for n in names if n in share_months and n not in got_st]
ok = (not dups and not size_bad and not missing_from_index and ver['ok'] == ver['rows'] == len(idx)
      and not ver['missing'] and not ver['bad_gz'] and not ver['sha_mismatch'] and not ver['size_mismatch'] and not ver['strays'])
per_year = collections.Counter(re.search(r'_(\d{4})-', p).group(1) for p in paths if p.endswith('.dat'))
record('P2-PILOTB-IDA', ['NOV-03', 'PILOT-B'], 'PASS' if ok else 'FAIL',
       f"{len(idx)} files indexed once each ({ver['raw_bytes'] / 1e9:.2f} GB raw, {ver['gz_bytes'] / 1e9:.2f} GB kept); "
       f"the Mac's re-read: {ver['ok']} of {ver['rows']} decompress and match size and SHA-256; "
       f"{len(got_st)} of {len(names)} stations have files after July 2020",
       {'files_indexed': len(idx), 'duplicates_in_index': len(dups), 'size_mismatches_vs_listing': len(size_bad),
        'wanted_not_indexed': missing_from_index[:20], 'mac_reread': ver, 'files_per_year': dict(sorted(per_year.items())),
        'stations_with_ida_files': len(got_st), 'stations_on_share_ending_before_aug_2020_INFO': len(early),
        'latest_month_of_those_INFO': '-'.join(map(str, max(max(share_months[n]) for n in early))) if early else None,
        'stations_not_on_share_INFO': len([n for n in names if n not in share_months]),
        'note_INFO': 'Two copies of get_ida.sh ran together from about 09:10 UTC on 10 Dec; the index then held 6,473 rows for 4,389 files (identical sizes and hashes for every repeated path) and was de-duplicated, the original kept as index_before_dedup_20261210.tsv.'},
       inputs=[D / 'tess_ida/index.tsv', D / 'tess_ida/listing.tsv', D / 'stations.csv', D / 'tess_ida/verify_20261210.json'],
       tolerance='every wanted file present once, sizes equal to the listing, every decompressed file equal to its recorded SHA-256',
       limitations=['the re-read compares with hashes taken at download; the share publishes no checksums of its own',
                    'stations that stopped before August 2020 rely on the Zenodo files (P2-PILOTB-DATA)'])
