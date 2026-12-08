"""Write the website's pages from tools/citation.json (run after build_assets.py; it refreshes SHA256SUMS.txt).

    python tools/build_pages.py

The poster PDF is not published on the site (owner, 2026-12-07).

site/index.html   the poster as a web page (text from the poster's LaTeX, figures cut from the poster)
site/maps.html    every 2025 daily statewide map, live and 10-hour dead fuel moisture
site/canyon.html  every frame of the 3 Canyon Fire runs on the poster, and the 7 Aug map
site/cite.bib, CITATION.cff (repo root)   the citation
"""
import argparse
import html
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_assets  # noqa: E402
import watermark  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
SITE = ROOT / "site"
FONTS = Path("/home/csgrad/utkarshk/.TinyTeX/texmf-dist/fonts/opentype/adobe/sourcesans")
C = json.loads((ROOT / "tools" / "citation.json").read_text())
N_FRAMES = len(list((SITE / "assets/canyon/ours").glob("0*.webp")))
RUNS = [("ours", "Our map, 7 Aug"), ("ncar", "NCAR map, 7 Aug"), ("wrf_default_8", "WRF default 8 %")]


WEB_MAX = 2000   # longest side of the copies shown in pages (iOS Safari drops pages whose images decode too large)


def web(rel):
    """Path of a web-sized copy of a (watermarked) site image: longest side <= WEB_MAX, WebP. The page shows the copy
    and links the full-resolution file. Images already small enough are used as they are."""
    from PIL import Image
    src = SITE / rel
    im = Image.open(src)
    if max(im.size) <= WEB_MAX:
        return rel
    dst = src.with_name(src.stem + "_web.webp")
    if not dst.exists() or dst.stat().st_mtime < src.stat().st_mtime:
        k = WEB_MAX / max(im.size)
        watermark.save(im.convert("RGB").resize((round(im.width * k), round(im.height * k)), Image.LANCZOS), dst, 92)
    return dst.relative_to(SITE).as_posix()


def fig(rel, alt):
    """<a><img></a> showing the web copy and linking the full-resolution image."""
    return f'<a href="{rel}"><img src="{web(rel)}" alt="{alt}"></a>'


def doi_text():
    return f"doi:{C['doi']}" if C.get("doi") else "DOI pending"


def doi_url():
    return f"https://doi.org/{C['doi']}" if C.get("doi") else None


def apa():
    names = html.escape(C["short_authors"])          # "Egan, Kumar et al."; BibTeX and CITATION.cff keep every author
    tail = doi_url() or "(DOI pending)"
    return f"{names} ({C['year']}). <i>{html.escape(C['title'])}</i> [Poster, maps and simulation outputs]. Zenodo. {tail}"


def bibtex():
    doi = f",\n  doi       = {{{C['doi']}}},\n  url       = {{{doi_url()}}}" if C.get("doi") else ""
    return (f"@misc{{egan{C['year']}finegrained,\n  title     = {{{C['title']}}},\n"
            f"  author    = {{{' and '.join(C['authors'])}}},\n  year      = {{{C['year']}}},\n"
            f"  publisher = {{Zenodo}},\n  note      = {{Poster, maps and simulation outputs. Licence {C['license']}}}{doi}\n}}\n")


def cff():
    lines = ["cff-version: 1.2.0", "message: \"If you use these maps, figures or frames, please cite them as below.\"",
             f"title: \"{C['title']}\"", "type: dataset", "authors:"]
    for n in C["authors"]:
        p = n.split()
        lines += [f"  - family-names: \"{p[-1]}\"", f"    given-names: \"{' '.join(p[:-1])}\""]
    lines += [f"license: {C['license'].replace(' ', '-')}", f"date-released: \"{C['year']}-12-07\""]
    if C.get("doi"):
        lines += [f"doi: {C['doi']}"]
    return "\n".join(lines) + "\n"


CSS = """
@font-face{font-family:"Source Sans 3";src:url(fonts/SourceSans3-Regular.otf);font-weight:400}
@font-face{font-family:"Source Sans 3";src:url(fonts/SourceSans3-Semibold.otf);font-weight:600}
@font-face{font-family:"Source Sans 3";src:url(fonts/SourceSans3-Bold.otf);font-weight:700}
:root{--blue:#015bba;--orange:#f65c23;--ink:#1c212b;--muted:#5c6573;--line:#e3e7ee;--soft:#f5f7fa}
*{box-sizing:border-box}
html{scroll-behavior:smooth}
body{margin:0;font:400 18px/1.55 "Source Sans 3",system-ui,sans-serif;color:var(--ink);background:#fff}
a{color:var(--blue)}
header.top{border-bottom:1px solid var(--line);background:#fff;position:sticky;top:0;z-index:5}
header.top .in{max-width:1240px;margin:auto;padding:10px 24px;display:flex;gap:22px;align-items:center;flex-wrap:wrap}
header.top .brand{font-weight:700;color:var(--blue);text-decoration:none;margin-right:auto}
header.top nav a{color:var(--ink);text-decoration:none;font-weight:600;font-size:16px}
header.top nav a:hover,header.top nav a.on{color:var(--orange)}
header.top nav{display:flex;gap:20px;flex-wrap:wrap}
main{max-width:1240px;margin:auto;padding:28px 24px 64px}
.hero h1{font-size:44px;line-height:1.12;color:var(--blue);margin:8px 0 12px}
.authors{font-size:21px}
.authors sup,.affil sup{font-size:.65em}
.affil{color:var(--muted);font-size:16px;margin-top:4px}
.chips{display:flex;gap:10px;flex-wrap:wrap;margin:18px 0 0}
.chip{display:inline-block;border:1.5px solid var(--blue);color:var(--blue);border-radius:999px;padding:5px 14px;font-weight:600;text-decoration:none;font-size:16px}
.chip.o{border-color:var(--orange);color:var(--orange)}
.chip:hover{background:var(--soft)}
h2{font-size:32px;color:var(--blue);margin:48px 0 10px}
h3{font-size:23px;color:var(--orange);margin:26px 0 6px}
.grid2{display:grid;grid-template-columns:1fr 1fr;gap:36px;align-items:start}
.grid2>*{min-width:0}  /* grid items may shrink below their content's width (phones) */
@media(max-width:900px){.grid2{grid-template-columns:1fr}.hero h1{font-size:32px}}
@media(max-width:600px){table.t{font-size:14px}table.t th,table.t td{padding:5px 4px}}
figure{margin:18px 0;max-width:100%}
figure img{width:100%;height:auto;display:block;border-radius:6px}
figcaption{color:var(--muted);font-size:15.5px;margin-top:6px}
.tw{overflow-x:auto}  /* a wide table scrolls sideways on a phone instead of being cut off */
table.t{border-collapse:collapse;width:100%;font-size:16.5px}
table.t th{color:var(--blue);text-align:left;vertical-align:middle;line-height:1.1;font-weight:700;border-bottom:1.5px solid var(--line);padding:6px 8px}
table.t td{padding:6px 8px;vertical-align:top;border-bottom:1px solid var(--soft)}
table.t tr.ours td{font-weight:700;background:#fff1eb;border-top:2px solid var(--orange);border-bottom:2px solid var(--orange)}
.cite{background:var(--soft);border:1px solid var(--line);border-left:4px solid var(--orange);border-radius:8px;padding:16px 20px;margin:20px 0}
.cite pre{white-space:pre-wrap;font-size:14px;background:#fff;border:1px solid var(--line);border-radius:6px;padding:10px;margin:8px 0 0}
.cite button{font:600 14px "Source Sans 3",sans-serif;border:1.5px solid var(--blue);background:#fff;color:var(--blue);border-radius:6px;padding:3px 10px;cursor:pointer;margin-top:8px}
.refs{color:var(--muted);font-size:15.5px;padding-left:1.4em}
.refs li{margin:3px 0}
.foot{border-top:1px solid var(--line);color:var(--muted);font-size:15px;margin-top:56px;padding-top:16px}
.foot img{height:56px;vertical-align:middle}
.viewer{background:var(--soft);border:1px solid var(--line);border-radius:10px;padding:16px}
.controls{display:flex;gap:14px;align-items:center;flex-wrap:wrap;margin:6px 0 14px}
.controls input[type=range]{flex:1;min-width:220px;accent-color:var(--orange)}
.controls button{font:600 16px "Source Sans 3",sans-serif;border:none;background:var(--blue);color:#fff;border-radius:6px;padding:6px 16px;cursor:pointer}
.controls .lbl{font-weight:700;min-width:120px;font-size:20px;color:var(--blue)}
.pair{display:grid;grid-template-columns:1fr 1fr;gap:16px}
.runs{display:grid;grid-template-columns:1fr;gap:16px}
@media(min-width:760px){.runs{grid-template-columns:repeat(3,1fr)}}
.runs h4,.pair h4{margin:0 0 6px;font-size:18px}
.note{color:var(--muted);font-size:15.5px}
.hl{display:flex;gap:32px;align-items:flex-start;justify-content:space-between}
.hl>div:first-child{flex:1;min-width:0}
.logos{display:flex;gap:24px;align-items:center;flex:none;margin-top:10px}
.logos img{height:76px;width:auto;display:block}
.logos img.ub{height:62px}
.doe{display:block;height:64px;width:auto;margin:12px 0 0}
.flogos{display:flex;gap:22px;align-items:center;flex-wrap:wrap;margin:0 0 12px}
.flogos img{height:40px;width:auto;display:block}
@media(max-width:900px){.hl{flex-direction:column;gap:14px}.logos{gap:18px;margin-top:0}.logos img{height:54px}.logos img.ub{height:44px}.doe{height:48px}}
"""


LOGOS = [("utsa", "The University of Texas at San Antonio"), ("ub", "University at Buffalo"),
         ("moose", "The Analytical Moose")]
DOE = '<img class="doe" src="assets/logos/doe.png" alt="U.S. Department of Energy">'


def logo_imgs(names=LOGOS):
    return "".join(f'<img class="{k}" src="assets/logos/{k}.png" alt="{t}">' for k, t in names)


def page(title, active, body):
    nav = [("index.html", "Poster"), ("maps.html", "Daily maps 2025"), ("canyon.html", "Canyon Fire"),
           ("index.html#evaluation", "Evaluation"), ("index.html#cite", "Cite")]
    links = "".join(f'<a href="{h}"{" class=on" if h == active else ""}>{t}</a>' for h, t in nav)
    return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{html.escape(title)}</title><meta name="description" content="{html.escape(C['title'])}">
<link rel="stylesheet" href="style.css"></head><body>
<header class="top"><div class="in"><a class="brand" href="index.html">Fine-grained fuel moisture</a><nav>{links}</nav></div></header>
<main>{body}
<div class="foot">{"" if active == "index.html" else '<div class="flogos">' + logo_imgs(LOGOS + [("doe", "U.S. Department of Energy")]) + "</div>"}{cite_line()}<br>All maps, figures and frames on this site are watermarked and listed with their SHA-256 checksums in
<a href="SHA256SUMS.txt">SHA256SUMS.txt</a>. Licence <a href="{C['license_url']}">{C['license']}</a>: reuse is welcome with
attribution, as in the citation above.</div></main></body></html>
"""


def cite_line():
    d = f'<a href="{doi_url()}">{doi_text()}</a>' if doi_url() else doi_text()
    return f"&copy; {C['year']} {html.escape(C['short_authors'])} &middot; {d}"


def cite_box():
    return f"""<div class="cite" id="cite"><b>Using these maps, figures or frames?</b> Please cite:<br>
<span id="apa">{apa()}</span>
<details><summary>BibTeX</summary><pre id="bib">{html.escape(bibtex())}</pre>
<button onclick="navigator.clipboard.writeText(document.getElementById('bib').innerText)">Copy BibTeX</button></details>
<div class="note">Licence <a href="{C['license_url']}">{C['license']}</a>. The archived files on Zenodo are available on request.</div></div>"""


def index():
    W = "assets/poster"
    body = f"""
<section class="hero"><div class="hl"><div><h1>{html.escape(C['title'])}</h1>
<div class="authors">Willa B. Egan<sup>1*</sup> &nbsp; Utkarsh Kumar<sup>2*</sup> &nbsp; Rachael Brady<sup>3</sup> &nbsp;
Jinjun Xiong<sup>2</sup> &nbsp; Negar Elhami-Khorasani<sup>1</sup></div>
<div class="affil"><sup>1</sup>University at Buffalo &nbsp; <sup>2</sup>University of Texas at San Antonio &nbsp;
<sup>3</sup>The Analytical Moose &nbsp; <sup>*</sup>Corresponding authors</div>
<div class="affil"><sup>*</sup>willaega@buffalo.edu, utkarsh.kumar@utsa.edu</div></div>
<div class="logos">{logo_imgs()}</div></div>
<div class="chips"><a class="chip o" href="maps.html">Daily maps, 2025</a><a class="chip o" href="canyon.html">Canyon Fire simulations</a>
<a class="chip" href="#evaluation">Evaluation</a><a class="chip" href="#cite">Cite</a></div></section>

<div class="grid2"><div>
<h2>Problem &amp; motivation</h2>
<p>Though known to affect fire behaviour, fuel moisture content (FMC) is often represented in fire spread simulations
by a single value across the domain, neglecting variations across space and time. Existing gridded FMC products, like
that from the National Centre for Atmospheric Research (NCAR) [1], use multispectral (MS) and meteorological data to
produce higher-fidelity simulation inputs at a 2250m spatial resolution. With the availability of higher-resolution MS
data and deep learning methods, we aim to produce similar maps at a spatial resolution of 30m.</p>
<div class="tw"><table class="t"><tr><th>Product</th><th>Resolution</th><th>Satellites</th><th>Live &amp; Dead (L&amp;D) FMC</th><th>Area</th></tr>
<tr><td>NCAR [1]</td><td>2250 m, Daily</td><td>VIIRS, ABI</td><td>Both</td><td>CONUS</td></tr>
<tr class="ours"><td>Our product</td><td>30 m, Daily</td><td>HLS</td><td>Both</td><td>California</td></tr></table></div>

<h2>Data &amp; model</h2>
<h3>Data sources</h3>
<div class="tw"><table class="t"><tr><th>Source</th><th>Resolution</th><th>Variables</th></tr>
<tr><td><b>HLS v2</b> [2]</td><td>30 m, 2&ndash;3 days</td><td>coastal aerosol, blue, green, red, NIR (narrow), SWIR 1, SWIR 2
(Landsat B01&ndash;B07; Sentinel-2 B01&ndash;B04, B8A, B11, B12); cloud mask (Fmask); sun angle</td></tr>
<tr><td><b>HRRR</b> [3]</td><td>3 km, hourly</td><td>temperature, humidity, wind, sunlight, rain</td></tr>
<tr><td><b>FEMS</b> [4]</td><td>field sites</td><td>live (by species) and 10-hour samples</td></tr>
<tr><td><b>LANDFIRE</b> [5]</td><td>30 m</td><td>fuel class; elevation, slope, aspect</td></tr></table></div>
<h3>Model</h3>
<p>FEMS field samples are sparse and do not often align temporally with HLS fly-bys, resulting in a low input-target
alignment. So, we utilize an ALISE [6]-like framework in <b style="color:var(--blue)">Stage A</b> to first learn the
salient features from HLS images through a self reconstruction loss. <b style="color:var(--orange)">Stage B</b> then uses
the frozen model from <b style="color:var(--blue)">Stage A</b> to learn FMC values from its features, along with weather,
fuel classification and terrain.</p>
</div><div>
<figure style="margin-top:60px">{fig(W + "/model.png", "Model: Stage A HLS encoder, Stage B moisture model, inference")}</figure>
</div></div>

<h2>Gridded product</h2>
<figure>{fig(W + "/maps_grid.png", "10-hour dead fuel moisture around the March storm and live fuel moisture through the fire season")}</figure>
<p class="note">Every day of 2025, live and 10-hour dead fuel moisture: <a href="maps.html">daily maps</a>.</p>

<h2 id="evaluation">Evaluation</h2>
<p><b>Seasonal trends</b> are expected for both L&amp;DFM. The LFM trend is pronounced, reaching peak values in the late
spring, then drying down through the summer and into fall. 10-h DFM is susceptible to daily atmospheric conditions, but
its mean values also experience a summer drying period.</p>
<p><b>Daily variations</b> for both are considered reasonable if under 10 percentage points. Variations higher than this
are explainable by antecedent weather conditions in 98% of cases.</p>
<figure>{fig("assets/evaluation/results.png", "Evaluation: California means and field samples, 2025; day-to-day jumps")}
<figcaption>Click for the full-resolution figure.</figcaption></figure>

<h2>Case study: 2025 Canyon Fire</h2>
<div class="grid2"><div>
<p><b>WRF-Fire</b> is an atmosphere-coupled wildland fire spread model. To test its sensitivity to FMC, the 2025 Canyon
fire is simulated using three different FMC inputs: this product, NCAR's gridded map and WRF-Fire's default value of 8%.
WRF-Fire does not consider fire suppression action, explaining all three simulations' exceedance of the CALFIRE [7] final perimeter.</p>
<p>In <b>future work,</b> a selection of fires will be simulated to further examine the model's sensitivity to
fine-resolution FMC. Relevant fire spread metrics like rate of spread and fire intensity will be examined.</p>
<figure style="max-width:420px;margin:18px auto"><img src="assets/aug7/aug7_map.png" alt="Our 10-hour dead fuel moisture map, 7 Aug 2025, with the Canyon Fire area"><figcaption>Our 10-hour dead fuel moisture, 7 Aug 2025 (colour scale as the 10-h maps above); the box marks the fire area.</figcaption></figure>
</div><div>
<h3 style="margin-top:0">Simulation outputs</h3>
<figure>{fig(W + "/canyon_grid.png", "Burned area at the end of the simulation for the three FMC inputs")}
<figcaption>Final frame @ 8 Aug 2025, 16:00 PDT. Each map's background is that run's unique FMC input.
Every frame of all three runs: <a href="canyon.html">Canyon Fire simulations</a>.</figcaption></figure>
</div></div>

{cite_box()}

<h2>References</h2>
<ol class="refs">
<li>McCandless, Kosovi&#263; &amp; Petzke (2020). <i>Machine Learning: Science and Technology</i> 1, 035010. (NCAR)</li>
<li>Claverie et al. (2018). <i>Remote Sensing of Environment</i> 219, 145&ndash;161. (HLS)</li>
<li>Dowell et al. (2022). <i>Weather and Forecasting</i> 37, 1371&ndash;1395. (HRRR)</li>
<li>USDA Forest Service. Fire Environment Mapping System (FEMS), fems.fs2c.usda.gov.</li>
<li>Rollins (2009). <i>International Journal of Wildland Fire</i> 18, 235&ndash;249. (LANDFIRE)</li>
<li>Dumeur, Valero &amp; Inglada (2025). <i>IEEE Transactions on Geoscience and Remote Sensing</i> 63, 1&ndash;21. (ALISE)</li>
<li>CAL FIRE FRAP (2025). California Historic Fire Perimeters: Canyon Fire. (CAL FIRE)</li></ol>
<p class="note">This research is supported by the U.S. Department of Energy (DOE), Office of Cybersecurity, Energy Security,
and Emergency Response (CESER), under Award No. DE-CR0000069.</p>
{DOE}
"""
    return page(C["title"], "index.html", body)


def maps():
    body = """
<h2 style="margin-top:8px">Daily maps, 2025</h2>
<p class="note">Our statewide maps for every day of 2025 (shown at 500 m). Drag the slider, press play, or use the arrow keys.</p>
<div class="viewer"><div class="controls"><button id="play">Play</button><span class="lbl" id="lbl"></span>
<input type="range" id="day" min="0" max="364" value="218"></div>
<div class="pair"><div><img id="live" alt="live fuel moisture" style="width:100%"></div>
<div><img id="dead" alt="10-hour dead fuel moisture" style="width:100%"></div></div></div>
<script>
const s=document.getElementById('day'),L=document.getElementById('live'),D=document.getElementById('dead'),lb=document.getElementById('lbl');
const md=i=>{const d=new Date(Date.UTC(2025,0,1+i));return [String(d.getUTCMonth()+1).padStart(2,'0')+String(d.getUTCDate()).padStart(2,'0'),
 d.toLocaleDateString('en-GB',{day:'numeric',month:'short',year:'numeric',timeZone:'UTC'})]};
function show(i){const [k,t]=md(i);L.src='assets/maps/live/'+k+'.webp';D.src='assets/maps/dead10h/'+k+'.webp';lb.textContent=t;
 for(const j of [i+1,i+2]){if(j<365){const [kk]=md(j);new Image().src='assets/maps/live/'+kk+'.webp';new Image().src='assets/maps/dead10h/'+kk+'.webp';}}}
s.oninput=()=>show(+s.value);let T=null;
document.getElementById('play').onclick=e=>{if(T){clearInterval(T);T=null;e.target.textContent='Play';}
 else{T=setInterval(()=>{s.value=(+s.value+1)%365;show(+s.value)},180);e.target.textContent='Pause';}};
addEventListener('keydown',e=>{if(e.key==='ArrowRight'){s.value=Math.min(364,+s.value+1);show(+s.value)}
 if(e.key==='ArrowLeft'){s.value=Math.max(0,+s.value-1);show(+s.value)}});show(+s.value);
</script>
""" + cite_box()
    return page("Daily maps 2025", "maps.html", body)


def canyon():
    imgs = "".join(f'<div><img id="r{i}" alt="{t}" style="width:100%"></div>' for i, (k, t) in enumerate(RUNS))
    finals = " &middot; ".join(f'<a href="assets/canyon/{k}/final_4k.webp">{t}</a>' for k, t in RUNS)
    keys = json.dumps([k for k, _ in RUNS])
    body = f"""
<h2 style="margin-top:8px">2025 Canyon Fire: WRF-Fire with three fuel moisture inputs</h2>
<p class="note">Every frame of the three runs on the poster, kept in step: our 7 Aug map, NCAR's 7 Aug map and WRF-Fire's
default 8 %. Each frame shows the simulated burned area (dark) over the run's own dead fuel moisture on shaded terrain;
the black line is the CAL FIRE final perimeter and the star the ignition point. Times are PDT, UTC in brackets. Last frame at high resolution: {finals}.</p>
<div class="viewer"><div class="controls"><button id="play">Play</button><span class="lbl" id="lbl"></span>
<input type="range" id="f" min="0" max="{N_FRAMES - 1}" value="{N_FRAMES - 1}"></div>
<div class="runs">{imgs}</div></div>
<script>
const K={keys},s=document.getElementById('f'),lb=document.getElementById('lbl'),N={N_FRAMES};
const p=i=>String(i).padStart(4,'0');
function show(i){{K.forEach((k,j)=>document.getElementById('r'+j).src='assets/canyon/'+k+'/'+p(i)+'.webp');lb.textContent='Frame '+(i+1)+' / '+N;
 if(i+1<N)K.forEach(k=>new Image().src='assets/canyon/'+k+'/'+p(i+1)+'.webp');}}
s.oninput=()=>show(+s.value);let T=null;
document.getElementById('play').onclick=e=>{{if(T){{clearInterval(T);T=null;e.target.textContent='Play';}}
 else{{if(+s.value>=N-1)s.value=0;T=setInterval(()=>{{if(+s.value>=N-1){{clearInterval(T);T=null;e.target.textContent='Play';return}}
 s.value=+s.value+1;show(+s.value)}},250);e.target.textContent='Pause';}}}};
addEventListener('keydown',e=>{{if(e.key==='ArrowRight'){{s.value=Math.min(N-1,+s.value+1);show(+s.value)}}
 if(e.key==='ArrowLeft'){{s.value=Math.max(0,+s.value-1);show(+s.value)}}}});show(+s.value);
</script>
<h2>7 Aug 2025: the map behind our run</h2>
<div class="grid2"><figure style="max-width:460px"><img src="assets/aug7/aug7_map.png" alt="Our 10-hour dead fuel moisture map, 7 Aug 2025">
<figcaption>Our 10-hour dead fuel moisture on 7 Aug 2025, the Canyon Fire's first day; the box marks the fire area.</figcaption></figure>
<figure style="max-width:460px"><img src="assets/maps/live/0807.webp" alt="Live fuel moisture, 7 Aug 2025"><figcaption>Live fuel moisture on the same day.</figcaption></figure></div>
""" + cite_box()
    return page("Canyon Fire simulations", "canyon.html", body)


def main():
    argparse.ArgumentParser().parse_args()
    (SITE / "fonts").mkdir(parents=True, exist_ok=True)
    for n in ("Regular", "Semibold", "Bold"):
        (SITE / "fonts" / f"SourceSans3-{n}.otf").write_bytes((FONTS / f"SourceSans3-{n}.otf").read_bytes())
    (SITE / "assets/poster/poster.pdf").unlink(missing_ok=True)   # the poster PDF is not published
    (SITE / "style.css").write_text(CSS)
    (SITE / "index.html").write_text(index())
    (SITE / "maps.html").write_text(maps())
    (SITE / "canyon.html").write_text(canyon())
    (SITE / "cite.bib").write_text(bibtex())
    (ROOT / "CITATION.cff").write_text(cff())
    print("pages written; SHA256SUMS.txt:", build_assets.write_sums(), "files")


if __name__ == "__main__":
    main()
