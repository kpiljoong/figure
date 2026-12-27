#!/usr/bin/env python3
"""Render a diagram the way it will be shown, measure it, and write light and dark PNGs.

Usage: render.py FILE [--fit PX] [--out DIR] [--svg OUT.svg] [--talk]
  FILE   .mmd/.mermaid (Mermaid), .svg, .html, or .md (each ```mermaid block).
         An explainer page made from assets/explainer.html is measured in every view it offers
         (each step, or each side of a comparison) on a laptop and on a 390 px phone, and
         photographed in each view in light mode, at its first view in dark mode, and on the phone.
         Any other page is also checked for its HTML text, and a deck (elements with class "slide")
         is photographed slide by slide.
  --svg  for an explainer: also write its figure as a standalone SVG (for a README) and measure that;
         OUT.light.svg and OUT.dark.svg are written beside it for a <picture> element.
  --talk for a page shown on a big screen: measured at 1920 px wide, and figure text under 20 px is
         an error, since a room reads it from several metres away.
  --fit  the width in px the figure is shown at. Wider figures are scaled down to it, as GitHub
         and slides do. Default: 770 for .md and for --svg (a GitHub README text column), natural width otherwise.

Prints one JSON line per diagram: the PNGs, the shown width, the smallest text in px at that width,
and the problems it measured, in light and in dark mode:
  errors    Mermaid syntax, text overlapping text, text outside the figure, text under 11 px,
            text with contrast under 3:1 against what is behind it; in a page or deck, HTML text
            overlapping text, cut off by its box or leaving its slide
  warnings  text spilling over the edge of its box
Exit code 1 if there is any error. Then look at the PNGs: the checks cannot see meaning or
arrows that point the wrong way.
A standalone .svg is shown as an image, as a README shows it: page CSS and currentColor do not reach it.
Needs Chrome, Chromium or Edge. Mermaid is loaded from cdn.jsdelivr.net, so Mermaid needs network.
"""
import argparse, html, json, os, re, shutil, subprocess, sys, tempfile
from concurrent.futures import ThreadPoolExecutor
from urllib.parse import quote

MERMAID = "https://cdn.jsdelivr.net/npm/mermaid@11.4.1/dist/mermaid.min.js"
MIN_TEXT_PX = 11
README_WIDTH = 770  # GitHub's README text column, inside the box's padding
HTML_WIDTH = 1360  # a laptop browser window
PHONE_WIDTH, PHONE_WINDOW = 390, 500  # headless Chrome will not open narrower than about 500 px
MAX_PIXELS = 1_200_000  # larger images get downscaled before a model sees them
BROWSERS = (
    "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
    "/Applications/Chromium.app/Contents/MacOS/Chromium",
    "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge",
    "google-chrome", "google-chrome-stable", "chromium", "chromium-browser", "microsoft-edge", "chrome",
)
LIGHT, DARK = ("light", "#ffffff", "#1f2328"), ("dark", "#0d1117", "#e6edf3")

# Measures every visible piece of text inside an <svg>; `scale` is shown size / drawn size.
CHECK = r"""
addEventListener('error',e=>{document.title='ERROR script: '+e.message});
const MIN=%d;
function rgb(s){const m=s&&String(s).match(/rgba?\(([^)]+)\)/);if(!m)return null;const p=m[1].split(/[ ,\/]+/).filter(Boolean).map(parseFloat);return p.length>3&&p[3]<0.4?null:p.slice(0,3)}
function lum(c){const f=v=>{v/=255;return v<=0.03928?v/12.92:Math.pow((v+0.055)/1.055,2.4)};return 0.2126*f(c[0])+0.7152*f(c[1])+0.0722*f(c[2])}
function ratio(a,b){const x=lum(a),y=lum(b);return (Math.max(x,y)+0.05)/(Math.min(x,y)+0.05)}
function hidden(el,top){for(let e=el;e&&e!==top.parentElement;e=e.parentElement){const c=getComputedStyle(e);if(c.display=='none'||c.visibility=='hidden'||+c.opacity==0)return true}return false}
function check(svg,scale,mode){
  const R=svg.getBoundingClientRect(),texts=[],out=[],tw=document.createTreeWalker(svg,NodeFilter.SHOW_TEXT);
  const area=b=>b.width*b.height,inside=(x,y,b)=>x>=b.left&&x<=b.right&&y>=b.top&&y<=b.bottom;
  const inter=(a,b)=>Math.max(0,Math.min(a.right,b.right)-Math.max(a.left,b.left))*Math.max(0,Math.min(a.bottom,b.bottom)-Math.max(a.top,b.top));
  const shapes=[...svg.querySelectorAll('rect,circle,ellipse,polygon,path')].map(e=>({b:e.getBoundingClientRect(),fill:rgb(getComputedStyle(e).fill),op:+getComputedStyle(e).fillOpacity,tag:e.tagName,dashed:getComputedStyle(e).strokeDasharray!='none'}));
  const pageBg=rgb(getComputedStyle(document.body).backgroundColor)||[255,255,255];
  let min=1e9;
  while(tw.nextNode()){const n=tw.currentNode,s=n.textContent.trim(),el=n.parentElement;
    if(!s||el.closest('style,title,desc,defs,marker,script'))continue;const badge=el.matches('.sequenceNumber');
    const cs=getComputedStyle(el);if(hidden(el,svg))continue;
    const g=document.createRange();g.selectNodeContents(n);const b=g.getBoundingClientRect();if(!b.width||!b.height)continue;
    const html=!!el.closest('foreignObject'),ctm=svg.getScreenCTM(),k=html?scale:(ctm?ctm.a:scale);
    const px=parseFloat(cs.fontSize)*k,t={s:s.slice(0,32),b,el};texts.push(t);if(!badge)min=Math.min(min,px);
    if(/Unsupported markdown/.test(s))out.push(['error','Mermaid could not render a label (a label starting like a Markdown list?): "'+t.s+'"']);
    if(!badge&&px<MIN-0.05)out.push(['error','text is '+px.toFixed(1)+' px at this width (min '+MIN+'): "'+t.s+'"']);
    const fg=badge?null:rgb(html?cs.color:cs.fill);if(fg){const cx=(b.left+b.right)/2,cy=(b.top+b.bottom)/2;
      const under=shapes.filter(x=>x.fill&&x.op>0.5&&x.tag!='path'&&inside(cx,cy,x.b)).sort((p,q)=>area(p.b)-area(q.b))[0];
      const r=ratio(fg,under?under.fill:pageBg);
      if(r<3)out.push(['error','text contrast '+r.toFixed(1)+':1 in '+mode+' mode (min 3:1): "'+t.s+'"'])}}
  for(let i=0;i<texts.length;i++){const a=texts[i];
    if(a.b.left<R.left-1||a.b.right>R.right+1||a.b.top<R.top-1||a.b.bottom>R.bottom+1)out.push(['error','text outside the figure: "'+a.s+'"']);
    for(let j=i+1;j<texts.length;j++){const c=texts[j];if(a.el.contains(c.el)||c.el.contains(a.el))continue;
      if(inter(a.b,c.b)>0.3*Math.min(area(a.b),area(c.b)))out.push(['error','text overlaps text: "'+a.s+'" / "'+c.s+'"'])}}
  const big=shapes.filter(x=>x.tag!='path'&&x.b.width>8&&x.b.height>8&&area(x.b)<area(R)*0.9),boxes=big.map(x=>x.b),solid=big.filter(x=>!x.dashed).map(x=>x.b);
  for(const t of texts){const cx=(t.b.left+t.b.right)/2,cy=(t.b.top+t.b.bottom)/2;
    const box=boxes.filter(b=>inside(cx,cy,b)).sort((p,q)=>area(p)-area(q))[0];
    if(box&&(t.b.left<box.left-1||t.b.right>box.right+1||t.b.top<box.top-1||t.b.bottom>box.bottom+1))out.push(['warning','text spills over the edge of its box: "'+t.s+'"']);
    else if(!box&&solid.some(b=>inter(t.b,b)>4))out.push(['warning','text runs into a box: "'+t.s+'"'])}
  return{min:+(min==1e9?0:min).toFixed(1),issues:out}
}
function fit(el,w){const s=FIT>0&&w>FIT?FIT/w:1;el.style.maxWidth='none';el.style.width=(w*s)+'px';el.style.height='auto';return s}
function natural(svg){const v=svg.viewBox.baseVal;return v&&v.width?v.width:svg.getBoundingClientRect().width}
function done(x){const r=document.getElementById('d');if(r){const b=r.getBoundingClientRect();x.w=Math.ceil(b.width);x.h=Math.ceil(b.height)}document.title='OK '+JSON.stringify(x)}
function fail(m){document.title='ERROR '+String(m).split('\n').slice(0,4).join(' | ')}
"""
CHECK_TEMPLATE, CHECK = CHECK, CHECK % MIN_TEXT_PX
TALK_WIDTH, TALK_MIN_PX = 1920, 20  # a 1080p screen seen from the back of a room

PAGE = """<!DOCTYPE html><html><head><meta charset="utf-8"><style>
:root{{color-scheme:{scheme}}} html,body{{margin:0;background:{bg};color:{fg}}}
#d{{display:inline-block;padding:16px}} #d img{{display:block}}</style></head>
<body><div id="d">{body}</div><script>const FIT={fit};const MODE='{scheme}';{check}</script>{script}</body></html>"""

MERMAID_RUN = """<script src="%s"></script><script>
mermaid.initialize({startOnLoad:false,theme:MODE=='dark'?'dark':'default',securityLevel:'strict'});
const src=document.getElementById('src');
mermaid.parse(src.textContent).then(()=>mermaid.run({nodes:[src]})).then(()=>{
  const svg=document.querySelector('#d svg'),w=natural(svg),s=fit(svg,w);
  done(Object.assign({natural:Math.round(w)},check(svg,s,MODE)))
}).catch(e=>fail(e.message||e));
</script>""" % MERMAID
# A standalone .svg: measured inline, with ink forced to black as an <img> would leave it,
# and photographed as an <img>.
SVG_MEASURE = """<script>addEventListener('load',()=>{const svg=document.querySelector('#d svg');if(!svg)return fail('no <svg> element');
const w=natural(svg),s=fit(svg,w);done(Object.assign({natural:Math.round(w)},check(svg,s,MODE)))})</script>"""
SVG_SHOT = """<script>addEventListener('load',()=>{const i=document.querySelector('#d img');fit(i,i.naturalWidth);done({})})</script>"""
# An HTML page: wait for the figure kit (if any) to settle, then measure every view it offers.
# A page without the kit ignores ?frame=, so the phone width is set on <html>, and a page wider than it is reported.
FRAME = """const FRAME_W=+(new URLSearchParams(location.search).get('frame')||0);
if(FRAME_W&&!document.getElementById('figure-spec')){document.documentElement.style.width=FRAME_W+'px';document.body.style.margin=getComputedStyle(document.body).margin}"""

# Text set in HTML (a page or a deck without the kit): lines on top of each other, lines cut off by a
# box that hides its overflow, and lines outside their slide. Fixed and sticky bars are left out: they
# cover the page by design.
HTML_TEXT = """function checkText(){const out=[],lines=[],slides=[...document.querySelectorAll('.slide')];
const at=e=>{const i=slides.indexOf(e.closest('.slide'));return i<0?'':'slide '+(i+1)+': '},q=t=>'"'+(t.length>40?t.slice(0,40)+'...':t)+'"';
const w=document.createTreeWalker(document.body,NodeFilter.SHOW_TEXT);
for(let n;n=w.nextNode();){const t=n.data.trim().replace(/\\s+/g,' '),e=n.parentElement;
  if(!t||e.closest('svg,script,style,noscript,template,[aria-hidden=true]')||!e.checkVisibility({checkOpacity:true,checkVisibilityCSS:true}))continue;
  let bar=false,boxes=[],scroll=false;
  for(let o=e;o&&o!==document.body;o=o.parentElement){const c=getComputedStyle(o);if(c.position==='fixed'||c.position==='sticky'){bar=true;break}
    if(/auto|scroll/.test(c.overflowX+c.overflowY))scroll=true;
    if(!scroll&&c.display!=='inline'&&/hidden|clip/.test(c.overflowX+c.overflowY)&&c.textOverflow!=='ellipsis')boxes.push(o)}
  if(bar)continue;const g=document.createRange();g.selectNodeContents(n);
  const rs=[...g.getClientRects()].filter(b=>b.width>2&&b.height>4);if(!rs.length)continue;
  if(boxes.some(o=>{const b=o.getBoundingClientRect();return b.width<4||b.height<4}))continue;
  const slide=e.closest('.slide'),S=slide&&slide.getBoundingClientRect();let said=false;
  for(const b of rs){const pad=b.height*.22,l={n,e,t,slide,x:b.left,y:b.top+pad,r:b.right,b:b.bottom-pad};lines.push(l);if(said)continue;
    const beyond=o=>l.x<o.left-3||l.r>o.right+3||l.y<o.top-1||l.b>o.bottom+1;
    if(S&&beyond(S)){out.push(['error',at(e)+'text leaves the slide: '+q(t)]);said=true}
    else if(boxes.some(o=>beyond(o.getBoundingClientRect()))){out.push(['error',at(e)+'text is cut off by its box: '+q(t)]);said=true}}}
lines.sort((a,b)=>a.y-b.y);const pairs=new Set();
for(let i=0;i<lines.length;i++)for(let j=i+1;j<lines.length&&lines[j].y<lines[i].b;j++){const a=lines[i],b=lines[j];if(a.n===b.n||a.slide!==b.slide)continue;
  const ox=Math.min(a.r,b.r)-Math.max(a.x,b.x),oy=Math.min(a.b,b.b)-Math.max(a.y,b.y);
  if(ox>3&&oy>2&&oy>.25*Math.min(a.b-a.y,b.b-b.y)){const k=at(a.e)+'text overlaps text: '+q(a.t)+' / '+q(b.t);if(!pairs.has(k)){pairs.add(k);out.push(['error',k])}}}
return out}"""

HTML_MEASURE = """<script>addEventListener('load',async()=>{try{const F=window.figureKit;if(F&&F.ready)await F.ready;
const st=document.createElement('style');st.textContent='*,*::before,*::after{transition:none!important}';document.head.appendChild(st);
const views=F?F.views():[{}],r={min:1e9,issues:[],views},seen=new Set();
for(const v of views){if(F)F.show(v);const tag=!F?'':v.side!=null?'side '+(v.side+1)+': ':v.beat?'step '+v.beat+': ':'overview: ';
  for(const s of [...document.querySelectorAll('svg')].filter(s=>s.getBoundingClientRect().width>40)){const c=check(s,1,MODE);
    r.min=Math.min(r.min,c.min);for(const[l,m]of c.issues)if(!seen.has(m)){seen.add(m);r.issues.push([l,tag+m])}}}
if(F)F.show(views[0]);else{r.issues.push(...checkText());r.slides=document.querySelectorAll('.slide').length}if(r.min==1e9)r.min=0;const VEN=(document.getElementById('figure')||{}).dataset||{};if(FRAME_W&&F)for(const pl of document.querySelectorAll('.fk-plate'))if(pl.scrollWidth>pl.clientWidth+4)r.issues.push([['page','doc'].includes(VEN.venue)?'error':'warning','the figure is '+pl.scrollWidth+' px wide on a '+FRAME_W+' px phone and needs a sideways swipe: use fewer columns (two at most), shorter labels or notes, or a second figure']);if(FRAME_W&&!F){let far=0,who='';for(const e of document.body.querySelectorAll('*')){if(e.closest('svg')&&e.tagName!=='svg')continue;let o=e.parentElement,clip=false;for(;o&&o!==document.body;o=o.parentElement){const ov=getComputedStyle(o).overflowX;if(ov!=='visible'){clip=true;break}}if(clip)continue;const rt=e.getBoundingClientRect().right;if(rt>far){far=rt;who=e.tagName.toLowerCase()}}
  if(far>FRAME_W+2)r.issues.push(['error','a '+who+' reaches '+Math.round(far)+' px on a '+FRAME_W+' px phone, so the page scrolls sideways'])}r.h=Math.ceil(document.documentElement.scrollHeight);r.settings=F?F.settings():null;
document.title='OK '+JSON.stringify(r)}catch(e){fail(e.message||e)}})</script>"""
SVG_EXPORT = """<script>addEventListener('load',async()=>{try{const F=window.figureKit;if(!F||!F.exportSVG)return fail('this page has no figure kit');
await F.ready;F.show(F.views()[0]);document.title='OK '+JSON.stringify({svg:F.exportSVG(),light:F.exportSVG('light'),dark:F.exportSVG('dark')})}catch(e){fail(e.message||e)}})</script>"""


def browser():
    for b in BROWSERS:
        path = b if os.path.isabs(b) else shutil.which(b)
        if path and os.path.exists(path):
            return path
    sys.exit("render.py: no Chrome, Chromium or Edge found; open the file in a browser and look at it instead")


def chrome(exe, url, *extra):
    cmd = [exe, "--headless=new", "--disable-gpu", "--hide-scrollbars", "--virtual-time-budget=8000", *extra, url]
    return subprocess.run(cmd, capture_output=True, text=True, timeout=90)


def mode_flags(mode):
    if mode == "dark":
        return ["--force-dark-mode", "--blink-settings=preferredColorScheme=0"]
    return ["--blink-settings=preferredColorScheme=1"]


def diagrams(path):
    """Yield (suffix, kind, source) for each diagram in the file."""
    text = open(path, encoding="utf-8").read()
    ext = os.path.splitext(path)[1].lower()
    if ext in (".mmd", ".mermaid"):
        yield "", "mermaid", text
    elif ext == ".svg":
        yield "", "svg", re.sub(r"<\?xml[^>]*\?>", "", text)
    elif ext in (".html", ".htm"):
        yield "", "html", text
    elif ext in (".md", ".markdown"):
        blocks = re.findall(r"```mermaid[^\n]*\n(.*?)```", text, re.S)
        if not blocks:
            sys.exit("render.py: no ```mermaid block in " + path)
        for i, b in enumerate(blocks, 1):
            yield ("" if len(blocks) == 1 else f"-{i}"), "mermaid", b
    else:
        sys.exit("render.py: unsupported file type " + ext)


def build(kind, source, path, mode, fit, measure):
    scheme, bg, fg = DARK if mode == "dark" else LIGHT
    if kind == "html":
        inject = "<script>const FIT=0;const MODE='%s';%s%s%s</script>%s" % (mode, FRAME, CHECK, HTML_TEXT, SVG_EXPORT if measure == "svg" else HTML_MEASURE if measure else "")
        return source.replace("</body>", inject + "</body>") if "</body>" in source else source + inject
    if kind == "mermaid":
        body, script = '<pre id="src" class="mermaid">' + html.escape(source) + "</pre>", MERMAID_RUN
    elif measure:
        body, script, fg = source, SVG_MEASURE, "#000000"
    else:
        body, script = '<img src="file://' + html.escape(os.path.abspath(path)) + '">', SVG_SHOT
    return PAGE.format(scheme=scheme, bg=bg, fg=fg, body=body, fit=fit or 0, check=CHECK, script=script)


def shoot_slides(exe, tmp, source, path, count, out, stem):
    """One PNG per slide of a deck, in light mode, each scrolled into view."""
    base = '<base href="file://%s/">' % html.escape(quote(os.path.dirname(os.path.abspath(path))))
    head = re.search(r"<head[^>]*>", source, re.I)
    source = source[:head.end()] + base + source[head.end():] if head else base + source

    def one(i):
        go = ("<style>html,body,*{scroll-behavior:auto!important}</style><script>addEventListener('load',()=>"
              "document.querySelectorAll('.slide')[%d].scrollIntoView({block:'start',inline:'start'}))</script>" % i)
        page = os.path.join(tmp, f"slide-{i}.html")
        with open(page, "w", encoding="utf-8") as f:
            f.write(source.replace("</body>", go + "</body>") if "</body>" in source else source + go)
        png = os.path.join(out, f"{stem}.slide-{i + 1:02d}.light.png")
        chrome(exe, "file://" + page, *mode_flags("light"), "--force-device-scale-factor=1",
               f"--window-size={HTML_WIDTH},{HTML_WIDTH * 9 // 16 + 60}", f"--screenshot={png}")
        return png
    with ThreadPoolExecutor(4) as ex:
        return list(ex.map(one, range(count)))


def load(exe, page_file, content, mode, size="4000,4000", query=""):
    with open(page_file, "w", encoding="utf-8") as f:
        f.write(content)
    dom = chrome(exe, "file://" + page_file + query, *mode_flags(mode), f"--window-size={size}", "--dump-dom").stdout
    m = re.search(r"<title>(.*?)</title>", dom, re.S)
    title = html.unescape(m.group(1)) if m else ""
    if title.startswith("OK "):
        return json.loads(title[3:])
    return {"error": title[6:] if title.startswith("ERROR") else "the page did not finish rendering"}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("file")
    ap.add_argument("--out")
    ap.add_argument("--fit", type=int, help="width in px the figure is shown at")
    ap.add_argument("--talk", action="store_true", help="a page shown on a big screen: measure at 1920 px wide, with text under 20 px an error")
    ap.add_argument("--svg", help="for an explainer page: write its figure as a standalone SVG to this path, then measure that")
    a = ap.parse_args()
    if a.talk:
        global CHECK, HTML_WIDTH
        CHECK, HTML_WIDTH = CHECK_TEMPLATE % TALK_MIN_PX, TALK_WIDTH
    exe = browser()
    if a.svg:
        with tempfile.TemporaryDirectory() as tmp:
            page_file = os.path.join(tmp, "page.html")
            r = load(exe, page_file, build("html", open(a.file, encoding="utf-8").read(), a.file, "light", 0, "svg"), "light", f"{HTML_WIDTH},1000")
        if "svg" not in r:
            sys.exit("render.py: could not export: " + r.get("error", "unknown"))
        with open(a.svg, "w", encoding="utf-8") as f:
            f.write(r["svg"] + "\n")
        base = os.path.splitext(a.svg)[0]
        for theme in ("light", "dark"):  # fixed themes for <picture>, which follows GitHub's theme, not the OS
            with open(f"{base}.{theme}.svg", "w", encoding="utf-8") as f:
                f.write(r[theme] + "\n")
        a.file, a.fit = a.svg, a.fit if a.fit is not None else README_WIDTH
    out = a.out or os.path.dirname(os.path.abspath(a.file))
    os.makedirs(out, exist_ok=True)
    stem, ext = os.path.splitext(os.path.basename(a.file))
    fit = a.fit if a.fit is not None else (README_WIDTH if ext.lower() in (".md", ".markdown") else 0)
    failed = False
    with tempfile.TemporaryDirectory() as tmp:
        page_file = os.path.join(tmp, "page.html")
        for suffix, kind, source in diagrams(a.file):
            result = {"diagram": a.file + suffix, "shown_width": None, "min_text_px": None,
                      "errors": [], "warnings": [], "png": []}
            for mode in ("light", "dark"):
                m = load(exe, page_file, build(kind, source, a.file, mode, fit, True), mode, f"{HTML_WIDTH},1000" if kind == "html" else "4000,4000")
                if "error" in m:
                    result["errors"].append(m["error"])
                    break
                result["min_text_px"] = m.get("min") if result["min_text_px"] is None else min(result["min_text_px"], m.get("min", 0))
                for level, msg in m.get("issues", []):
                    bucket = result["errors" if level == "error" else "warnings"]
                    if msg not in bucket:
                        bucket.append(msg)
                if kind == "html":
                    base = "file://" + os.path.abspath(a.file)
                    views = m.get("views") or [{}]
                    if mode == "light":
                        result["views"], result["settings"] = len(views), m.get("settings")
                        phone = load(exe, page_file, build(kind, source, a.file, mode, fit, True), mode, f"{PHONE_WINDOW},1000", "?frame=%d" % PHONE_WIDTH)
                        for level, msg in phone.get("issues", []):
                            bucket = result["errors" if level == "error" else "warnings"]
                            if "phone: " + msg not in bucket:
                                bucket.append("phone: " + msg)
                        shots = [(v, HTML_WIDTH, m.get("h", 900)) for v in views] + [("phone", PHONE_WINDOW, phone.get("h", 1600))]
                    else:
                        shots = [(views[0], HTML_WIDTH, m.get("h", 900))]
                    for i, (v, w, h) in enumerate(shots):
                        if v == "phone":
                            name, query = ".phone", "?frame=%d" % PHONE_WIDTH
                        else:
                            q = "side=%d" % v["side"] if v.get("side") is not None else "beat=%d" % v["beat"] if v.get("beat") else ""
                            name = "" if i == 0 else "." + q.replace("=", "")
                            query = "?" + q if q else ""
                        png = os.path.join(out, f"{stem}{suffix}{name}.{mode}.png")
                        chrome(exe, base + query, *mode_flags(mode), "--force-device-scale-factor=1", f"--window-size={w},{min(max(h, 600), 3000)}", f"--screenshot={png}")
                        result["png"].append(png)
                    if mode == "light" and m.get("slides", 0) > 1:
                        result["slides"] = m["slides"]
                        result["png"] += shoot_slides(exe, tmp, source, a.file, m["slides"], out, stem + suffix)
                    continue
                else:
                    shot = load(exe, page_file, build(kind, source, a.file, mode, fit, False), mode)
                    w, h, url = shot.get("w", 1400), shot.get("h", 1000), "file://" + page_file
                    result["shown_width"] = w - 32
                scale = 2 if w * h * 4 <= MAX_PIXELS else 1
                png = os.path.join(out, f"{stem}{suffix}.{mode}.png")
                chrome(exe, url, *mode_flags(mode), f"--force-device-scale-factor={scale}", f"--window-size={w},{h}", f"--screenshot={png}")
                result["png"].append(png)
            result["errors"], result["warnings"] = result["errors"][:20], result["warnings"][:10]
            failed |= bool(result["errors"])
            print(json.dumps(result, ensure_ascii=False))
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
