"""Web front end for tools/apa7check.py: upload a PDF, see PASS / WARN / FAIL."""
import os, subprocess, sys, tempfile, threading, time, urllib.request
from pathlib import Path
from flask import Flask, request, render_template_string

CHECKER = Path(__file__).resolve().parent.parent / "tools" / "apa7check.py"
MAX_MB = 20
app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = MAX_MB * 1024 * 1024

PAGE = """<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>APA 7 Report Checker</title>
<style>
 body{font:16px/1.5 system-ui,sans-serif;max-width:52rem;margin:2rem auto;padding:0 1rem;color:#1d1d1f}
 h1{font-size:1.6rem;margin-bottom:.2rem} .sub{color:#555;margin-top:0}
 form{border:1px solid #ccc;border-radius:8px;padding:1rem 1.2rem;margin:1.2rem 0;background:#fafafa}
 button{font:inherit;padding:.45rem 1.1rem;border-radius:6px;border:1px solid #1a5fb4;background:#1a5fb4;color:#fff;cursor:pointer}
 button:disabled{opacity:.6}
 .sum{font-size:1.15rem;font-weight:600;padding:.7rem 1rem;border-radius:8px;margin:1rem 0}
 .ok{background:#e6f4ea;color:#14532d} .bad{background:#fdecea;color:#7f1d1d} .err{background:#fff4e5;color:#7a4100}
 ul{list-style:none;padding:0;margin:0} li{padding:.35rem .6rem;border-bottom:1px solid #eee;display:flex;gap:.7rem}
 .tag{font:600 .75rem/1.6 ui-monospace,monospace;min-width:3.4rem;text-align:center;border-radius:4px;height:fit-content}
 .FAIL{background:#c01c28;color:#fff} .WARN{background:#e5a50a;color:#000} .PASS{background:#2e7d32;color:#fff} .INFO{background:#ddd;color:#000}
 small,.note{color:#555} a{color:#1a5fb4}
</style></head><body>
<h1>APA 7 Project Report Checker</h1>
<p class="sub">Checks the format of your report PDF against the department's APA 7 rules.
 Read the <a href="{{ repo }}">guidelines and sample report</a> first.</p>
<form method="post" action="/" enctype="multipart/form-data" onsubmit="this.querySelector('button').disabled=true;this.querySelector('button').textContent='Checking…'">
 <label for="pdf"><strong>Your report (PDF, up to {{ max_mb }} MB)</strong></label><br>
 <input id="pdf" type="file" name="pdf" accept="application/pdf,.pdf" required>
 <button type="submit">Check</button>
 <p class="note">Export from Word with <em>File → Save As → PDF</em>. Scanned PDFs can't be checked.
 Your file is deleted as soon as the check finishes; nothing is stored.</p>
</form>
{% if error %}<div class="sum err" role="alert">{{ error }}</div>{% endif %}
{% if rows %}
 <h2>Results for {{ name }}</h2>
 <div class="sum {{ 'ok' if fails == 0 else 'bad' }}" role="status">{{ fails }} fail, {{ warns }} warn
  {% if fails == 0 %}: the format checks pass.{% else %}: fix every FAIL, then check again.{% endif %}</div>
 <ul>{% for s, m in rows %}<li><span class="tag {{ s }}">{{ s }}</span><span>{{ m }}</span></li>{% endfor %}</ul>
 <p class="note">One mistake can cause several lines (a missing "Chapter 4:" also flags every 4.x heading), so fix the first FAIL
 in each group and re-check. FAIL lines are reliable; WARN lines are educated guesses (abbreviations, spelling, number style), so read the flagged text and decide.
 The tool cannot judge your writing, your content, or whether a source supports your claim.</p>
{% endif %}
</body></html>"""

REPO = "https://github.com/GomendraProject/project-guidelines"


def page(**kw):
    return render_template_string(PAGE, repo=REPO, max_mb=MAX_MB, **kw)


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
    return page(rows=rows, fails=fails, warns=warns, name=f.filename)


@app.errorhandler(413)
def too_big(_):
    return page(error=f"That file is over {MAX_MB} MB. Compress the images in Word (File → Compress Pictures) and export again."), 413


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
