#!/usr/bin/env python3
"""Check a student project report PDF against the department's APA 7 rules.

Usage: python3 apa7check.py report.pdf
Needs only poppler (pdftohtml). Exit code 1 if any check FAILs.

Checks layout, structure, and wording rules a machine can see; tools/RULES.md
lists every rule of the guide and whether it is checked (FAIL), estimated
(WARN), or left to the supervisor (manual: writing quality, content, plagiarism).
"""
import difflib, html, json, os, re, statistics, subprocess, sys, urllib.parse, urllib.request
from concurrent.futures import ThreadPoolExecutor
from collections import Counter

MARGIN, TOL = 72.0, 6.0          # 1 inch in points, tolerance
LEADER = re.compile(r"\.{4,}|…{2,}|(\. ){3,}")  # dot leaders in contents / list-of-figures pages
PAGE_NO = re.compile(r"\d+|[ivxlcdm]+", re.I)
# fonts the guide allows, with their required size (metric twins included)
FONTS = [(r"Times|LiberationSerif|TeXGyreTermes|Tinos", 12, "Times New Roman 12"), (r"Calibri|Carlito", 11, "Calibri 11"),
         (r"Arial|LiberationSans|Arimo|Helvetica", 11, "Arial 11"), (r"Georgia|Gelasio", 11, "Georgia 11"),
         (r"LucidaSans", 10, "Lucida Sans Unicode 10")]
MONO = re.compile(r"Courier|Consola|Mono|Menlo|Monaco|SourceCode|LucidaConsole|Cascadia", re.I)
MINOR = set("a an the and but or nor for so yet as at by in of off on per to up via vs".split())


def not_title_case(t):
    """Words of four or more letters (and the first word) must be capitalised in title case."""
    words = re.findall(r"[A-Za-z][\w'’]*", re.sub(r"^[\d.]+\s*|^Chapter \d+:\s*", "", t))
    return [w for i, w in enumerate(words) if w[0].islower() and not any(c.isupper() or c.isdigit() for c in w[1:])
            and (i == 0 or len(w) >= 4 or w.lower() not in MINOR)]


# abbreviations that are dictionary words or units, so APA needs no definition
KNOWN_ABBR = set("""HTML URL URLs HTTP HTTPS CSS SQL API APIs PDF USB CPU GPU RAM ROM OK AM PM US UK ID IDs TV PC DNA FAQ
    GB MB KB TB GHz MHz IT IQ OS AI SD SE GET POST PUT PATCH DELETE AND OR NOT II III IV VI VII VIII IX XI XII""".split())
BRITISH = re.compile(r"\b(colour\w*|behaviour\w*|favour\w*|honour\w*|neighbour\w*|labour\w*|centre[sd]?|metre[sd]?|catalogue[sd]?|"
                     r"defence|licence|fulfil(ment|s)?|whilst|amongst|judgement|acknowledgement|programmes?|enrolment|grey|"
                     r"modell(ed|ing)|labell(ed|ing)|travell(ed|ing)|cancell(ed|ing)|signall(ed|ing)|"
                     r"(organi|recogni|authori|priori|minimi|maximi|summari|customi|initiali|normali|standardi|visuali|"
                     r"reali|finali|categori|characteri|synchroni|seriali|utili|optimi|apologi|criticis|digiti|sanitis|tokeni|"
                     r"anonymi|memori|emphasi|analy)s(e|ed|es|ing|ation|ations)\b)", re.I)
UNITS = r"%|percent|ms|s|sec|seconds?|minutes?|hours?|days?|weeks?|months?|years?|GB|MB|KB|TB|GHz|MHz|cm|mm|px|pt|inch(es)?|times|x"
# content every report should cover (guide Section 1), as a topic name and the words that show it is there
TOPICS = [("problem statement", r"problem statement|statement of the problem|problem definition"),
          ("objectives", r"objectives?\b"), ("scope", r"\bscope\b"), ("limitations", r"limitations?\b"),
          ("the gap your project fills (literature review)", r"\bgaps?\b"),
          ("development model", r"waterfall|agile|scrum|incremental|iterative|prototyp|spiral|kanban|development model|life ?cycle"),
          ("how requirements were gathered", r"questionnaire|survey|interview|observation|requirements? (?:gathering|elicitation|collection)"),
          ("functional requirements", r"(?<!non-)(?<!non)functional requirements?"), ("non-functional requirements", r"non-?functional requirements?"),
          ("feasibility study", r"feasib"), ("database or data design", r"\bER diagram|entity[- ]relationship|database design|schema|dataset|data ?set"),
          ("test cases or test results", r"test cases?|unit test|integration test|system test|test results?"),
          ("ethics (consent, data protection)", r"consent|ethic|privacy|data protection"),
          ("future work", r"future work|future enhancements?|future scope|recommendations?")]
MIN_PPI = 150      # screenshots at 100% zoom print at about 150-200 ppi; lower means an enlarged image
PASSIVE_MAX = 0.4   # APA 7 (4.13): prefer active voice; passive is fine when the action, not the doer, matters
# writing quality: wordy phrase -> shorter form
WORDY = {"in order to": "to", "due to the fact that": "because", "for the purpose of": "to, for", "in spite of the fact that": "although",
         "at this point in time": "now", "it is important to note that": "cut it", "it should be noted that": "cut it",
         "it is worth noting that": "cut it", "a large number of": "many", "a lot of": "many", "lots of": "many",
         "utilize": "use", "utilise": "use", "utilizes": "uses", "utilized": "used", "utilizing": "using",
         "in the event that": "if", "with regard to": "about", "with respect to": "about", "prior to": "before",
         "has the ability to": "can", "have the ability to": "can", "is able to": "can", "are able to": "can", "make use of": "use",
         "in close proximity to": "near", "each and every": "each", "the majority of": "most"}
FILLER = r"very|really|basically|actually|literally|totally|extremely|quite|simply|definitely"
INFORMAL = (r"stuff|gonna|wanna|kinda|sorta|okay|guys|awesome|cool|tons of|kind of|sort of|a bit|super (?:fast|easy|simple)|"
            r"pretty (?:good|easy|fast|simple|much)|nowadays|in today'?s (?:world|era|time|generation)|in this (?:modern|digital|fast[- ]paced) "
            r"(?:era|world|age)|day by day|plays? a vital role|in the blink of an eye|last but not least|needless to say")
PASSIVE = re.compile(r"\b(?:is|are|was|were|be|been|being)\s+(?:\w+ly\s+)?(?:\w+ed|built|done|made|shown|given|seen|taken|written|"
                     r"chosen|known|found|kept|sent|set|put|run|held|drawn|split|stored|sold|taught|brought|bought|thought)\b", re.I)
SYMBOL = re.compile(r"Symbol|Wingding|CambriaMath|Math|OpenSymbol|Dingbat|STIX|ArialUnicode|Emoji", re.I)


def family(f):
    """'TimesNewRomanPS-BoldMT' -> 'TimesNewRoman'; 'Calibri,Bold' -> 'Calibri'."""
    return re.sub(r"(PS)?MT$|PS$", "", re.split(r"[-,]", f.replace(" ", ""))[0])
results = []                     # (status, message)


def say(status, msg):
    results.append((status, msg))


def pages_of(pdf):
    xml = subprocess.run(["pdftohtml", "-xml", "-i", "-stdout", "-zoom", "1", pdf],
                         capture_output=True, text=True, check=True).stdout
    fonts, pages = {}, []
    for pm in re.finditer(r'<page number="(\d+)"[^>]*height="([\d.]+)" width="([\d.]+)">(.*?)</page>', xml, re.S):
        body = pm.group(4)
        for f in re.finditer(r'<fontspec id="(\d+)" size="([\d.]+)" family="([^"]+)" color="([^"]+)"', body):
            fonts[f.group(1)] = (float(f.group(2)), f.group(3).split("+")[-1], f.group(4).lower())
        runs = []
        for t in re.finditer(r'<text top="([\d.-]+)" left="([\d.-]+)" width="([\d.]+)" height="([\d.]+)" font="(\d+)">(.*?)</text>', body, re.S):
            raw = t.group(6)
            text = html.unescape(re.sub(r"<[^>]+>", "", raw))
            if not text.strip():
                continue
            size, fam, color = fonts[t.group(5)]
            runs.append(dict(top=float(t.group(1)), left=float(t.group(2)), w=float(t.group(3)),
                             h=float(t.group(4)), size=size, fam=fam, color=color, text=text,
                             b="<b>" in raw, i="<i>" in raw))
        pages.append(dict(n=int(pm.group(1)), H=float(pm.group(2)), W=float(pm.group(3)), lines=merge(runs)))
    return pages


def merge(runs):
    """Join runs that share a baseline into lines."""
    lines = []
    for r in sorted(runs, key=lambda r: (r["top"], r["left"])):
        cur = lines[-1] if lines else None
        if cur and abs(cur["top"] - r["top"]) <= 3 and r["size"] >= 9 and cur["size"] >= 9:
            cur["runs"].append(r)
        else:
            lines.append(dict(top=r["top"], size=r["size"], runs=[r]))
    for ln in lines:
        rs = ln["runs"]
        ln["text"] = "".join(r["text"] for r in rs).strip()
        ln["left"] = min(r["left"] for r in rs)
        ln["right"] = max(r["left"] + r["w"] for r in rs)
        ln["bottom"] = max(r["top"] + r["h"] for r in rs)
        main = [r for r in rs if r["text"].strip() and r["size"] >= 9] or rs
        ln["size"] = Counter(r["size"] for r in main).most_common(1)[0][0]
        ln["bold"] = all(r["b"] for r in main)
        ln["italic"] = all(r["i"] for r in main)
    return lines


def centered(ln, W):
    return abs((ln["left"] + ln["right"]) / 2 - W / 2) < 20


def body_lines(p):
    """Lines below the header (the page number lives above the top margin)."""
    return [l for l in p["lines"] if l["top"] >= MARGIN - TOL]


def find_heading(pages, pattern, start=0):
    for p in pages[start:]:
        for l in body_lines(p):
            if l["bold"] and re.fullmatch(pattern, l["text"]):
                return p, l
    return None, None


def first_line_of_page(p, l):
    bl = body_lines(p)
    return bool(bl) and bl[0] is l


def check(pdf):
    pages = pages_of(pdf)
    if not pages:
        say("FAIL", "No text found. Is this a scanned PDF? Export from Word instead.")
        return
    say("INFO", f"{len(pages)} pages")

    # --- page setup -------------------------------------------------------
    W, H = pages[0]["W"], pages[0]["H"]
    if abs(W - 595) < 4 and abs(H - 842) < 4:
        say("PASS", "Paper size is A4")
    else:
        say("FAIL", f"Paper size is {W:.0f} x {H:.0f} pt, not A4 (595 x 842)")

    odd = [p["n"] for p in pages if abs(p["W"] - W) > 4 or abs(p["H"] - H) > 4]
    if odd:
        say("WARN", f"Pages {span(odd)} have a different size or are landscape; use landscape only when a table cannot fit")

    body = [l for p in pages for l in body_lines(p) if l["size"] >= 9]
    chars = Counter()
    for l in body:
        for r in l["runs"]:
            chars[(r["fam"], r["size"])] += len(r["text"])
    (fam, size), _ = chars.most_common(1)[0]
    bodyfam = family(fam)
    allowed = next(((sz, name) for pat, sz, name in FONTS if re.search(pat, bodyfam, re.I)), None)
    if allowed:
        say("PASS", f"Body font is {fam} (allowed: {allowed[1]})")
        say("PASS" if abs(size - allowed[0]) <= 0.6 else "FAIL", f"Body text size is {size:g} pt (needs {allowed[0]} for this font)")
    else:
        say("FAIL", f"Body font is {fam}; use Times New Roman 12 (or Calibri 11, Arial 11, Georgia 11, Lucida Sans Unicode 10)")
    other = Counter()
    for l in body:
        for r in l["runs"]:
            if not MONO.search(r["fam"]) and not SYMBOL.search(r["fam"]) and family(r["fam"]) != bodyfam:
                other[family(r["fam"])] += len(r["text"])
    total = sum(chars.values())
    mixed = [f"{f} ({n / total:.0%})" for f, n in other.most_common(3) if n > 0.01 * total]
    if mixed:
        say("WARN", f"More than one font: {bodyfam} plus {', '.join(mixed)}. Use one font throughout (text inside figure images may differ)")

    colored, colored_head = set(), set()
    for p in pages:
        for l in body_lines(p):
            if re.search(r"https?://|www\.|doi\.org", l["text"]):
                continue  # links may keep their colour
            for r in l["runs"]:
                c = r["color"]
                if r["text"].strip() and re.fullmatch(r"#[0-9a-f]{6}", c) and max(int(c[i:i + 2], 16) for i in (1, 3, 5)) > 0x40:
                    (colored_head if l["bold"] else colored).add(p["n"])
    if colored_head:
        say("FAIL", f"Coloured headings or bold text on pages {span(sorted(colored_head))}; all text must be black")
    if colored:
        say("WARN", f"Coloured text on pages {span(sorted(colored))}; APA text is black")

    bad = []
    for p in pages:
        for l in p["lines"]:
            if l["size"] < 8 or (l["top"] < MARGIN and PAGE_NO.fullmatch(l["text"])):
                continue
            if (l["left"] < MARGIN - TOL or l["right"] > p["W"] - MARGIN + TOL
                    or l["top"] < MARGIN - TOL or l["bottom"] > p["H"] - MARGIN + TOL):
                bad.append(p["n"])
                break
    say("FAIL" if bad else "PASS", "Text stays inside 1-inch margins" + (f"; outside on pages {span(bad)}" if bad else ""))

    gaps = []
    for p in pages:
        bl = [l for l in body_lines(p) if abs(l["size"] - size) < 0.6]
        gaps += [b["top"] - a["top"] for a, b in zip(bl, bl[1:]) if 0 < b["top"] - a["top"] < 45]
    med = statistics.median(gaps) if gaps else 0
    say("PASS" if 2.15 * size <= med <= 2.6 * size else "FAIL",
        f"Line spacing looks {'double' if med >= 2.15 * size else 'less than double'} (median {med:.1f} pt between lines; double is about {2.3 * size:.1f})")

    wrong = []
    for p in pages:
        shown = [l["text"] for l in p["lines"] if l["top"] < MARGIN and PAGE_NO.fullmatch(l["text"])
                 and l["right"] > p["W"] - MARGIN - 30]
        if shown != [str(p["n"])]:
            wrong.append(f"p{p['n']} shows {repr(shown[0]) if shown else 'none'}")
    if wrong:
        say("FAIL", f"Page numbers must run 1, 2, 3 ... from the title page, top right, in Arabic numerals "
            f"(no roman numerals, no restart at Chapter 1). Wrong on {len(wrong)} pages: {'; '.join(wrong[:6])}"
            + (" ..." if len(wrong) > 6 else ""))
    else:
        say("PASS", "Page number top right on every page")

    if any(l["text"].lower().startswith("running head") for p in pages for l in p["lines"]):
        say("FAIL", "Has a 'Running head'; student papers have none")

    # --- title page and abstract -----------------------------------------
    p1 = body_lines(pages[0])
    title = [l for l in p1 if l["bold"] and centered(l, W) and l["top"] < H / 2]
    say("PASS" if title else "FAIL", "Title page has a bold, centered title in the upper half" if title
        else "Page 1: no bold, centered title in the upper half")
    big = sorted({f"{l['size']:g}" for l in p1 if l["size"] > size + 0.6})
    if big:
        say("FAIL", f"Title page uses {', '.join(big)} pt text; everything on it must be {size:g} pt")
    caps = [l["text"] for l in title if sum(c.isupper() for c in l["text"]) > 0.8 * sum(c.isalpha() for c in l["text"]) > 8]
    if caps:
        say("FAIL", f"Title is in capitals ('{caps[0][:40]}'); write it in title case")
    elif title and not_title_case(" ".join(l["text"] for l in title)):
        say("WARN", f"Title may not be in title case: '{not_title_case(' '.join(l['text'] for l in title))[0]}' should be capitalised")
    tp_text = "\n".join(l["text"] for l in p1)
    if title and re.match(r"(a\s+)?(project\s+)?report\s+on\b|project\s+report\b", title[0]["text"], re.I):
        say("WARN", f"Title starts with '{title[0]['text'][:20]}'; the title should state the topic, not 'Report on'")
    if title and title[0]["top"] < MARGIN + 2.5 * 2.3 * size:
        say("WARN", "Title starts too high; begin it three or four double-spaced lines from the top")
    # layout must match the sample: bold title, blank line, then exactly five plain centered lines
    DATE = r"(January|February|March|April|May|June|July|August|September|October|November|December) \d{1,2}, \d{4}"
    lines1 = [l for l in p1 if l["size"] > size - 1.5]           # ignore a small footnote at the page foot
    tl = []
    for l in lines1:                                              # leading bold lines = the title
        if not l["bold"]:
            break
        tl.append(l)
    rest = lines1[len(tl):]
    lay = []
    if not 1 <= len(tl) <= 2:
        lay.append(f"the title should be one or two bold lines (found {len(tl)})")
    if [l for l in lines1 if not centered(l, W)]:
        lay.append("every line must be centered: '" + next(l for l in lines1 if not centered(l, W))["text"][:30] + "'")
    if [l for l in rest if l["bold"]]:
        lay.append("only the title is bold: '" + next(l for l in rest if l["bold"])["text"][:30] + "'")
    if tl and rest and rest[0]["top"] - tl[-1]["top"] < 1.7 * 2.3 * size:
        lay.append("leave one blank double-spaced line between the title and the author")
    roles = ["author(s)", "Department, University", "course code: name", "supervisor", "date"]
    # a long group author list wraps; one name per line (no commas) stays an error
    aff_i = next((i for i, l in enumerate(rest) if re.search(r"Department|School|Faculty", l["text"])), 0)
    if aff_i > 1 and "," in rest[0]["text"]:
        rest = [dict(rest[0], text=" ".join(l["text"] for l in rest[:aff_i]))] + rest[aff_i:]
    if len(rest) != 5:
        lay.append(f"after the title there must be exactly five lines ({'; '.join(roles)}); found {len(rest)}: "
                   + " | ".join(f"'{l['text'][:28]}'" for l in rest[:8]))
        if aff_i > 1:
            lay.append("group members go on one line: 'Asha Shrestha, Bikash Tamang, and Chandra Rai'")
    else:
        a, aff, crs, sup, dt = (l["text"] for l in rest)
        if "," in a and " and " not in a:
            lay.append(f"authors on one line, with 'and' before the last name: '{a[:40]}'")
        if not (re.search(r"Department|School|Faculty", aff) and "," in aff and re.search(r"University|College|Institute|Campus", aff)):
            lay.append(f"line 2 must be 'Department of ..., University name': '{aff[:40]}'")
        if not re.fullmatch(r"[A-Z]{2,5}\s?\d{3}[A-Z]?\s*:\s*\S.*", crs):
            lay.append(f"line 3 must be the course code and name, for example 'CAP 499: Project Work': '{crs[:40]}'")
        if re.search(r"supervis|guide|advis", sup, re.I):
            lay.append(f"line 4 is the supervisor's name alone, no label: '{sup[:40]}'")
        if not re.fullmatch(DATE, dt):
            lay.append(f"line 5 must be the date written in full, for example 'July 10, 2026': '{dt[:40]}'")
    if lay:
        say("FAIL", "Title page must match the sample: " + "; ".join(lay))
    else:
        say("PASS", "Title page layout matches the sample (title, blank line, author, affiliation, course, supervisor, date)")
    if re.search(r"\(\s*\d{4,}\s*\)|\bRoll\b|\bReg(istration)?\.? No|\bSymbol No", tp_text, re.I):
        say("FAIL", "Title page: no roll, registration or symbol numbers after names")
    if re.search(r"Submitted\s+(by|to)", tp_text, re.I):
        say("FAIL", "Title page: no 'Submitted by / Submitted to' block")
    tg = [b["top"] - a["top"] for a, b in zip(p1, p1[1:]) if b["top"] > a["top"] + 3]
    if sum(g < 2.15 * size for g in tg) >= 2:
        say("FAIL", "The title page is not double spaced throughout")
    try:
        imgs = subprocess.run(["pdfimages", "-list", "-f", "1", "-l", "1", pdf], capture_output=True, text=True, timeout=30).stdout
        if len(imgs.strip().splitlines()) > 2:
            say("FAIL", "Title page has an image (logo or picture); APA title pages are text only")
        elif title_page_ink(pdf, pages[0]) > 250:
            say("FAIL", "Title page has a drawing, logo or border; APA title pages are text only")
    except (OSError, subprocess.SubprocessError, ValueError):
        pass

    ap, al = find_heading(pages, r"Abstract")
    if not ap:
        say("FAIL", "No bold 'Abstract' heading")
    else:
        ok = centered(al, W) and first_line_of_page(ap, al)
        say("PASS" if ok else "FAIL", f"'Abstract' heading on page {ap['n']}" + ("" if ok else " is not centered at the top of a new page"))
        words, kw, abs_lines = [], None, []
        for p in pages[ap["n"] - 1:ap["n"] + 1]:
            for l in body_lines(p):
                if p is ap and l["top"] <= al["top"]:
                    continue
                if l["text"].startswith("Keywords"):
                    kw = l
                    break
                if l["bold"] and centered(l, W):
                    break
                words += l["text"].split()
                abs_lines.append(l)
            if kw or len(words) > 400:
                break
        n = len(words)
        say("PASS" if 150 <= n <= 250 else "FAIL", f"Abstract is {n} words (needs 150-250)")
        if not kw:
            say("FAIL", "No 'Keywords:' line after the abstract")
        else:
            say("PASS" if kw["runs"][0]["i"] else "WARN", "Keywords line present" + ("" if kw["runs"][0]["i"] else ", but 'Keywords:' is not italic"))
            kp = next(p for p in pages if any(x is kw for x in p["lines"]))
            kl = body_lines(kp)
            ktext = kw["text"]
            for x in kl[kl.index(kw) + 1:]:
                if abs(x["left"] - MARGIN) > TOL or x["bold"]:
                    break
                ktext += " " + x["text"]
            kws = [k for k in re.sub(r"^Keywords\s*:", "", ktext).split(",") if k.strip()]
            if not 3 <= len(kws) <= 5:
                say("FAIL", f"Give three to five keywords (found {len(kws)})")
            if ktext.rstrip().endswith("."):
                say("FAIL", "No full stop at the end of the keywords")
            if not 25 < kw["left"] - MARGIN < 50:
                say("WARN", "Indent the Keywords line 0.5 inch")
        if abs_lines:
            if abs_lines[0]["left"] > MARGIN + TOL:
                say("FAIL", "The abstract's first line is indented; the abstract is not indented")
            right = max(l["right"] for l in abs_lines)
            breaks = sum(1 for a, b in zip(abs_lines, abs_lines[1:]) if a["right"] < right - 40 and a["text"].rstrip()[-1:] in ".:?!")
            if breaks:
                say("FAIL", f"The abstract must be one paragraph (found {breaks + 1})")
            if re.search(r"\([A-Z][\w&.,' -]+,\s*(\d{4}|n\.d\.)", " ".join(l["text"] for l in abs_lines)):
                say("FAIL", "Do not cite references in the abstract")
            gaps = [b["top"] - a["top"] for a, b in zip(abs_lines, abs_lines[1:]) if 0 < b["top"] - a["top"] < 45]
            if gaps and statistics.median(gaps) < 2.15 * size:
                say("FAIL", f"The abstract is not double spaced ({statistics.median(gaps):.0f} pt between lines)")

    tp, _ = find_heading(pages, r"(Table of )?Contents")
    say("PASS" if tp else "FAIL", f"Table of contents on page {tp['n']}" if tp else "No 'Table of Contents' heading")
    shown_no = {p["n"]: next((l["text"] for l in p["lines"] if l["top"] < MARGIN and PAGE_NO.fullmatch(l["text"])), None)
                for p in pages}
    toc = []
    if tp:
        for p in pages[tp["n"] - 1:tp["n"] + 3]:
            got = [l for l in body_lines(p) if LEADER.search(l["text"])]
            other_head = [l for l in body_lines(p) if l["bold"] and centered(l, W) and not re.match(r"(Table of )?Contents", l["text"])]
            if (not got or other_head) and p is not tp:
                break   # end of the contents: next page has no leaders, or is a list of figures/tables
            for l in got:
                m = re.match(r"(.*?)\s*(?:\.{2,}|…+|(?:\. ){2,})[\s.…]*(\S+)\s*$", l["text"])
                if m:
                    toc.append((p["n"], m.group(1).strip(), m.group(2)))
    def key(t):
        return re.sub(r"[^a-z0-9]", "", t.lower())
    heads = {}
    for p in pages:
        bl = [l for l in body_lines(p) if l["bold"] and not LEADER.search(l["text"])]
        for i, l in enumerate(bl):
            heads.setdefault(key(l["text"]), p["n"])
            if i + 1 < len(bl):   # "Appendix A" + title line below it
                heads.setdefault(key(l["text"] + bl[i + 1]["text"]), p["n"])
    deep = [t for _, t, _ in toc if re.match(r"\d+\.\d+\.\d+", t)]
    if deep:
        say("FAIL", f"The table of contents lists Level 3 headings ({deep[0][:30]} ...); list Levels 1 and 2 only")
    stale, missing = [], []
    for _, t, num in toc:
        pg = heads.get(key(t))
        if pg is None:
            missing.append(t[:30])
        elif shown_no.get(pg) and shown_no[pg] != num:
            stale.append(f"'{t[:25]}' says {num}, is on {shown_no[pg]}")
    if stale:
        say("FAIL", f"Table of contents page numbers are wrong (update the field): {'; '.join(stale[:4])}" + (" ..." if len(stale) > 4 else ""))
    if missing:
        say("WARN", f"Table of contents entries with no matching heading in the text: {', '.join(missing[:4])}" + (" ..." if len(missing) > 4 else ""))
    if toc and not stale and not missing:
        say("PASS", f"Table of contents matches the headings and page numbers ({len(toc)} entries)")
    if tp:
        tl = [l for l in body_lines(tp) if LEADER.search(l["text"])]
        g = [b["top"] - a["top"] for a, b in zip(tl, tl[1:]) if b["top"] > a["top"]]
        if g and statistics.median(g) < 2.15 * size:
            say("WARN", f"The table of contents is not double spaced ({statistics.median(g):.0f} pt between lines)")

    first_ch = next((p["n"] for p in pages for l in body_lines(p) if l["bold"] and re.match(r"Chapter 1\b", l["text"])
                     and not LEADER.search(l["text"])), None)

    # --- chapters and numbered sections ----------------------------------
    rp, rl = find_heading(pages, r"References")
    end = rp["n"] - 1 if rp else len(pages)
    main = pages[:end]
    chapters, problems, ch, s2, s3 = [], [], 0, 0, 0
    subs = Counter()     # number of children per chapter / per N.N
    for p in main:
        for l in body_lines(p):
            if not l["bold"] or LEADER.search(l["text"]):
                continue
            t = l["text"]
            m = re.match(r"Chapter (\d+)\s*:?\s*(.*)", t)
            if m and re.search(r"[A-Za-z)]\s*\d{1,3}$", t):
                continue     # a contents entry without dot leaders ('Chapter 1: Introduction1')
            if m:
                n = int(m.group(1))
                chapters.append(n)
                if n != ch + 1:
                    problems.append(f"p{p['n']}: '{t}' follows Chapter {ch}")
                if not centered(l, W):
                    problems.append(f"p{p['n']}: '{t}' must be centered")
                if not first_line_of_page(p, l):
                    problems.append(f"p{p['n']}: '{t}' must start a new page")
                if ":" not in t:
                    problems.append(f"p{p['n']}: '{t}' needs the form 'Chapter {n}: Title'")
                ch, s2, s3 = n, 0, 0
                continue
            if re.match(r"\d+\.\d+\.\d+\.\d+", t):
                problems.append(f"p{p['n']}: '{t[:40]}' - Levels 4 and 5 are not numbered")
                continue
            m = re.match(r"(\d+)\.(\d+)(?:\.(\d+))?\.?\s*[A-Za-z]", t)
            if not m:
                continue
            a, b, c = int(m.group(1)), int(m.group(2)), m.group(3)
            if a != ch:
                problems.append(f"p{p['n']}: '{t[:40]}' is in Chapter {ch}")
            elif c is None:
                if b != s2 + 1:
                    problems.append(f"p{p['n']}: '{t[:40]}' follows {ch}.{s2}")
                s2, s3 = b, 0
                subs[(a,)] += 1
            else:
                if b != s2 or int(c) != s3 + 1:
                    problems.append(f"p{p['n']}: '{t[:40]}' follows {ch}.{s2}" + (f".{s3}" if s3 else ""))
                s3 = int(c)
                subs[(a, b)] += 1
            if re.match(r"\d+\.\d+\)", t):
                problems.append(f"p{p['n']}: '{t[:40]}' - write '{a}.{b} Title', no bracket")
            if re.match(r"\d+\.\d+\.\s", t):
                problems.append(f"p{p['n']}: '{t[:40]}' - no full stop after the number")
    if not chapters:
        say("FAIL", "No bold 'Chapter N: Title' headings found")
    else:
        say("INFO", f"Chapters found: {', '.join(map(str, chapters))}")
    for pr in problems:
        say("FAIL", "Heading: " + pr)
    if chapters and not problems:
        say("PASS", "Chapter and section numbers are in sequence and correctly placed")
    single = [(".".join(map(str, k)) if len(k) > 1 else f"Chapter {k[0]}") for k, v in subs.items() if v == 1]
    if single:
        say("FAIL", f"A section with sub-sections needs at least two; only one under: {', '.join(single[:6])}")

    # --- heading style ----------------------------------------------------
    sized, l3, l2, notleft, caseless, capsh, stop, font, bottom, loose = [], [], [], [], [], [], [], [], [], []
    for p in pages:
        bl = body_lines(p)
        for i, l in enumerate(bl):
            t = l["text"]
            numbered = re.match(r"\d+\.\d+(\.\d+)?\.?\s*[A-Za-z]", t)
            if (l["bold"] and re.fullmatch(r"(Table|Figure) [A-Z]?\d+", t) or l["bold"] and (numbered or t.startswith("Chapter "))) \
                    and i == len(bl) - 1 and not LEADER.search(t) and p is not pages[-1]:
                bottom.append(f"p{p['n']} '{t[:30]}'")
            if (l["bold"] and not centered(l, W) and not numbered and len(t) < 70 and abs(l["size"] - size) < 0.6
                    and main and p in main[2:] and not re.match(r"(Table|Figure|Note|Chapter)\b", t) and not LEADER.search(t)
                    and abs(l["left"] - MARGIN) < TOL and i + 1 < len(bl) and not bl[i + 1]["bold"]):
                loose.append(f"p{p['n']} '{t[:30]}'")
            if not l["bold"] or LEADER.search(t) or not re.match(
                    r"(Chapter \d+|Abstract$|References$|(Table of )?Contents|List of (Tables|Figures)|Appendix [A-Z]|\d+\.\d+(\.\d+)?\.?\s*[A-Za-z])", t):
                continue
            if abs(l["size"] - size) > 0.6:
                sized.append(f"p{p['n']} '{t[:30]}' {l['size']:g} pt")
            if any(family(r["fam"]) != bodyfam for r in l["runs"] if r["text"].strip()):
                font.append(f"p{p['n']} '{t[:30]}' {family(l['runs'][0]['fam'])}")
            if numbered and abs(l["left"] - MARGIN) > TOL:
                notleft.append(f"p{p['n']} '{t[:30]}'")
            letters = [c for c in t if c.isalpha()]
            if len(letters) > 6 and sum(c.isupper() for c in letters) > 0.8 * len(letters):
                capsh.append(f"p{p['n']} '{t[:30]}'")
            elif not_title_case(t):
                caseless.append(f"p{p['n']} '{t[:30]}' ({not_title_case(t)[0]})")
            if t.endswith(".") and not t.endswith("etc."):
                stop.append(f"p{p['n']} '{t[:30]}'")
            if re.match(r"\d+\.\d+\.\d+\.?\s*[A-Za-z]", t):
                if not l["italic"]:
                    l3.append(f"p{p['n']} '{t[:30]}'")
            elif re.match(r"\d+\.\d+\.?\s*[A-Za-z]", t) and l["italic"]:
                l2.append(f"p{p['n']} '{t[:30]}'")
    for bad, rule in ((sized, f"must be {size:g} pt like the text"), (l3, "are Level 3 and must be bold italic"),
                      (l2, "are Level 2 and must be bold, not italic"), (font, f"must use the body font ({bodyfam})"),
                      (notleft, "are Level 2 or 3 and must be flush left"), (capsh, "are in capitals; use title case"),
                      (stop, "end with a full stop; Levels 1-3 have none"),
                      (bottom, "are left alone at the bottom of a page; set 'Keep with next'")):
        if bad:
            say("FAIL", f"{len(bad)} headings {rule}: {'; '.join(bad[:3])}" + (" ..." if len(bad) > 3 else ""))
    if caseless:
        say("WARN", f"{len(caseless)} headings may not be in title case (capitalise words of four or more letters): {'; '.join(caseless[:3])}"
            + (" ..." if len(caseless) > 3 else ""))
    if loose:
        say("WARN", f"{len(loose)} unnumbered bold lines look like headings. Level 4-5 headings are indented, end with a full stop, "
            f"and run into the paragraph: {'; '.join(loose[:3])}" + (" ..." if len(loose) > 3 else ""))
    if not (sized or l3 or l2 or font or notleft or capsh or stop or bottom):
        say("PASS", "Headings are the text size, with the right bold/italic per level")

    # --- paragraphs -------------------------------------------------------
    def para_line(l):
        return (abs(l["size"] - size) < 0.6 and not l["bold"] and not l["italic"]
                and not (centered(l, W) and l["left"] > MARGIN + 50) and not LEADER.search(l["text"]))
    plines = [body_lines(p) for p in main[2:]]
    flat = [l for bl in plines for l in bl if para_line(l)]
    if len(flat) > 50:
        edge = sorted(l["right"] for l in flat)[int(len(flat) * 0.9)]
        left0 = sorted(l["left"] for l in flat)[int(len(flat) * 0.1)]
        starts = indented = at_edge = 0
        after_end, inside = [], []
        for bl in plines:
            for a, b in zip(bl, bl[1:]):   # only truly consecutive lines: nothing (heading, label) in between
                gap = b["top"] - a["top"]
                if not (para_line(a) and para_line(b)) or not 0 < gap < 45 or re.match(r"[•●▪◦·\-–*]|\(?\d+[.)]|[a-z][.)]\s", b["text"]):
                    continue
                # a short line ending a sentence closes a paragraph (ragged-right lines are short too)
                indent = b["left"] - left0
                if 5 < indent < 25 or indent > 50:   # list items and table cells, not paragraphs
                    continue
                if a["right"] < edge - 40 and a["text"].rstrip()[-1:] in ".:?!)":
                    starts += 1
                    indented += 25 < b["left"] - left0 < 50
                    after_end.append(gap)
                elif abs(b["left"] - left0) < 3:
                    inside.append(gap)
                    at_edge += abs(a["right"] - edge) <= 1.5
        if left0 > MARGIN + TOL:
            say("FAIL", f"Left margin is about {left0 / 72:.2f} inch; it must be 1 inch (no wider binding margin)")
        if W - edge > MARGIN + 14:
            say("FAIL", f"Right margin is about {(W - edge) / 72:.2f} inch; it must be 1 inch")
        med_in = statistics.median(inside) if len(inside) >= 10 else 2.3 * size
        before, after = [], []
        for bl in plines:
            for i, l in enumerate(bl):
                if l["bold"] and re.match(r"\d+\.\d+(\.\d+)?\.?\s*[A-Za-z]", l["text"]):
                    if i > 0 and para_line(bl[i - 1]):
                        before.append(l["top"] - bl[i - 1]["top"])
                    if i + 1 < len(bl) and para_line(bl[i + 1]):
                        after.append(bl[i + 1]["top"] - l["top"])
        for gaps_, where in ((before, "before"), (after, "after")):
            if len(gaps_) >= 3 and statistics.median(gaps_) - med_in > 6:
                say("FAIL", f"Extra space {where} headings (+{statistics.median(gaps_) - med_in:.0f} pt); headings take 0 pt before and after")
        if starts >= 10:
            ok = indented >= 0.5 * starts
            say("PASS" if ok else "FAIL", f"Paragraphs have a 0.5-inch first-line indent" if ok else
                f"Paragraphs need a 0.5-inch first-line indent (only {indented} of {starts} paragraph starts are indented)")
        if len(after_end) >= 10 and len(inside) >= 10:
            extra = statistics.median(after_end) - statistics.median(inside)
            say("FAIL" if extra > 2.5 else "PASS", f"Extra space between paragraphs (+{extra:.0f} pt); set spacing before/after to 0"
                if extra > 2.5 else "No extra space between paragraphs")
        # justified lines are stretched with wide word gaps, which pdftohtml writes as runs of spaces
        full = [(p["n"], l) for p, bl in zip(main[2:], plines) for l in bl if para_line(l) and l["right"] > edge - 40]
        wide = [n for n, l in full if re.search(r"[a-z,] {2,}[a-zA-Z(]", l["text"].rstrip())]
        edge_share = at_edge / len(inside) if len(inside) >= 20 else 0
        if (full and len(wide) > 0.05 * len(full)) or edge_share > 0.7:
            say("FAIL", f"Text is justified ({edge_share:.0%} of lines end exactly at the margin, {len(wide)} visibly stretched); APA text is left-aligned with a ragged right edge")
        elif len(wide) >= 3:
            say("WARN", f"Some paragraphs look justified (stretched lines on pages {span(sorted(set(wide)))}); use left alignment")
        elif full:
            say("PASS", "Text is left-aligned")
        if not wide:   # in justified text wide gaps are stretching, not typed spaces
            two = [p["n"] for p, bl in zip(main[2:], plines) for l in bl if para_line(l) and re.search(r"[a-z)][.?!]  +[A-Z]", l["text"])]
            if len(two) >= 3:
                say("WARN", f"Two spaces after full stops (pages {span(sorted(set(two)))}); use one")

    # --- tables and figures ----------------------------------------------
    text_main = " ".join(l["text"] for p in main for l in body_lines(p) if not LEADER.search(l["text"]))
    all_lines = [(p, l) for p in pages for l in body_lines(p) if not LEADER.search(l["text"])]
    for kind in ("Table", "Figure"):
        nums, issues, style, late_mention = [], [], [], []
        for idx, (p, l) in enumerate(all_lines):
            m = re.fullmatch(kind + r"\s*([A-Z]?)(\d+(?:\.\d+)?)\s*([:.\-–—].*|.*)", l["text"])
            rest = m.group(3).strip() if m else ""
            # a label line is bold, or has a colon/full stop or nothing after the number; else it's prose
            if not m or not (l["bold"] or rest == "" or rest[0] in ":.-–—"):
                continue
            label = m.group(1) + m.group(2)
            if abs(l["left"] - MARGIN) > TOL and not centered(l, W):
                style.append(f"p{p['n']} '{l['text'][:30]}' (not flush left)")
            elif abs(l["left"] - MARGIN) > TOL:
                style.append(f"p{p['n']} '{l['text'][:30]}' (centered; labels are flush left)")
            if rp and p["n"] >= rp["n"] and not m.group(1):
                issues.append(f"p{p['n']}: '{l['text'][:30]}' is in an appendix: number it with the appendix letter ({kind} A1, B1)")
            first = next((j for j, (_, x) in enumerate(all_lines) if j != idx and re.search(rf"\b{kind} {label}\b(?!\s*:)", x["text"])
                          and not x["bold"]), None)
            if first is not None and first > idx and not m.group(1):
                late_mention.append(f"{kind} {label} (p{p['n']})")
            if not l["bold"] or rest:
                style.append(f"p{p['n']} '{l['text'][:30]}'")
            if "." in m.group(2):
                issues.append(f"p{p['n']}: '{l['text']}' - number tables and figures straight through (Table 1, 2, 3)")
            elif not m.group(1):
                n, last = int(m.group(2)), nums[-1] if nums else 0
                if n != last + 1:
                    issues.append(f"p{p['n']}: '{l['text']}' is out of order (expected {kind} {last + 1})")
                nums.append(n)
            nxt = all_lines[idx + 1][1] if idx + 1 < len(all_lines) else None
            if not rest.strip(":.-–— ") and (not nxt or not nxt["italic"] or nxt["bold"]):
                issues.append(f"p{p['n']}: '{l['text']}' needs an italic title on the next line")
            if not m.group(1) and not re.search(rf"\b{kind} {label}\b(?!\s*:)", text_main.replace(l["text"], "", 1)):
                issues.append(f"p{p['n']}: '{l['text']}' is never mentioned in the text")
        if style:
            say("FAIL", f"{len(style)} {kind.lower()} labels are not in APA form: write '{kind} 1' in bold, alone on its line "
                f"(no colon), with the title in italics on the next line. Found: {'; '.join(style[:4])}" + (" ..." if len(style) > 4 else ""))
        for i in issues:
            say("FAIL" if "never" not in i else "WARN", i)
        if late_mention:
            say("WARN", f"Mention each {kind.lower()} in the text before it appears: {', '.join(late_mention[:5])}")
        if not nums and re.search(rf"\b{kind} \d", text_main):
            say("WARN", f"The text mentions {kind.lower()}s, but no '{kind} N' label lines were found")
        say("INFO" if issues or not nums else "PASS", f"{len(nums)} numbered {kind.lower()}s" + ("" if issues or not nums else ", numbered, titled and cited correctly"))

    notes = [(p["n"], l) for p, l in all_lines if re.match(r"Note\s*[:.\-–]", l["text"])]
    bad_notes = [f"p{n} '{l['text'][:12]}'" for n, l in notes if not l["text"].startswith("Note.") or not l["runs"][0]["i"]]
    if bad_notes:
        say("FAIL", f"Table and figure notes start with 'Note.' in italics, with a full stop: {', '.join(bad_notes[:4])}")
    eqs = [f"p{p['n']} '{l['text'][:25]}'" for p in main for l in body_lines(p)
           if centered(l, W) and l["left"] > MARGIN + 40 and "=" in l["text"] and not re.search(r"\(\d+\)\s*$", l["text"])]
    if eqs:
        say("WARN", f"Number displayed equations at the right margin, (1): {', '.join(eqs[:3])}")
    run = longest = 0
    for p in main:
        for l in body_lines(p):
            run = run + 1 if any(MONO.search(r["fam"]) for r in l["runs"]) else 0
            longest = max(longest, run)
    if longest > 25:
        say("WARN", f"A code listing of {longest} lines is in the body; put long code in an appendix")
    blurry = {}   # page -> lowest ppi of a real picture (icons under 100 px skipped)
    for row in subprocess.run(["pdfimages", "-list", pdf], capture_output=True, text=True, timeout=60).stdout.splitlines()[2:]:
        c = row.split()
        if len(c) > 12 and c[2] != "smask" and min(int(c[3]), int(c[4])) >= 100 and c[12].isdigit() and int(c[12]) < MIN_PPI:
            blurry[int(c[0])] = min(int(c[12]), blurry.get(int(c[0]), 999))
    if blurry:
        say("WARN", f"Low-resolution images (under {MIN_PPI} ppi, will look blurry when printed): "
            + ", ".join(f"p{n} ({v} ppi)" for n, v in sorted(blurry.items())[:6])
            + "; insert the original screenshot or export diagrams at higher resolution, and don't enlarge small images")

    # --- wording, abbreviations, numbers (heuristics: WARN) -----------------
    prose_lines = [(p["n"], l) for p in main if first_ch and p["n"] >= first_ch for l in body_lines(p)
                   if abs(l["size"] - size) < 0.6 and not l["bold"] and not LEADER.search(l["text"])
                   and not any(MONO.search(r["fam"]) for r in l["runs"])]
    prose = " ".join(l["text"] for _, l in prose_lines)

    style = []   # one entry per writing-style check: True if it found nothing

    def warn_list(found, msg):
        style.append(not found)
        if found:
            ex = list(dict.fromkeys(found))
            say("WARN", f"{msg}: {', '.join(ex[:5])}" + (" ..." if len(ex) > 5 else ""))

    def inside_parens(i):
        return prose.rfind("(", 0, i) > prose.rfind(")", 0, i)

    warn_list(re.findall(r"\b(?:\w+n['’]t|[Ii]t['’]s|[Tt]hat['’]s|[Tt]here['’]s|[Ll]et['’]s|[Ww]e['’](?:re|ll|ve)|[Tt]hey['’]re|I['’](?:m|ve))\b", prose),
              "Contractions; write formally (do not, it is)")
    warn_list(re.findall(r"\w+!(?=\s|$)", prose), "Exclamation marks in the text")
    warn_list(re.findall(r"\b(?:by the (?:author|researcher)s?|[Tt]he (?:author|researcher)s? (?:has|have|had|is|was|were|believes?|"
                         r"checked|developed|designed|wrote|conducted|used|found|tested|built|implemented|thanks?|would|will|also))\b", prose),
              "Refer to yourself as I or we, not")
    warn_list(re.findall(r"[\U0001F300-\U0001FAFF]", prose), "Emojis in the text")
    warn_list([prose[m.start():m.end() + 15] for m in re.finditer(r"\b(e\.g\.|i\.e\.|etc\.)", prose) if not inside_parens(m.start())],
              "Latin abbreviations outside parentheses; write 'for example', 'that is', 'and so on'")
    warn_list(re.findall(r"\b(?:the )?(?:table|figure|diagram|screenshot)s? (?:below|above)\b|\bthe (?:following|above|below) (?:table|figure|diagram)s?\b", prose, re.I),
              "Refer to tables and figures by number, not")
    warn_list([m.group(0).lower() for m in BRITISH.finditer(prose)], "British spellings; use American English")
    warn_list(re.findall(r"(?:^|[.!?]\s+)(\d+\s+[a-z]+)", prose), "Sentences starting with a numeral; write the number in words")
    warn_list(re.findall(r"(?<![.!?]\s)\b(?:eleven|twelve|thirteen|fourteen|fifteen|sixteen|seventeen|eighteen|nineteen|twenty|thirty|"
                         r"forty|fifty|sixty|seventy|eighty|ninety|hundred)\b(?:[- ]\w+)?", prose),
              "Numbers of 10 and above in words; use numerals")
    small = [m.group(0) for m in re.finditer(rf"(?<!Table )(?<!Figure )(?<!Chapter )(?<!Section )(?<!Step )(?<!Version )(?<!version )"
                                             rf"(?<!Level )(?<!level )(?<!Phase )(?<!Sprint )(?<!page )(?<!p\. )(?<!Item )(?<!Equation )"
                                             rf"(?<!Iteration )(?<!Appendix )(?<![\d.,])\b[1-9] (?!(?:{UNITS})\b)[a-z]{{3,}}s\b", prose)]
    small = [x for x in small if not re.search(r"[A-Z][\w.+-]*\s+$", prose[max(0, prose.find(x) - 25):prose.find(x)])]  # 'TypeScript 7'
    warn_list(small, "Numbers below 10 as numerals; write them in words (three tests), except with units and statistics")
    stat_bad = []
    for _, l in prose_lines:
        for r in l["runs"]:
            for m in re.finditer(r"(?<![\w.])(SD|M|N|n|p|r|t)(\s*)([=<>])(\s*)(-?\.?\d)", r["text"]):
                if not r["i"]:
                    stat_bad.append(f"'{m.group(0)}' not italic")
                if not (m.group(2) and m.group(4)):
                    stat_bad.append(f"'{m.group(0)}' needs spaces around {m.group(3)}")
                if m.group(1) in "pr" and m.group(5).startswith("0"):
                    stat_bad.append(f"'{m.group(0)}' drops the leading zero (p = .03)")
    warn_list(stat_bad, "Statistics format")
    quotes = []
    for m in re.finditer(r"[“\"]([^”\"]{20,600})[”\"]", prose):
        words_q = len(m.group(1).split())
        if words_q >= 40:
            quotes.append(f"'{m.group(1)[:30]}...' ({words_q} words: use a block quotation)")
        near = prose[max(0, m.start() - 150):m.end() + 150]
        cites = re.search(r"\([A-Z][^()]*?,\s*(\d{4}|n\.d\.)|[A-Z][\w'’-]+(?: et al\.)? \((\d{4}|n\.d\.)", near)
        if (words_q >= 8 and cites and "personal communication" not in near   # quoting a source, not a participant
                and not re.search(r"\b(p|pp|para)\.\s?\d", prose[m.end():m.end() + 120])):
            quotes.append(f"'{m.group(1)[:30]}...'")
    warn_list(quotes, "Quotations need a page or paragraph number, (Author, 2020, p. 47)")

    # writing quality (shortcut: surface patterns only; whether the argument holds needs a human or AI reader)
    plain = " ".join(l["text"] for _, l in prose_lines if not all(r["i"] for r in l["runs"]))   # no table/figure titles
    sentences = [x for x in re.split(r"(?<=[A-Za-z0-9)%][.!?])\s+(?=[A-Z“\"])", plain) if re.search(r"[A-Za-z0-9)%][.!?][”\"]?$", x)
                 and len(re.findall(r"[a-z]{3,}[A-Z][a-z]", x)) < 3                                    # table cells run together
                 and not re.search(r"[•▪◦●■➢✓]|\s\d{1,2}[.)]\s|:\s*\d{1,2}[.)]?\s", x)                    # lists glued into one
                 and sum(w[0].isupper() for w in x.split()) <= 0.5 * len(x.split())]           # TOC or figure-name runs
    words_in = lambda x: len(re.findall(r"[A-Za-z][\w'’-]*", x))
    long_s = [x for x in sentences if 40 < words_in(x) <= 80]   # shortcut: longer runs are table cells glued to a sentence; skip them until tables are masked out
    warn_list([f"'{' '.join(x.split()[:8])} ...' ({words_in(x)} words)" for x in long_s],
              f"Long sentences: {len(long_s)} have over 40 words; split them (aim for 15-25)")
    passive = [x for x in sentences if PASSIVE.search(x)]
    share = len(passive) / len(sentences) if sentences else 0
    warn_list([f"'{PASSIVE.search(x).group(0)}'" for x in passive] if share > PASSIVE_MAX else [],
              f"Passive voice in {share:.0%} of sentences; prefer active voice where the doer matters ('we tested', not 'it was tested')")
    warn_list([f"{m.group(0)} ({WORDY[m.group(0).lower()]})" for m in re.finditer(rf"\b(?:{'|'.join(WORDY)})\b", prose, re.I)],
              "Wordy phrases; use the shorter form")
    warn_list(re.findall(rf"\b(?:{FILLER})\s+\w+", prose, re.I), "Filler words that add nothing; cut them or give a number")
    warn_list(re.findall(rf"\b(?:{INFORMAL})\b", prose, re.I), "Informal words and clichés; write plainly and formally")
    warn_list([m.group(0) for m in re.finditer(r"\b([a-z]+)\s+\1\b", prose) if m.group(1).lower() not in ("that", "had")],
              "Repeated words (typing slips)")
    starts = [" ".join(x.split()[:2]) for x in sentences]
    warn_list([a for i, a in enumerate(starts[2:], 2) if a == starts[i - 1] == starts[i - 2] and not a[0].isdigit()],
              "Three sentences in a row start the same way; vary them")

    ref_text = " ".join(l["text"] for p in pages[(rp["n"] - 1 if rp else len(pages)):] for l in body_lines(p))
    tokens = [(m.start(), m.group(1)) for m in re.finditer(r"\b([A-Z][A-Za-z0-9]*[A-Z][A-Za-z0-9]*)(?:s\b|\b)", prose)
              if sum(c.isupper() for c in m.group(1)) >= 2 and len(m.group(1)) <= 8 and m.group(1) not in KNOWN_ABBR
              and not any(c.isdigit() for c in m.group(1)) and len(set(m.group(1))) > 1   # IDs (FR8), levels (AA)
              and not re.search(rf"\b{re.escape(m.group(1))}\b", ref_text)              # source names (OWASP, OpenAI)
              and not re.fullmatch(r"[A-Z][a-z]+[A-Z][a-z]+\w*", m.group(1))]   # skip CamelCase names (JavaScript)
    seen, undefined, late, rare = {}, [], [], []
    for i, t in tokens:
        seen.setdefault(t[:-1] if t.endswith("s") and t[:-1].isupper() else t, i)   # RPCs -> RPC
    for t, i in seen.items():
        d = re.search(rf"\(\s*{re.escape(t)}\s*[),;]|\b{re.escape(t)} = [a-z]", prose)   # "(SUS)" or a note's "PK = primary key"
        if not d:
            undefined.append(t)
        elif d.start() > i + 1 and prose[max(0, i - 1)] != "(":
            late.append(t)
        elif "(" in d.group(0) and len(re.findall(rf"\b{re.escape(t)}s?\b", prose)) < 3:   # note definitions are per figure
            rare.append(t)
    warn_list(undefined, "Abbreviations never defined in the text (write the full term, then the abbreviation in parentheses)")
    warn_list(late, "Abbreviations used before they are defined")
    warn_list(rare, "Abbreviations used fewer than three times; write the term in full instead")
    say("PASS", f"{sum(style)} of {len(style)} writing-style checks found nothing")

    # --- references -------------------------------------------------------
    if not rp:
        bp, _ = find_heading(pages, r"(Bibliography|Works Cited|References and Bibliography|Reference List)")
        say("FAIL", f"Label the reference list 'References' (found '{_['text']}' on page {bp['n']})" if bp else "No bold 'References' heading")
        return
    ok = centered(rl, W) and first_line_of_page(rp, rl)
    say("PASS" if ok else "FAIL", f"'References' on page {rp['n']}" + ("" if ok else " must be centered at the top of a new page"))
    ref_lines = []
    for p in pages[rp["n"] - 1:]:
        for l in body_lines(p):
            if p is rp and l["top"] <= rl["top"]:
                continue
            if l["bold"] and (centered(l, W) or l["text"].startswith("Appendix")):
                break
            ref_lines.append(l)
        else:
            continue
        break
    rg = [b["top"] - a["top"] for a, b in zip(ref_lines, ref_lines[1:]) if 0 < b["top"] - a["top"] < 45]
    if rg and statistics.median(rg) < 2.15 * size:
        say("FAIL", f"The reference list is not double spaced ({statistics.median(rg):.0f} pt between lines)")
    entries, ital = [], []
    lefts = Counter(round(l["left"]) for l in ref_lines)
    for l in ref_lines:
        if abs(l["left"] - MARGIN) <= 3:
            entries.append(l["text"])
            ital.append(False)
        elif entries:
            entries[-1] += " " + l["text"]
        if entries:
            ital[-1] |= any(r["i"] and r["text"].strip() for r in l["runs"])
    hanging = sum(v for k, v in lefts.items() if abs(k - MARGIN - 36) <= 3)
    stray = [k for k in lefts if abs(k - MARGIN) > 3 and abs(k - MARGIN - 36) > 3]
    say("PASS" if hanging and not stray else "FAIL",
        f"{len(entries)} reference entries" + (", hanging indent 0.5 in" if hanging and not stray else
                                              " - entries need a 0.5-inch hanging indent"))
    keys = [re.sub(r"[^a-z]", "", e.lower()) for e in entries]
    out = [entries[i + 1][:40] for i in range(len(keys) - 1) if keys[i + 1] < keys[i]]
    for o in out:
        say("FAIL", f"Reference out of alphabetical order: '{o}...'")
    if entries and not out:
        say("PASS", "References are in alphabetical order")
    numbered = [e[:30] for e in entries if re.match(r"\[?\d+[\].)]\s|[•●▪\-–]\s", e)]
    if numbered:
        say("FAIL", f"Do not number or bullet references: '{numbered[0]}'")
    etal = [e[:40] for e in entries if "et al" in e.split("(")[0]]
    if etal:
        say("FAIL", f"List the authors in the reference entry, not 'et al.': '{etal[0]}...'")
    stopurl = [e[-45:] for e in entries if re.search(r"(https?://\S+|doi\.org/\S+)\.$", e)]
    if stopurl:
        say("FAIL", f"No full stop after a DOI or URL at the end of a reference: '...{stopurl[0]}'")
    noital = [e[:35] for e, i in zip(entries, ital) if not i]
    if noital:
        say("WARN", f"{len(noital)} references have no italics (italicize book, webpage, software and dataset titles, and journal name + volume): '{noital[0]}...'")
    tc = []
    for e in entries:
        m = re.search(r"\)\.\s+(.+?)(?:\.\s|\s\[|$)", e)
        if m:
            ws = re.findall(r"[A-Za-z][\w'’-]*", re.sub(r"[:—–?]\s*\w+", "", m.group(1)))[1:]
            long_ = [w for w in ws if len(w) >= 4 and not any(c.isupper() for c in w[1:])]
            capd = [w for w in long_ if w[0].isupper()]
            if len(capd) >= 3 and len(capd) >= 0.8 * len(long_):   # proper names alone don't make a title title-case
                tc.append(m.group(1)[:40])
    if tc:
        say("WARN", f"{len(tc)} reference titles look like title case; use sentence case (only the first word, the first word after a colon, and proper nouns capitalized): '{tc[0]}...'")
    def year_of(e):
        m = re.search(r"\((\d{4})", e)
        return int(m.group(1)) if m else None
    order = [entries[i + 1][:35] for i in range(len(entries) - 1)
             if entries[i].split("(")[0] == entries[i + 1].split("(")[0] and year_of(entries[i]) and year_of(entries[i + 1])
             and year_of(entries[i + 1]) < year_of(entries[i])]
    if order:
        say("FAIL", f"Works by the same author go oldest first: '{order[0]}...'")
    if any("wikipedia.org" in e.lower() for e in entries):
        say("WARN", "Wikipedia is cited; find and cite the original source")
    checked = verify_refs(entries)
    if checked is None:
        say("INFO", "References not checked online (no internet connection)")
    else:
        bad = [c for c in checked if c.startswith("DOI")]
        dead = [c for c in checked if not c.startswith("DOI")]
        say("FAIL" if bad else "PASS", "DOIs: " + ("; ".join(bad[:4]) + ". Copy each DOI from the publisher's page; a made-up or "
            "mistyped DOI means the source can't be found" if bad else "every DOI in the references exists and matches its work"))
        if dead:
            say("WARN", f"Reference links that don't open: {'; '.join(dead[:4])}. Update the URL or cite an archived copy")
    for e in entries:
        if re.search(r"\bdoi:\s*10\.", e, re.I) or "dx.doi.org" in e:
            say("FAIL", f"Old DOI format, use https://doi.org/...: '{e[:50]}...'")
        if "Retrieved from" in e and "Retrieved from" not in e.split(",")[0]:
            if not re.search(r"Retrieved \w+ \d", e):
                say("WARN", f"'Retrieved from' is APA 6; give the URL alone: '{e[:50]}...'")
        if not re.search(r"\((\d{4}[a-z]?|n\.d\.)(, [^)]*)?\)", e):
            say("WARN", f"No (year) found in reference: '{e[:50]}...'")

    # --- citations vs references -----------------------------------------
    cited = text_main
    uncited = []
    authors = []   # (author part, year) per entry
    for e in entries:
        m = re.search(r"\((\d{4}[a-z]?|n\.d\.)", e)
        if not m:
            continue
        auth, year = e[:m.start()], m.group(1)
        authors.append((auth, year))
        first = re.match(r"[^\s,.]+", auth)
        name = first.group(0) if first else ""
        abbr = re.search(r"\[([A-Z]{2,})\]", auth)
        found = any(re.search(re.escape(n) + r"[^;)]{0,90}?" + re.escape(year), cited)
                    for n in filter(None, [name, abbr and abbr.group(1)]))
        if not found:
            uncited.append(f"{name} ({year})")
    if entries and len(uncited) == len(authors):
        say("FAIL", f"No in-text citations found: none of the {len(entries)} references is cited as (Author, year) or Author (year)")
        uncited = []
    for u in uncited:
        say("WARN", f"Reference not cited in the text: {u}")
    orphans = set()
    for m in re.finditer(r"\(([^()]*?\b(\d{4}[a-z]?|n\.d\.))\)|([A-Z][\w'’-]+)(?: et al\.| (?:and|&) [A-Z][\w'’-]+)? \((\d{4}[a-z]?|n\.d\.)(?=[),;])", cited):
        parts = m.group(1).split(";") if m.group(1) else [f"{m.group(3)}, {m.group(4)}"]
        for part in parts:
            if "personal communication" in part:
                continue
            part = part.split("as cited in")[-1]   # only the secondary source is in the references
            ym = re.search(r"(\d{4}[a-z]?|n\.d\.)\s*(?:,.*)?$", part.strip())
            nm = re.match(r"\s*(?:e\.g\.,\s*|see\s+|also\s+)*([A-Z][\w'’-]+)", part)
            if not (ym and nm):
                continue
            name, year = nm.group(1), ym.group(1)
            if name in {"Table", "Figure", "Chapter", "Section", "Appendix"}:
                continue
            # group author abbreviated in the text: "International Organization for Standardization (ISO, 2011)"
            defined = name.isupper() and any(f"{a.strip(' .')} ({name}" in cited for a, _ in authors)
            if not defined and not any(year == y and name in a for a, y in authors):
                orphans.add(f"{name}, {year}")
            if part.count(",") >= 3 and "et al" not in part and "&" in part:
                say("WARN", f"Use 'et al.' for three or more authors: ({part.strip()[:60]})")
    warn_list = lambda found, msg: found and say("WARN", f"{msg}: {', '.join(list(dict.fromkeys(found))[:4])}")
    amp = re.findall(r"\b[A-Z][\w'’-]+ & [A-Z][\w'’-]+ \((?:\d{4}|n\.d\.)", cited)
    if amp:
        say("FAIL", f"Use 'and' in narrative citations ('&' only inside parentheses): {', '.join(amp[:3])}")
    andp = re.findall(r"\([A-Z][\w'’-]+ and [A-Z][\w'’-]+, (?:\d{4}|n\.d\.)", cited)
    if andp:
        say("FAIL", f"Use '&' between authors inside parentheses: {', '.join(andp[:3])}")
    warn_list(re.findall(r"\((?:[A-Z]\.\s?)+[A-Z][\w'’-]+, (?:\d{4}|n\.d\.)\)", cited), "Use surnames only in citations, no initials")
    warn_list(re.findall(r"\b[A-Z][\w'’-]+, [A-Z][\w'’-]+,? and [A-Z][\w'’-]+ \((?:\d{4}|n\.d\.)", cited), "Use 'et al.' for three or more authors")
    unsorted = []
    for m in re.finditer(r"\(([^()]*\d{4}[a-z]?;[^()]*)\)", cited):
        names = [re.sub(r"^\s*(e\.g\.,|see|also)\s*", "", x).strip().lower() for x in m.group(1).split(";")]
        if names != sorted(names):
            unsorted.append(f"({m.group(1)[:50]})")
    warn_list(unsorted, "List several works in one citation alphabetically")
    for o in sorted(orphans):
        say("FAIL", f"Citation with no matching reference: ({o})")
    if entries and not uncited and not orphans and len(authors) and any(s.startswith("No in-text") for _, s in results) is False:
        say("PASS", "Every citation has a reference and every reference is cited")

    first_app = next((p["n"] for p in pages[rp["n"] - 1:] for l in body_lines(p) if l["bold"] and re.match(r"Appendix\b", l["text"])), None)
    seq = [(n, pg) for n, pg in (("Abstract", ap and ap["n"]), ("Table of Contents", tp and tp["n"]), ("Chapter 1", first_ch),
                                 ("References", rp["n"]), ("Appendices", first_app)) if pg]
    if any(b[1] <= a[1] for a, b in zip(seq, seq[1:])):
        say("FAIL", "Parts are out of order; use title page, abstract, contents, chapters, references, appendices (found: "
            + ", ".join(f"{n} p{pg}" for n, pg in seq) + ")")

    # --- submission checklist items ----------------------------------------
    alltext = " ".join(l["text"] for p in pages for l in p["lines"])
    if not re.search(r"github\.com/[\w.-]+/[\w.-]+", alltext):
        say("FAIL", "Give the GitHub repository URL of the project (submission checklist)")
    c3 = next((i for i, p in enumerate(pages) if any(l["bold"] and re.match(r"Chapter 3\b", l["text"]) and not LEADER.search(l["text"])
                                                     for l in body_lines(p))), None)
    c4 = next((i for i, p in enumerate(pages) if any(l["bold"] and re.match(r"Chapter 4\b", l["text"]) and not LEADER.search(l["text"])
                                                     for l in body_lines(p))), None)
    if c3 is not None:
        meth = " ".join(l["text"] for p in pages[c3:c4 or c3 + 1] for l in body_lines(p))
        if not re.search(r"\b(AI|artificial intelligence|ChatGPT|Copilot|Gemini|Claude|language model|LLM)\b", meth):
            say("WARN", "Chapter 3 does not mention AI tools: say which you used and how, or that you used none")
    body = " ".join(l["text"] for p in pages[(first_ch or 1) - 1:(rp["n"] - 1 if rp else len(pages))] for l in body_lines(p))
    missing = [name for name, pat in TOPICS if not re.search(pat, body, re.I)]
    if missing:
        say("WARN", f"Content the guide expects (Section 1) that the report never mentions: {', '.join(missing)}")

    # --- appendices -------------------------------------------------------
    apps = [(p["n"], m.group(1), m.group(2)) for p in pages[rp["n"] - 1:] for l in body_lines(p)
            if l["bold"] and (m := re.fullmatch(r"Appendix ([A-Z])\b\s*[:.\-–—]?\s*(.*)", l["text"]))]
    letters = [a for _, a, _ in apps]
    inline = [f"p{n} 'Appendix {a}: {t[:25]}'" for n, a, t in apps if t]
    if inline:
        say("FAIL", f"Put 'Appendix A' alone on its line and the appendix title, also bold and centered, on the next line. Found: {'; '.join(inline[:3])}")
    for p in pages[rp["n"] - 1:]:
        bl = body_lines(p)
        for i, l in enumerate(bl):
            if l["bold"] and re.match(r"Appendix\b", l["text"]):
                if not first_line_of_page(p, l) or not centered(l, W):
                    say("FAIL", f"'{l['text'][:30]}' (p{p['n']}) must be centered at the top of a new page")
                if re.fullmatch(r"Appendix( [A-Z])?", l["text"]) and not (i + 1 < len(bl) and bl[i + 1]["bold"] and centered(bl[i + 1], W)):
                    say("FAIL", f"'{l['text']}' (p{p['n']}) needs its title, bold and centered, on the next line")
    if len(letters) == 1:
        say("WARN", "With only one appendix, label it 'Appendix' with no letter")
    if len(letters) > 1:
        firsts = {a: m.start() for a in letters if (m := re.search(rf"\bAppendix {a}\b", prose))}
        unmentioned = [a for a in letters if a not in firsts]
        if unmentioned:
            say("WARN", f"Mention every appendix in the text (see Appendix {unmentioned[0]}); not mentioned: {', '.join(unmentioned)}")
        mentioned = sorted(firsts, key=firsts.get)
        if mentioned != sorted(mentioned):
            say("WARN", f"Letter appendices in the order they are first mentioned (mentioned: {', '.join(mentioned)})")
    if letters:
        exp = [chr(65 + i) for i in range(len(letters))]
        say("PASS" if letters == exp else "FAIL", f"Appendices {', '.join(letters)}" + ("" if letters == exp else " - letters out of order"))


def title_page_ink(pdf, page, dpi=36):
    """Dark pixels on page 1 outside the text lines: vector logos, shapes and page borders are not images."""
    import os, tempfile
    with tempfile.TemporaryDirectory() as d:
        subprocess.run(["pdftoppm", "-gray", "-r", str(dpi), "-f", "1", "-l", "1", "-singlefile", pdf, os.path.join(d, "p")],
                       check=True, timeout=30, capture_output=True)
        data = open(os.path.join(d, "p.pgm"), "rb").read()
    head = data.split(maxsplit=4)              # P5, width, height, maxval, pixels
    w, h, px = int(head[1]), int(head[2]), head[4]
    k = dpi / 72
    boxes = [(l["left"] * k - 4, l["top"] * k - 4, l["right"] * k + 4, l["bottom"] * k + 4) for l in page["lines"]]
    dark = 0
    for y in range(h):
        row = px[y * w:(y + 1) * w]
        for x in range(w):
            if row[x] < 160 and not any(x0 <= x <= x1 and y0 <= y <= y1 for x0, y0, x1, y1 in boxes):
                dark += 1
    return dark


def ref_title(e):
    """APA entry -> title: the text after '(year). ' up to the next full stop (or ? !)."""
    m = re.search(r"\((?:\d{4}[a-z]?|n\.d\.)(?:, [^)]*)?\)\.\s+(.+?[.?!])(?:\s|$)", e)
    return m.group(1).rstrip(".") if m else ""


def same_title(a, b):
    a, b = (re.sub(r"[^a-z0-9 ]", "", x.lower()).strip() for x in (a, b))
    return bool(a and b) and (a in b or b in a or difflib.SequenceMatcher(None, a, b).ratio() > 0.8)


UA = {"User-Agent": "apa7-checker/1.0 (+https://github.com/GomendraProject/project-guidelines)"}


def fetch(url, method="GET"):
    """-> (status, parsed JSON or None); status 0 means the server could not be reached."""
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers=UA, method=method), timeout=15) as r:
            return r.status, (json.load(r) if "json" in r.headers.get("Content-Type", "") else None)
    except urllib.error.HTTPError as e:
        return e.code, None
    except Exception:
        return 0, None


def verify_ref(e):
    """One reference -> a problem string, '' if it checks out or can't be checked, or 'offline'.
    shortcut: only DOIs and links are checked; a made-up reference with neither passes (Crossref search misses too many real works)."""
    doi = re.search(r"\b(10\.\d{4,9}/[^\s]+?)\.?(?:\s|$)", e)
    if doi:
        d = doi.group(1)
        st, h = fetch("https://doi.org/api/handles/" + urllib.parse.quote(d))   # knows every registrar (Crossref, DataCite ...)
        if st == 0:
            return "offline"
        if st == 404 or (h and h.get("responseCode") == 100):
            return f"DOI {d} does not exist: '{e[:60]}...'"
        st, w = fetch("https://api.crossref.org/works/" + urllib.parse.quote(d))
        title = ref_title(e)
        if st == 200 and w and title:
            found = " ".join((w["message"].get("title") or [""]) + (w["message"].get("subtitle") or []))
            if found and not same_title(title, found):
                return f"DOI {d} belongs to a different work ('{found[:50]}'): '{e[:50]}...'"
        return ""
    url = re.search(r"https?://\S+[^\s.]", e)
    if url:
        st, _ = fetch(url.group(0), "HEAD")
        if st in (404, 405, 410):   # some sites refuse HEAD; ask again with GET
            st, _ = fetch(url.group(0))
        if st in (404, 410):
            return f"link is dead ({st}): {url.group(0)[:70]}"
        if st == 0 and fetch("https://doi.org/", "HEAD")[0] == 0:
            return "offline"
        if st == 0:
            return f"link does not open (site unreachable): {url.group(0)[:70]}"
    return ""


def verify_refs(entries):
    if os.environ.get("APA7_OFFLINE"):
        return None
    with ThreadPoolExecutor(8) as ex:
        res = list(ex.map(verify_ref, entries[:60]))
    return None if res.count("offline") > len(res) / 2 else [r for r in res if r and r != "offline"]


def span(nums):
    return ", ".join(map(str, nums[:15])) + (" ..." if len(nums) > 15 else "")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    check(sys.argv[1])
    for s, m in results:
        print(f"[{s}] {m}")
    fails = sum(s == "FAIL" for s, _ in results)
    warns = sum(s == "WARN" for s, _ in results)
    print(f"\n{fails} fail, {warns} warn. Machine checks only: still read it for writing, case and citation sense.")
    sys.exit(1 if fails else 0)
