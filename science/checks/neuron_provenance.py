"""P2-NEURON (task BIO-01): World 12's cells are sampled reconstructions, not a measured circuit.

 1. Every one of the drawn cells can be traced to the NeuroMorpho.Org reconstruction it was made from (id, name,
    archive), with the scaling and mirroring applied.
 2. Every archive used is credited.
 3. The page's text: every passage that mentions connections, synapses or wiring is listed for a human to confirm it
    describes cited literature, not connectivity of the drawn cells (the page draws no connections)."""
import json, re, html
from common import find, record, run, REPO

def main():
    app = find('appdata'); f = app / 'w12_ctx.json'; meta = json.loads(f.read_text())
    n = meta['nCells']; src = meta.get('cellSource')
    traced = src is not None and len(src) == n and all(isinstance(s[0], int) and s[1] for s in src)
    archives_used = sorted({s[2] for s in src}) if src else []
    credited = sorted({c['ar'] for c in meta.get('credits', [])})
    missing_credit = [a for a in archives_used if a not in credited]
    about = REPO / 'source/web-within/src/about.html'
    t = html.unescape(re.sub(r'<[^>]+>', ' ', about.read_text()))
    ctx = [re.sub(r'\s+', ' ', t[max(0, m.start() - 160):m.end() + 160]) for m in re.finditer(r'connect|synap|wiring|wired|circuit', t, re.I)]
    res = {'cells_drawn': n, 'source_entries': len(src) if src else 0, 'distinct_reconstructions': len({s[0] for s in src}) if src else 0,
           'archives_used': archives_used, 'archives_missing_from_credits': missing_credit,
           'mirrored_cells': sum(1 for s in src if s[4]) if src else None,
           'scale_applied_range': [min(s[3] for s in src), max(s[3] for s in src)] if src else None,
           'text_passages_for_review': ctx}
    print(json.dumps({k: v for k, v in res.items() if k != 'text_passages_for_review'}, indent=1)); print(len(ctx), 'passages to review')
    ok = traced and not missing_credit
    record('P2-NEURON', ['BIO-01'], 'PASS' if ok else 'FAIL',
           (f"{n} drawn cells {'each traced' if traced else 'NOT individually traceable'} to their NeuroMorpho.Org source "
            f"({res['distinct_reconstructions']} reconstructions, {res['mirrored_cells']} mirrored); archives missing from credits: {missing_credit or 'none'}; "
            f"{len(ctx)} text passages mention connections/synapses (listed for review)"),
           res, inputs=[f, about], tolerance='every drawn cell traced; every archive credited',
           limitations=['Whether each text passage is appropriate is a human judgement; they are listed, not scored.',
                        'Cells are reused, rescaled and mirrored; they are not one person\'s cortex and no connectivity is modelled.'])

run('P2-NEURON', ['BIO-01'], main)
