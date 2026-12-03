"""W4-05-PHONE (task W4-05): the Sgr A* page as a phone and an iPad show it, before and after the fix of 4 Dec 2026.

Abhishek, 4 Dec 2026, 02:50 IST, with a phone screenshot of the "Up close" view: "it's not even a black hole". Reproduced
here headless (Chromium, SwiftShader) at 412 x 915 CSS pixels with a mobile user agent: the build of commit 0242b68.
Causes found: the field of view was 52 degrees vertically, so a portrait phone saw only 24 degrees across and the ring
filled the width; the illustrative turbulence (on by default) drew radial spokes; the compressed brightness scale (the
default up close) lifted the faint gas in front of the shadow; a sub-pixel star layer and the chord of the last ray step
drew sand and rings; buttons overlapped on narrow screens.
Fix: the field of view is 64 degrees across the shorter side; the camera starts 30 GM/c^2 out; linear brightness (as the
EHT's images) by default, "Faint gas" switches the compressed scale on; turbulence off by default and redrawn as trailing
spirals; two layers of point-like stars, each escaped ray's direction from its tangent plus the weak-field bending still
to come; two scrolling button rows on phones. The physics of the rays and the gas is unchanged (P2-BH-GPU re-run).
INFO: screenshots, no pass mark; the reader judges them. The gas model's lopsided ring (P2-BH-EHT FAIL) is not fixed here."""
import json, os, pathlib, shutil, subprocess, sys, tempfile, time
from common import record, run, REPO

EVD = REPO / 'science' / 'evidence' / 'W4-05-PHONE'
WEB = REPO / 'source' / 'sgra' / 'web'
BEFORE = '0242b68'
SHOT = r'''
import asyncio, json, sys, time
from playwright.async_api import async_playwright
url, out, W, H, mobile = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4]), sys.argv[5] == '1'
UA = 'Mozilla/5.0 (Linux; Android 14; Pixel 8) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Mobile Safari/537.36'
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path='/usr/bin/google-chrome', args=['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist', '--no-sandbox'])
        ctx = await b.new_context(viewport={'width': W, 'height': H}, is_mobile=mobile, has_touch=mobile, **({'user_agent': UA} if mobile else {}))
        pg = await ctx.new_page(); errs = []
        pg.on('pageerror', lambda e: errs.append(str(e)))
        t0 = time.time(); await pg.goto(url, wait_until='load')
        while time.time() - t0 < 600:
            if await pg.evaluate('() => window.__probe ? window.__probe().acc_count : -1') >= 1: break
            await pg.wait_for_timeout(1000)
        await pg.wait_for_timeout(800); await pg.screenshot(path=out)
        pr = await pg.evaluate('() => window.__probe()')
        print(json.dumps({'seconds': round(time.time() - t0, 1), 'page_errors': errs, 'nan': pr['acc']['nan'], 'Tref_K': pr['Tref']}))
        await b.close()
asyncio.run(main())
'''


def build(page_html, glsl, out):
    """build.py with a given page and shader (the old ones come from git)"""
    tmp = pathlib.Path(tempfile.mkdtemp()); (tmp / 'page.html').write_text(page_html); (tmp / 'kerr_glsl.js').write_text(glsl)
    shutil.copy(WEB / 'build.py', tmp / 'build.py')
    src = (tmp / 'build.py').read_text().replace("REPO = HERE.parents[2]", f"REPO = pathlib.Path({str(REPO)!r})")
    (tmp / 'build.py').write_text(src)
    subprocess.run([sys.executable, str(tmp / 'build.py'), str(out)], check=True, capture_output=True)
    return out / 'index.html'


def shoot(page, query, png, w, h, mobile):
    script = pathlib.Path(tempfile.mkdtemp()) / 'shot.py'; script.write_text(SHOT)
    r = subprocess.run([sys.executable, str(script), f'file://{page}?test{query}', str(png), str(w), str(h), '1' if mobile else '0'],
                       capture_output=True, text=True, timeout=900)
    return json.loads(r.stdout.strip().splitlines()[-1])


def main():
    EVD.mkdir(parents=True, exist_ok=True)
    stamp = time.strftime('%Y%m%dT%H%M%S', time.gmtime())
    old = build(subprocess.run(['git', 'show', f'{BEFORE}:source/sgra/web/page.html'], cwd=REPO, capture_output=True, text=True, check=True).stdout,
                subprocess.run(['git', 'show', f'{BEFORE}:source/sgra/web/kerr_glsl.js'], cwd=REPO, capture_output=True, text=True, check=True).stdout,
                pathlib.Path(tempfile.mkdtemp()))
    new = build((WEB / 'page.html').read_text(), (WEB / 'kerr_glsl.js').read_text(), pathlib.Path(tempfile.mkdtemp()))
    views = [('before_phone_upclose', old, '', 412, 915, True),
             ('after_phone_upclose', new, '', 412, 915, True),
             ('after_phone_from_earth', new, '&mode=far', 412, 915, True),
             ('after_phone_eht', new, '&mode=eht', 412, 915, True),
             ('after_phone_turbulence', new, '&turb=1', 412, 915, True),
             ('after_ipad_upclose', new, '', 1180, 820, False)]
    res, files = {}, []
    for name, page, q, w, h, mob in views:
        png = EVD / f'{stamp}_{name}.png'
        res[name] = dict(shoot(page, q, png, w, h, mob), viewport=[w, h], mobile=mob, query=q)
        files.append(png)
    ok = all(not v['page_errors'] and not v['nan'] for v in res.values())
    record('W4-05-PHONE', ['W4-05'], 'INFO',
           f'the reported phone view reproduced (build {BEFORE}) and the fixed page rendered in five views; '
           f'{"no page errors or NaN" if ok else "PAGE ERRORS OR NaN: see results"}', res,
           inputs=[WEB / 'page.html', WEB / 'kerr_glsl.js'] + files,
           limitations=['Software rendering (SwiftShader), not a phone or iPad GPU; Abhishek\'s devices are the real test.',
                        'Screenshots after one full-resolution pass (no jittered accumulation): edges are slightly rougher than on a device left still.',
                        'The gas model is unchanged: its ring is too lopsided for the EHT (P2-BH-EHT FAIL, W4-06).'],
           notes=[__doc__.split('\n\n')[0]])


run('W4-05-PHONE', ['W4-05'], main)
