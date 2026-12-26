"""Web front end for tools/apa7check.py: upload a PDF, get a format report card."""
import datetime, os, re, subprocess, sys, tempfile, threading, time, urllib.request
from pathlib import Path
from flask import Flask, request, render_template_string

CHECKER = Path(__file__).resolve().parent.parent / "tools" / "apa7check.py"
MAX_MB = 20
REPO = "https://github.com/GomendraProject/project-guidelines"
app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = MAX_MB * 1024 * 1024

# report-card areas in display order; RULES map a result message to one (first match wins)
ORDER = ["Title page", "Page setup", "Abstract and keywords", "Contents and headings", "Tables, figures and code",
         "Citations and references", "Writing style", "Appendices and checklist"]
RULES = [
    # writing-style messages quote the student's text, which may mention tables or references, so match their openings first
    ("Writing style", r"^(?:\d+ of \d+ writing-style|Contractions|Exclamation|Refer to yourself|Emojis|Latin|Refer to tables|British|"
                      r"Sentences starting|Numbers |Statistics|Quotations|Abbreviations|Two spaces|Long sentences|Passive|Wordy|Filler|"
                      r"Informal|Repeated words|Three sentences)"),
    ("Page setup", r"^Page numbers|[Rr]unning head"),
    ("Contents and headings", r"[Cc]ontents"),
    ("Appendices and checklist", r"Appendi|GitHub|AI tools"),
    ("Title page", r"[Tt]itle page|^Title "),
    ("Abstract and keywords", r"[Aa]bstract|[Kk]eyword"),
    ("Tables, figures and code", r"\bTable \w+|\bFigure \w+|table labels|figure labels|tables|figures|Note\.|equation|code listing"),
    ("Citations and references", r"[Cc]itation|[Rr]eference|cited|et al|DOI|'&'|Wikipedia|Retrieved"),
    ("Contents and headings", r"[Hh]eading|Chapter|sub-section|Parts are out of order"),
    ("Page setup", r"."),
]
GRADES = [(90, "A"), (80, "B"), (70, "C"), (60, "D"), (0, "F")]


def weight(msg):
    """The writing-style summary line stands for every style check that passed."""
    m = re.match(r"(\d+) of \d+ writing-style checks", msg)
    return int(m.group(1)) if m else 1


def score(rows):
    """Passes count 1, warnings 1/2, fails 0, out of 100."""
    rows = [(s, m) for s, m in rows if s != "INFO"]
    n = sum(weight(m) if s == "PASS" else 1 for s, m in rows)
    pts = sum(weight(m) if s == "PASS" else 0.5 if s == "WARN" else 0 for s, m in rows)
    pct = round(100 * pts / n) if n else 0
    return pct, next(g for floor, g in GRADES if pct >= floor)


def report_card(rows):
    areas = {name: [] for name in ORDER}
    for s, m in rows:
        if s == "INFO":
            continue
        name = next(n for n, pat in RULES if re.search(pat, m))
        areas[name].append((s, m))
    card = []
    for name, items in areas.items():
        if items:
            pct, grade = score(items)
            card.append(dict(name=name, grade=grade, pct=pct, rows=items,
                             passed=sum(weight(m) for s, m in items if s == "PASS"), fails=sum(s == "FAIL" for s, _ in items),
                             warns=sum(s == "WARN" for s, _ in items)))
    return card


PAGE = r"""<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{% if card %}{{ grade }} ({{ pct }}/100) · {% endif %}APA 7 Format Report Card</title>
<style>
:root{--paper:#FBFCFE;--rule:#D5E1F2;--margin:#E7A3A3;--ink:#1D2B64;--soft:#55608A;
      --red:#B4232A;--green:#1F7A4D;--amber:#9A6200;
      --serif:"Palatino Linotype",Palatino,"Book Antiqua","URW Palladio L",Georgia,serif;
      --sans:system-ui,-apple-system,"Segoe UI",Roboto,sans-serif}
*{box-sizing:border-box}
body{margin:0;background:#E9EEF6;color:var(--ink);font:16px/1.55 var(--sans)}
a{color:var(--ink)} a:focus-visible,button:focus-visible,input:focus-visible,summary:focus-visible{outline:3px solid #3A6FD8;outline-offset:2px}
.wrap{max-width:50rem;margin:0 auto;padding:2rem 1rem 3rem}
.sheet{position:relative;background:var(--paper);border-radius:3px;box-shadow:0 1px 0 #C8D2E3,0 12px 30px -18px #1D2B6455;
  padding:2.2rem 2rem 2rem 4.2rem;
  background-image:linear-gradient(90deg,transparent 3rem,var(--margin) 3rem,var(--margin) calc(3rem + 1px),transparent calc(3rem + 1px)),
    repeating-linear-gradient(180deg,transparent 0 calc(1.75rem - 1px),var(--rule) calc(1.75rem - 1px) 1.75rem);
  background-position:0 0,0 .6rem}
h1{font:600 2rem/1.15 var(--serif);margin:0 0 .3rem;letter-spacing:.01em}
.lede{margin:0 0 1.4rem;color:var(--soft);max-width:36rem}
.form{display:grid;gap:.7rem;margin:1.6rem 0 0}
.form label{font:600 1.05rem var(--serif)}
.drop{display:flex;flex-wrap:wrap;gap:.8rem;align-items:center;border:2px dashed #AFC1DE;border-radius:6px;padding:1rem;background:#fff9}
button{font:600 1rem var(--sans);padding:.6rem 1.3rem;border:0;border-radius:4px;background:var(--ink);color:#fff;cursor:pointer}
button:disabled{opacity:.65;cursor:progress}
.fine{font-size:.88rem;color:var(--soft);margin:0}
.error{border-left:4px solid var(--red);background:#FCEEEE;padding:.8rem 1rem;margin:1.2rem 0 0;font-weight:600}
.head{display:flex;justify-content:space-between;gap:1rem;align-items:flex-start}
.meta{font:1rem/1.75rem var(--serif);margin:.2rem 0 1.4rem}
.meta b{font-weight:600} .meta{overflow-wrap:anywhere}
.result{display:flex;align-items:center;gap:1.6rem;margin:0 0 1.8rem}
.grade{width:7.2rem;height:7.2rem;flex:none;display:grid;place-items:center;color:var(--red);
  font:italic 600 4.4rem/1 var(--serif);border:3px solid var(--red);border-radius:52% 48% 55% 45%/48% 55% 45% 52%;transform:rotate(-6deg)}
.score{font:600 2.4rem/1 var(--serif)} .score small{font-size:1.1rem;color:var(--soft);font-weight:400}
.verdict{margin:.35rem 0 0;max-width:24rem}
.stamp{flex:none;margin:.3rem .2rem 0 0;padding:.5rem 1rem;border:5px double currentColor;border-radius:6px;
  font:800 1.45rem/1.1 var(--sans);letter-spacing:.08em;text-transform:uppercase;text-align:center;transform:rotate(8deg);
  filter:url(#ink);opacity:.9;max-width:13rem;animation:thunk .5s cubic-bezier(.2,1.6,.4,1) .25s both}
.stamp span{display:block;font-size:.78rem;letter-spacing:.12em;margin-top:.2rem}
.stamp.red{color:var(--red)} .stamp.green{color:var(--green)} .stamp.amber{color:var(--amber)}
@keyframes thunk{from{transform:rotate(14deg) scale(1.9);opacity:0}to{transform:rotate(8deg) scale(1);opacity:.9}}
table{width:100%;border-collapse:collapse;font-family:var(--serif);margin:0 0 1.8rem}
caption{text-align:left;font:600 1.25rem var(--serif);padding-bottom:.4rem}
th,td{padding:.35rem .5rem;text-align:left;border-bottom:1px solid var(--rule)}
thead th{font-weight:600;border-bottom:2px solid var(--ink)} tbody th{font-weight:400} td.n,th.n{text-align:center;width:4.6rem}
td.g{font:italic 600 1.35rem var(--serif);text-align:center;width:4rem}
.gA,.gB{color:var(--green)} .gC,.gD{color:var(--amber)} .gF{color:var(--red)}
h2{font:600 1.25rem var(--serif);margin:0 0 .3rem}
.fixes{margin:0 0 1.8rem}
.area{margin:0 0 1rem} .area h3{font:600 1.05rem var(--serif);margin:0 0 .25rem}
.area ul{margin:0;padding:0;list-style:none}
.area li{display:grid;grid-template-columns:4.6rem 1fr;gap:.6rem;padding:.3rem 0;border-bottom:1px dotted var(--rule)}
.mark{font:700 .8rem/1.5 var(--sans);text-align:center;border-radius:3px;height:fit-content;padding:0 .3rem}
.mark.FAIL{color:#fff;background:var(--red)} .mark.WARN{color:var(--amber);border:1.5px solid var(--amber)} .mark.PASS{color:var(--green);border:1.5px solid var(--green)}
details{margin:0 0 1.8rem} summary{cursor:pointer;font:600 1.05rem var(--serif)}
details .area{margin-top:.8rem}
.remark{display:flex;justify-content:space-between;align-items:flex-end;gap:1.5rem;border-top:2px solid var(--ink);padding-top:1rem}
.remark p{margin:0;font:italic 1.05rem/1.75rem var(--serif);max-width:30rem}
.sign{flex:none;text-align:center;font:.85rem var(--sans);color:var(--soft)}
.seal{width:5.2rem;height:5.2rem;margin:0 auto .3rem;border:3px solid #2C4A9A;border-radius:50%;color:#2C4A9A;display:grid;place-items:center;
  font:700 .62rem/1.2 var(--sans);letter-spacing:.06em;text-align:center;transform:rotate(-12deg);filter:url(#ink);opacity:.85;
  box-shadow:inset 0 0 0 4px var(--paper),inset 0 0 0 5.5px #2C4A9A}
.again{margin-top:1.8rem;font-size:.95rem}
@media (max-width:40rem){.sheet{padding:1.6rem 1rem 1.4rem 2.6rem;background-image:linear-gradient(90deg,transparent 1.8rem,var(--margin) 1.8rem,var(--margin) calc(1.8rem + 1px),transparent calc(1.8rem + 1px)),repeating-linear-gradient(180deg,transparent 0 calc(1.75rem - 1px),var(--rule) calc(1.75rem - 1px) 1.75rem)}
  .head{flex-direction:column-reverse} .stamp{align-self:flex-end} .result{gap:1rem} .grade{width:5.6rem;height:5.6rem;font-size:3.4rem}
  table{font-size:.9rem} th,td{padding:.35rem .25rem} td.n,th.n{width:auto} .remark{flex-direction:column;align-items:flex-start}}
@media (prefers-reduced-motion:reduce){.stamp{animation:none}}
@media print{body{background:#fff}.wrap{padding:0}.sheet{box-shadow:none}.noprint{display:none}details{display:block}details>*{display:block}}
</style></head><body>
<svg width="0" height="0" style="position:absolute" aria-hidden="true"><filter id="ink">
 <feTurbulence type="fractalNoise" baseFrequency=".9" numOctaves="2" seed="7" result="n"/>
 <feColorMatrix in="n" type="matrix" values="0 0 0 0 0  0 0 0 0 0  0 0 0 0 0  0 0 0 -1.5 1.55" result="holes"/>
 <feComposite in="SourceGraphic" in2="holes" operator="in" result="worn"/>
 <feDisplacementMap in="worn" in2="n" scale="1.6"/></filter></svg>
<main class="wrap"><div class="sheet">
{% if card %}
 <div class="head">
  <div>
   <h1>APA 7 Format Report Card</h1>
   <p class="meta"><b>Report:</b> {{ name }}<br><b>Pages:</b> {{ pages }}<br><b>Checked on:</b> {{ today }}</p>
  </div>
  <div class="stamp {{ stamp.color }}" role="img" aria-label="Stamp: {{ stamp.text }}">{{ stamp.text }}<span>{{ stamp.sub }}</span></div>
 </div>
 <div class="result" role="status">
  <div class="grade" aria-label="Grade {{ grade }}">{{ grade }}</div>
  <div><div class="score">{{ pct }}<small> / 100</small></div>
   <p class="verdict">{{ fails }} fail, {{ warns }} warn. {{ stamp.line }}</p></div>
 </div>
 <table>
  <caption>Marks by area</caption>
  <thead><tr><th scope="col">Area</th><th class="n" scope="col">Passed</th><th class="n" scope="col">To fix</th><th class="n" scope="col">Check</th><th class="n" scope="col">Grade</th></tr></thead>
  <tbody>{% for a in card %}<tr><th scope="row">{{ a.name }}</th><td class="n">{{ a.passed }}</td><td class="n">{{ a.fails or "–" }}</td><td class="n">{{ a.warns or "–" }}</td><td class="g g{{ a.grade }}">{{ a.grade }}</td></tr>{% endfor %}</tbody>
 </table>
 {% if fails or warns %}
 <section class="fixes"><h2>Corrections</h2>
  <p class="fine">Fix every <b>Fail</b>. A <b>Check</b> is the checker's best guess: read the text it points to and decide. One mistake can show up more than once, so fix the first item in each area and check again.</p>
  {% for a in card if a.fails or a.warns %}<div class="area"><h3>{{ a.name }}</h3><ul>
   {% for s, m in a.rows|sort(attribute=0) if s != "PASS" %}<li><span class="mark {{ s }}">{{ "Fail" if s == "FAIL" else "Check" }}</span><span>{{ m }}</span></li>{% endfor %}
  </ul></div>{% endfor %}
 </section>
 {% endif %}
 <details><summary>What passed ({{ passes }})</summary>
  {% for a in card if a.passed %}<div class="area"><h3>{{ a.name }}</h3><ul>
   {% for s, m in a.rows if s == "PASS" %}<li><span class="mark PASS">Pass</span><span>{{ m }}</span></li>{% endfor %}
  </ul></div>{% endfor %}
 </details>
 <div class="remark">
  <p>{{ stamp.remark }} This is a format score only, not your project mark: it cannot judge your writing, your content, or your sources.</p>
  <div class="sign"><div class="seal" aria-hidden="true">APA<br>7th ed.<br>CHECKED</div>Format checker</div>
 </div>
 <p class="again noprint"><a href="/">Check another report</a> · <a href="{{ repo }}">Guidelines and sample report</a></p>
{% else %}
 <h1>APA 7 Format Report Card</h1>
 <p class="lede">Upload your project report as a PDF. You get a format score, a grade for each area, and a list of exactly what to fix. Read the <a href="{{ repo }}">guidelines and sample report</a> first.</p>
 <form class="form" method="post" action="/" enctype="multipart/form-data" onsubmit="var b=this.querySelector('button');b.disabled=true;b.textContent='Checking your report…'">
  <label for="pdf">Your report (PDF, up to {{ max_mb }} MB)</label>
  <div class="drop"><input id="pdf" type="file" name="pdf" accept="application/pdf,.pdf" required><button type="submit">Check my report</button></div>
  <p class="fine">Export from Word with File, Save As, PDF. Scanned PDFs can't be checked. Your file is deleted as soon as the check finishes; nothing is stored.</p>
 </form>
 {% if error %}<p class="error" role="alert">{{ error }}</p>{% endif %}
{% endif %}
</div></main>
</body></html>"""


def page(**kw):
    return render_template_string(PAGE, repo=REPO, max_mb=MAX_MB, **kw)


def stamp_for(fails, warns):
    if fails == 0 and warns == 0:
        return dict(text="Approved", sub="ready to submit", color="green", line="Every format check passed.",
                    remark="The format follows the department's APA 7 rules. Read it through once more before you submit.")
    if fails == 0:
        return dict(text="Approved", sub="with notes", color="amber", line="No failures; look at the items marked Check.",
                    remark="The format passes. Look at each item marked Check and decide whether it needs a change.")
    return dict(text="Revise", sub="and resubmit", color="red", line="Fix the failures below, then check again.",
                remark=f"{fails} format rule{'s are' if fails > 1 else ' is'} not met yet. Fix the items marked Fail, area by area, and check the report again.")


@app.get("/")
def index():
    return page()


@app.post("/")
def check():
    f = request.files.get("pdf")
    if not f or not f.filename:
        return page(error="Choose a PDF file first."), 400
    with tempfile.TemporaryDirectory() as d:
        path = os.path.join(d, "report.pdf")
        f.save(path)
        with open(path, "rb") as fh:
            if fh.read(5) != b"%PDF-":
                return page(error=f"{f.filename} is not a PDF. Export your report from Word as PDF."), 400
        try:
            r = subprocess.run([sys.executable, str(CHECKER), path], capture_output=True, text=True, timeout=90, cwd=d)
        except subprocess.TimeoutExpired:
            return page(error="The check took too long. Is the PDF very large or full of images?"), 500
    rows = [(l[1:5], l[7:]) for l in r.stdout.splitlines() if l[:1] == "[" and l[1:5] in ("PASS", "WARN", "FAIL", "INFO")]
    summary = [l for l in r.stdout.splitlines() if " fail, " in l]
    if not summary:  # checker crashed: damaged, encrypted or unusual PDF
        app.logger.warning("checker error: %s", r.stderr[-500:])
        return page(error="This PDF could not be read. Is it password-protected or damaged? Re-export it from Word and try again."), 422
    fails = sum(s == "FAIL" for s, _ in rows)
    warns = sum(s == "WARN" for s, _ in rows)
    pct, grade = score(rows)
    pages = next((m.split()[0] for s, m in rows if s == "INFO" and m.endswith(" pages")), "?")
    return page(card=report_card(rows), pct=pct, grade=grade, fails=fails, warns=warns, passes=sum(weight(m) for s, m in rows if s == "PASS"),
                stamp=stamp_for(fails, warns), name=f.filename, pages=pages,
                today=datetime.date.today().strftime("%B %-d, %Y"))


@app.errorhandler(413)
def too_big(_):
    return page(error=f"That file is over {MAX_MB} MB. Compress the images in Word (File, Compress Pictures) and export again."), 413


@app.get("/health")
def health():
    return "ok"


def keep_awake():
    """Render's free plan sleeps after 15 idle minutes; ping our own public URL every 10."""
    url = os.environ.get("RENDER_EXTERNAL_URL")  # set by Render; absent locally
    while url:
        time.sleep(600)
        try:
            urllib.request.urlopen(url + "/health", timeout=30).read()
            print("keep-awake ping ok", flush=True)
        except Exception as e:
            app.logger.warning("keep-awake ping failed: %s", e)


threading.Thread(target=keep_awake, daemon=True).start()
