import re, json, os, sys, html
from playwright.sync_api import sync_playwright
R = "/home/claude/SOLIE"
css = open(f"{R}/style.css").read()
strip = re.search(r"\.strip\{[^}]*\}", css).group(0)
S = json.loads(open(f"{R}/data.js").read()[len("window.SOLIE="):-2])
UI, LANGS = S["ui"], S["langs"]
os.makedirs(f"{R}/og", exist_ok=True)
TPL = """<!doctype html><html lang="{l}" dir="{d}"><meta charset="utf-8"><style>
*{box-sizing:border-box;margin:0}
body{width:1200px;height:630px;overflow:hidden;color:#f3e9d2;font-family:"OC",system-ui,"Noto Sans","Noto Sans Devanagari","Noto Sans Bengali","Noto Sans Tamil","Noto Sans Telugu","Noto Sans Kannada","Noto Sans Malayalam","Noto Sans Oriya","Noto Sans Gujarati","Noto Sans Gurmukhi","Noto Sans Arabic","Noto Sans Hebrew","Noto Sans Armenian","Noto Sans Ol Chiki",sans-serif;
background:radial-gradient(circle at 50% 55%,#5b5148 0,#2b3a67 55%,#14213d 100%);position:relative}
@@STRIP@@
.top,.bot{position:absolute;left:0;right:0;height:34px}.top{top:0}.bot{bottom:0}
@font-face{font-family:"OC";src:url("file:///tmp/fonts/node_modules/@fontsource/noto-sans-ol-chiki/files/noto-sans-ol-chiki-ol-chiki-700-normal.woff2")}
.wrap{position:absolute;top:34px;bottom:34px;left:70px;right:70px;display:flex;flex-direction:column;justify-content:center;gap:18px}
h1{font-family:Georgia,"DejaVu Serif",serif;font-size:132px;letter-spacing:.06em;line-height:1}
.t{color:#e0a526;font-family:"OC",Georgia,"DejaVu Serif","Noto Serif",serif;line-height:1.25;font-size:56px;max-width:1040px}
.f{display:flex;align-items:center;gap:20px;font-size:28px;margin-top:10px}
.p{border:2px solid #e0a526;border-radius:40px;padding:6px 22px;font-weight:700}
.u{opacity:.85;direction:ltr}
</style><body>
<div class="strip top"></div><div class="strip bot"></div>
<div class="wrap"><h1>SOLIE</h1><div class="t" id="t">{tag}</div>
<div class="f"><span class="p">🌐 {name}</span><span class="u">solie.chiuta.ro{path}</span></div></div>
<script>const t=document.getElementById('t');let s=56;while(t.scrollHeight>t.clientHeight+1||t.getBoundingClientRect().height>200){s-=2;t.style.fontSize=s+'px';if(s<26)break}</script>
</body></html>""".replace("@@STRIP@@", strip.replace("height:34px;",""))
with sync_playwright() as p:
    b = p.chromium.launch(executable_path="/usr/bin/google-chrome", args=["--no-sandbox"])
    pg = b.new_page(viewport={"width": 1200, "height": 630})
    for l, name in LANGS:
        d = "rtl" if l in ("yi", "ur") else "ltr"
        h = TPL.replace("{l}", l).replace("{d}", d).replace("{tag}", html.escape(UI[l]["tagline"])).replace("{name}", html.escape(name)).replace("{path}", "" if l == "en" else "/" + l + "/").replace("{n}", str(len(LANGS)))
        open('/tmp/og_tmp.html','w').write(h); pg.goto('file:///tmp/og_tmp.html'); pg.wait_for_timeout(120)
        pg.screenshot(path=f"{R}/og/{l}.jpg", type="jpeg", quality=82)
print("og", len(LANGS))
