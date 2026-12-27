"""Web front end for tools/apa7check.py: upload a PDF, get a format report card."""
import base64, collections, datetime, hashlib, hmac, os, queue, re, secrets, shutil, subprocess, sys, tempfile, threading, time, urllib.parse, urllib.request
from pathlib import Path
from flask import Flask, redirect, request, render_template_string

CHECKER = Path(__file__).resolve().parent.parent / "tools" / "apa7check.py"
MAX_MB = 20
REPO = "https://github.com/GomendraProject/project-guidelines"
GUIDE = REPO + "/raw/main/out/APA7-Project-Report-Guidelines.pdf"
# one check at a time: on 0.1 CPU parallel checks only slow each other down
JOBS = {}                       # id -> dict(state=waiting|done|error, ...); single gunicorn worker, so memory is shared
LINE = collections.deque()      # ids waiting, in order
TODO = queue.Queue()
MAX_LINE, KEEP_S = 30, 600      # queue cap; finished results kept 10 minutes
avg_s = 10.0                    # running average check time, for the wait estimate
SECRET = os.environ.get("CARD_SECRET", "").encode()
if not SECRET:
    SECRET = secrets.token_bytes(32)
    print("CARD_SECRET not set: verification codes stop working after a restart", flush=True)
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
    ("Appendices and checklist", r"Appendi|GitHub|AI tools|^Content the guide expects"),
    ("Title page", r"[Tt]itle page|^Title "),
    ("Abstract and keywords", r"[Aa]bstract|[Kk]eyword"),
    ("Tables, figures and code", r"\bTable \w+|\bFigure \w+|table labels|figure labels|tables|figures|Note\.|equation|code listing|^Low-resolution"),
    ("Citations and references", r"[Cc]itation|[Rr]eference|cited|et al|DOI|'&'|Wikipedia|Retrieved"),
    ("Contents and headings", r"[Hh]eading|Chapter|sub-section|Parts are out of order"),
    ("Page setup", r"."),
]
# message pattern -> (guide section, PDF page of the guide, what to do in Word); first match wins
FIXES = [
    (r"^British", "5.2", 7, "Review, Language, Set Proofing Language: English (United States), then accept Word's spelling suggestions."),
    (r"^(?:Long sentences|Passive|Wordy|Filler|Informal|Repeated words|Three sentences|Contractions|Exclamation|Refer to yourself|Emojis|Latin|Refer to tables|Sentences starting|Two spaces)",
     "5.2", 7, "Rewrite the sentences listed. Review, Editor in Word points out many of them as you type."),
    (r"^Abbreviations", "5.4", 7, "Write the term in full the first time, with the abbreviation in parentheses: graphical user interface (GUI). Then use the abbreviation."),
    (r"^(?:Numbers|Statistics)", "5.5", 8, "Words for zero to nine (three users), numerals from 10 (12 users); numerals always with units (5 ms) and statistics."),
    (r"^Quotations", "5.6", 8, "Add the page or paragraph number to the citation: (Author, 2020, p. 47). Quotes of 40 words or more go in an indented block without quotation marks."),
    (r"^Page numbers?", "2", 4, "Insert, Page Number, Top of Page, Plain Number 3. Then Page Number, Format Page Numbers: 1, 2, 3 and Start at 1. Delete section breaks that restart the numbering or switch to i, ii, iii."),
    (r"[Rr]unning head", "2", 4, "Double-click the header and delete the running head; student papers have only the page number."),
    (r"AI tools", "10", 14, "Add a short paragraph to Methodology naming the AI tools you used and what for, or saying you used none."),
    (r"GitHub", "13", 15, "Add the repository address (https://github.com/user/project) in the Implementation chapter."),
    (r"^Content the guide expects", "1", 3, "Add a section on each missing topic; Section 1 lists what each chapter should contain."),
    (r"[Tt]able of contents", "1", 3, "References, Table of Contents, Custom Table of Contents, Show levels: 2. After editing, right-click it and choose Update Field, Update entire table."),
    (r"^\d+ headings|^\d+ unnumbered bold|[Hh]eadings? (?:must|may|are)|[Hh]eading|^Chapter|^A section with sub-sections|Parts are out of order", "5.1", 6,
     "Use the Heading 1, 2 and 3 styles (Home, Styles) instead of formatting by hand, and set them up once as in Section 11: 12 pt, bold, black, no extra spacing."),
    (r"^DOIs", "8.2", 11, "Copy each DOI from the publisher's page, or search the title at search.crossref.org. Write it as https://doi.org/10.xxxx/xxxx. If you can't find the work, don't cite it."),
    (r"^Reference links", "8.2", 11, "Open each link. Use the current address, or an archived copy from web.archive.org with its date."),
    (r"^Low-resolution", "6.1", 9, "Insert the original screenshot file (Insert, Pictures) instead of pasting a resized copy. In File, Options, Advanced, tick 'Do not compress images in file'."),
    (r"code listing", "6.2", 10, "Move the full listing to an appendix; keep only the few lines you explain in the text."),
    (r"equation", "6.3", 10, "Put the equation number in parentheses at the right margin, for example with a borderless three-column table."),
    (r"[Kk]eyword", "4", 6, "Type 'Keywords:' in italics, indent the line 0.5 inch (1.27 cm), list 3-5 keywords separated by commas, no full stop at the end."),
    (r"[Aa]bstract", "4", 6, "One paragraph of 150-250 words, not indented, double spaced, no citations. Heading 'Abstract' bold and centered."),
    (r"[Tt]itle page|^Title ", "3", 5, "Copy the title page from the sample Word file and replace the text. Remove logos, borders, labels like 'Submitted by', and any extra lines."),
    (r"[Tt]able labels|[Ff]igure labels|'Table |'Figure |\bTable \d|\bFigure \d|tables|figures", "6", 8,
     "Label line: 'Table 1' in bold, alone, flush left, no colon. Next line: the title in italic title case. Number straight through the report and mention each one in the text before it appears."),
    (r"[Cc]itation|cited|et al|'&'|Cite", "7", 10, "Parenthetical: (Author, 2020). Narrative: Author (2020). Use 'and' in a sentence and '&' inside parentheses. Three or more authors: first author et al."),
    (r"[Rr]eference|Bibliography|Wikipedia|Retrieved", "8.1", 11, "Select the list, Paragraph, Special: Hanging, 1.27 cm, double spacing, no numbers or bullets. Sort A to Z with Home, Sort."),
    (r"Appendi", "9", 14, "Start each appendix on a new page: 'Appendix A' bold and centered, its title on the next line bold and centered. Mention each appendix in the text."),
    (r"Paper size|landscape", "2", 4, "Layout, Size, A4. Keep pages portrait unless a table cannot fit."),
    (r"[Ff]ont", "2", 4, "Right-click the Normal style (Home, Styles), Modify: Times New Roman 12 (or another allowed font). Then select all text (Ctrl+A) and press Ctrl+Space to clear manual font changes."),
    (r"[Cc]olou?red", "2", 4, "Select the text, Font Color, Automatic. For links, change the Hyperlink style's colour to Automatic."),
    (r"margin", "2", 4, "Layout, Margins, Normal: 2.54 cm (1 inch) on every side. Check that no table or picture sticks out past the margin."),
    (r"[Ll]ine spacing|double spaced|less than double", "2", 4, "Select all (Ctrl+A), Paragraph settings, Line spacing: Double, Spacing Before and After: 0 pt."),
    (r"[Ee]xtra space|space before|space after|spacing before", "2", 4, "Select all (Ctrl+A), Paragraph settings, Spacing Before and After: 0 pt. Don't add blank lines between paragraphs."),
    (r"indent", "5.2", 7, "Modify the Normal style, Format, Paragraph, Special: First line, 1.27 cm (0.5 inch). Don't indent with Tab or spaces."),
    (r"[Jj]ustified", "5.2", 7, "Select the text and press Ctrl+L (Align Left). APA text has a ragged right edge."),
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


def fix_for(msg):
    return next((dict(sec=sec, page=pg, steps=steps) for pat, sec, pg, steps in FIXES if re.search(pat, msg)), None)


def card_code(digest, pct):
    """Ties a card to one file and one score: HMAC over the PDF's SHA-256 and the score."""
    mac = hmac.new(SECRET, f"{digest}|{pct}".encode(), hashlib.sha256).digest()
    c = base64.b32encode(mac).decode()[:12]
    return f"{c[:4]}-{c[4:8]}-{c[8:]}"


def locate(pdf, rows, limit=8):
    """Message -> {page, img (data URI), box (% of page) or None} for messages that name a page.
    shortcut: thumbnails are rendered during the request (about 1 s a page on 0.1 CPU), so only the first `limit` pages."""
    where, pages = {}, {}
    for s, m in rows:
        if s not in ("FAIL", "WARN"):
            continue
        n = re.search(r"\bp(\d+)\b|\bpages? (\d+)|\bon page (\d+)", m)
        if not n:
            continue
        n = int(next(g for g in n.groups() if g))
        if n not in pages:
            if len(pages) >= limit:
                continue
            jpg = subprocess.run(["pdftoppm", "-f", str(n), "-l", str(n), "-r", "45", "-gray", "-jpeg", "-jpegopt", "quality=70", pdf],
                                 capture_output=True, timeout=30).stdout
            box = subprocess.run(["pdftotext", "-bbox", "-f", str(n), "-l", str(n), pdf, "-"], capture_output=True, text=True, timeout=30).stdout
            pages[n] = (base64.b64encode(jpg).decode() if jpg else None, box)
        img, box = pages[n]
        if img:
            where[m] = dict(page=n, img="data:image/jpeg;base64," + img, box=find_box(box, m))
    return where


def find_box(bbox_html, msg):
    """Outline the first quoted snippet in the message ('...') on the page, as percentages."""
    q = re.search(r"'([^']{4,})'", msg)
    size = re.search(r'<page width="([\d.]+)" height="([\d.]+)"', bbox_html)
    if not q or not size:
        return None
    norm = lambda t: re.sub(r"\W", "", t.lower())
    want = [norm(w) for w in q.group(1).replace("...", " ").split() if norm(w)][:3]
    words = [(float(a), float(b), float(c), float(d), norm(html_unescape(t)))
             for a, b, c, d, t in re.findall(r'<word xMin="([\d.]+)" yMin="([\d.]+)" xMax="([\d.]+)" yMax="([\d.]+)">([^<]*)</word>', bbox_html)]
    W, H = float(size.group(1)), float(size.group(2))
    for i in range(len(words) - len(want) + 1):
        run = words[i:i + len(want)]
        if want and all(w[4].startswith(x) or x.startswith(w[4]) for w, x in zip(run, want) if w[4]):
            x0, y0 = min(w[0] for w in run), min(w[1] for w in run)
            x1, y1 = max(w[2] for w in run), max(w[3] for w in run)
            return dict(l=100 * x0 / W - 1, t=100 * y0 / H - 0.6, w=100 * (x1 - x0) / W + 2, h=100 * (y1 - y0) / H + 1.2)
    return None


def html_unescape(t):
    return t.replace("&amp;", "&").replace("&lt;", "<").replace("&gt;", ">").replace("&quot;", '"').replace("&#39;", "'")


def wrong_link(msg):
    q = urllib.parse.urlencode({"title": "False alarm: " + msg[:70], "labels": "false-alarm",
                                "body": f"The checker said:\n\n> {msg}\n\nWhy this is wrong (what the report actually has):\n\n"})
    return f"{REPO}/issues/new?{q}"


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
{% if waiting %}<meta http-equiv="refresh" content="2">{% endif %}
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
.again button{margin-right:1rem}
.how{margin:.25rem 0 0;font-size:.92rem;color:var(--soft)} .how b{color:var(--ink);font-weight:600}
.tools{display:flex;flex-wrap:wrap;gap:.2rem 1.2rem;align-items:flex-start;margin-top:.2rem;font-size:.88rem}
.where summary{font:600 .88rem var(--sans);color:var(--ink)}
.thumb{position:relative;display:inline-block;margin:.4rem 0;border:1px solid #AFC1DE;box-shadow:0 4px 12px -6px #1D2B6455;max-width:100%}
.thumb img{display:block;width:300px;max-width:100%;height:auto}
.box{position:absolute;border:2.5px solid var(--red);border-radius:40%/30%;box-shadow:0 0 0 3px #B4232A22}
.wrong{color:var(--soft)}
.code{font-size:.85rem;color:var(--soft);margin:1rem 0 0;overflow-wrap:anywhere} .code b{color:var(--ink);letter-spacing:.06em}
.field{font:1rem var(--sans);padding:.45rem .6rem;border:1px solid #AFC1DE;border-radius:4px;max-width:16rem}
.ok{border-left:4px solid var(--green);background:#EAF6EF;padding:.8rem 1rem;margin:1.2rem 0 0;font-weight:600}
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
   <p class="meta"><b>Report:</b> {{ name }}<br><b>Pages:</b> {{ pages }}<br><b>Checked on:</b> {{ today }}{% if partial %}<br><b>Word file:</b> settings only; upload the PDF for the full check{% endif %}</p>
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
  {% set ns = namespace(shown=[]) %}
  {% for a in card if a.fails or a.warns %}<div class="area"><h3>{{ a.name }}</h3><ul>
   {% for s, m in a.rows|sort(attribute=0) if s != "PASS" %}{% set fx = fixes.get(m) %}{% if fx and fx.steps in ns.shown %}{% set fx = None %}{% elif fx %}{% set ns.shown = ns.shown + [fx.steps] %}{% endif %}{% set loc = where.get(m) %}<li><span class="mark {{ s }}">{{ "Fail" if s == "FAIL" else "Check" }}</span><div>
    <span>{{ m }}</span>
    {% if fx %}<p class="how"><b>How to fix:</b> {{ fx.steps }} <a href="{{ guide }}#page={{ fx.page }}" target="_blank" rel="noopener">Guide, Section {{ fx.sec }}</a></p>{% endif %}
    <div class="tools noprint">{% if loc %}<details class="where"><summary>Show page {{ loc.page }}</summary><div class="thumb"><img src="{{ loc.img }}" alt="Page {{ loc.page }} of your report"{% if loc.box %} ><span class="box" style="left:{{ '%.1f'|format(loc.box.l) }}%;top:{{ '%.1f'|format(loc.box.t) }}%;width:{{ '%.1f'|format(loc.box.w) }}%;height:{{ '%.1f'|format(loc.box.h) }}%"></span{% endif %}></div></details>{% endif %}
    <a class="wrong" href="{{ wrong(m) }}" target="_blank" rel="noopener">Wrong? Tell us</a></div>
   </div></li>{% endfor %}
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
 <p class="code">Verification code <b>{{ code }}</b> for this file (SHA-256 {{ digest[:12] }}…) and score {{ pct }}. Your supervisor can confirm it at {{ request.host_url }}verify.</p>
 <p class="again noprint"><button type="button" onclick="document.querySelectorAll('details').forEach(d=>d.open=true);window.print()">Save report card as PDF</button>
  <a href="/">Check another report</a> · <a href="{{ repo }}">Guidelines and sample report</a></p>
{% elif waiting %}
 <h1>Your report is in line</h1>
 <p class="lede" role="status">{% if waiting.pos == 1 %}Checking {{ waiting.name }} now{% else %}{{ waiting.name }} is number {{ waiting.pos }} in line{% endif %}: about {{ waiting.secs }} seconds. Keep this page open; your report card appears here when it's ready.</p>
 <p class="fine">Reports are checked one at a time, in order. Your file is deleted as soon as it's checked.</p>
{% elif verify %}
 <h1>Verify a report card</h1>
 <p class="lede">Upload the student's submitted PDF and type the score and verification code from their report card. The code matches only that exact file and score.</p>
 <form class="form" method="post" action="/verify" enctype="multipart/form-data">
  <label for="pdf">Submitted report (PDF)</label>
  <div class="drop"><input id="pdf" type="file" name="pdf" accept="application/pdf,.pdf,.docx" required></div>
  <label for="score">Score on the card</label><input id="score" name="score" inputmode="numeric" pattern="\d{1,3}" required class="field">
  <label for="code">Verification code</label><input id="code" name="code" required class="field" placeholder="ABCD-EFGH-IJKL">
  <div><button type="submit">Verify</button></div>
 </form>
 {% if verdict %}<p class="{{ 'ok' if verdict.ok else 'error' }}" role="alert">{{ verdict.text }}</p>{% endif %}
 <p class="again"><a href="/">Check a report</a></p>
{% else %}
 <h1>APA 7 Format Report Card</h1>
 <p class="lede">Upload your project report as a PDF. You get a format score, a grade for each area, and a list of exactly what to fix. Read the <a href="{{ repo }}">guidelines and sample report</a> first.</p>
 <form class="form" method="post" action="/" enctype="multipart/form-data" onsubmit="var b=this.querySelector('button');b.disabled=true;b.textContent='Checking your report…'">
  <label for="pdf">Your report (PDF or Word, up to {{ max_mb }} MB)</label>
  <div class="drop"><input id="pdf" type="file" name="pdf" accept="application/pdf,.pdf,.docx" required><button type="submit">Check my report</button></div>
  <p class="fine">Upload the PDF for the full check (export from Word with File, Save As, PDF). A Word file checks your page, font, spacing and heading settings exactly, but not the title page, contents, page numbers or references. Scanned PDFs can't be checked. Reports are checked one at a time, in order. Your file is deleted as soon as it's checked; your results are discarded after 10 minutes.</p>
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


def run_check(path, filename):
    """Run the right checker on path. -> page() keyword arguments for the card, or dict(error=..., status=...)."""
    with open(path, "rb") as fh:
        data = fh.read()
    head, digest = data[:5], hashlib.sha256(data).hexdigest()
    partial = head != b"%PDF-"
    cmd = [sys.executable, str(CHECKER.with_name("docxcheck.py") if partial else CHECKER), path]
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=120, cwd=os.path.dirname(path))
    except subprocess.TimeoutExpired:
        return dict(error="The check took too long. Is the file very large or full of images?", status=500)
    rows = [(l[1:5], l[7:]) for l in r.stdout.splitlines() if l[:1] == "[" and l[1:5] in ("PASS", "WARN", "FAIL", "INFO")]
    if not any(" fail, " in l for l in r.stdout.splitlines()):  # checker crashed: damaged, encrypted or unusual file
        app.logger.warning("checker error: %s", r.stderr[-500:])
        return dict(error="This file could not be read. Is it password-protected or damaged? Re-export it from Word and try again.", status=422)
    where = {} if partial else locate(path, rows)
    fails = sum(s == "FAIL" for s, _ in rows)
    warns = sum(s == "WARN" for s, _ in rows)
    pct, grade = score(rows)
    pages = next((m.split()[0] for s, m in rows if s == "INFO" and m.endswith(" pages")), "?")
    return dict(card=report_card(rows), pct=pct, grade=grade, fails=fails, warns=warns, passes=sum(weight(m) for s, m in rows if s == "PASS"),
                stamp=stamp_for(fails, warns), name=filename, pages=pages, partial=partial,
                fixes={m: fix_for(m) for _, m in rows}, where=where, guide=GUIDE,
                digest=digest, code=card_code(digest, pct), today=datetime.date.today().strftime("%B %-d, %Y"))


def worker():
    """Check queued reports one at a time; delete each file as soon as its check ends."""
    global avg_s
    while True:
        jid = TODO.get()
        job, t0 = JOBS[jid], time.time()
        try:
            job.update(run_check(job["path"], job["name"]))
        except Exception:
            app.logger.exception("check failed")
            job.update(error="Something went wrong while checking this file. Try again.", status=500)
        finally:
            shutil.rmtree(os.path.dirname(job.pop("path")), ignore_errors=True)
            LINE.popleft()
        avg_s = 0.7 * avg_s + 0.3 * (time.time() - t0)
        job.update(state="error" if "error" in job else "done", expires=time.time() + KEEP_S)


def forget_old():
    for jid in [j for j, job in list(JOBS.items()) if job.get("expires", 1e18) < time.time()]:
        JOBS.pop(jid, None)


@app.post("/")
def check():
    f = request.files.get("pdf")
    if not f or not f.filename:
        return page(error="Choose your report file first."), 400
    head = f.stream.read(5); f.stream.seek(0)
    if not (head == b"%PDF-" or (head[:2] == b"PK" and f.filename.lower().endswith(".docx"))):
        return page(error=f"{f.filename} is not a PDF or Word (.docx) file. Export your report from Word as PDF."), 400
    forget_old()
    if len(LINE) >= MAX_LINE:
        return page(error="The checker is full: many reports are waiting. Try again in a few minutes."), 503
    d = tempfile.mkdtemp()
    f.save(os.path.join(d, "upload"))
    jid = secrets.token_urlsafe(16)  # unguessable: the id is the only key to the result
    JOBS[jid] = dict(state="waiting", path=os.path.join(d, "upload"), name=f.filename)
    LINE.append(jid)
    TODO.put(jid)
    return redirect(f"/job/{jid}", 303)


@app.get("/job/<jid>")
def job(jid):
    j = JOBS.get(jid)
    if not j:
        return page(error="This result has expired (results are kept for 10 minutes) or the checker restarted. Upload your report again."), 404
    if j["state"] == "error":
        return page(error=j["error"]), j["status"]
    if j["state"] == "done":
        return page(wrong=wrong_link, **{k: v for k, v in j.items() if k not in ("state", "expires")})
    pos = LINE.index(jid) + 1 if jid in LINE else 1
    return page(waiting=dict(pos=pos, secs=max(5, round(pos * avg_s / 5) * 5), name=j["name"]))


@app.get("/verify")
def verify_form():
    return page(verify=True)


@app.post("/verify")
def verify():
    f, score_in, code = request.files.get("pdf"), request.form.get("score", "").strip(), request.form.get("code", "").strip().upper()
    if not f or not score_in.isdigit() or not code:
        return page(verify=True, verdict=dict(ok=False, text="Give the PDF, the score and the code.")), 400
    digest = hashlib.sha256(f.read()).hexdigest()
    ok = hmac.compare_digest(card_code(digest, int(score_in)), code)
    text = (f"Genuine: this report card (score {score_in}) was issued for exactly this file." if ok else
            "No match. The file was changed after the check, or the score or code on the card is not the one the checker gave.")
    return page(verify=True, verdict=dict(ok=ok, text=text))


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
threading.Thread(target=worker, daemon=True).start()
