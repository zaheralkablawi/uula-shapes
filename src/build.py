# UULA Shapes — builds ../build/app.html from app.template.html (adds the UULA Sans font and the icon).
#   cd src && python3 build.py
import pathlib
S = pathlib.Path(__file__).parent
B = S.parent / 'build'; B.mkdir(exist_ok=True)
ICON = (S / 'icon.svg').read_text(encoding='utf8').strip()
inner = ICON[ICON.index('>') + 1: ICON.rindex('</svg>')]
t = (S / 'app.template.html').read_text(encoding='utf8')
assert t.count('/*FONT*/') == 1 and t.count('<!--ICON-->') == 1
t = t.replace('/*FONT*/', (S / 'font.css').read_text(encoding='utf8')).replace('<!--ICON-->', inner)
(B / 'app.html').write_text(t, encoding='utf8')
for f in ['taskpane.html', 'UULA-Shapes.xml']:
    (B / f).write_text((S / f).read_text(encoding='utf8'), encoding='utf8')
# toolbar icons (PNG) from icon.svg, when Playwright is available
try:
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        br = p.chromium.launch(executable_path='/usr/bin/google-chrome')
        pg = br.new_page()
        for n in (16, 32, 64, 80, 128):
            pg.set_viewport_size({'width': n, 'height': n})
            pg.set_content(f'<body style="margin:0;background:transparent">{ICON.replace("<svg", f"<svg width=\"{n}\" height=\"{n}\"", 1)}</body>')
            pg.screenshot(path=str(B / f'icon-{n}.png'), omit_background=True)
        br.close()
except Exception as e:
    print('icons skipped:', e)
print('build/app.html', len(t))
