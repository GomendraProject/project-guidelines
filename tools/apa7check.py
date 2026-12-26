#!/usr/bin/env python3
"""Check a student project report PDF against the department's APA 7 rules.

Usage: python3 apa7check.py report.pdf
Needs only poppler (pdftohtml). Exit code 1 if any check FAILs.

Checks layout and structure a machine can see. It cannot judge writing,
sentence-case titles, bias-free language, or whether a citation is apt.
"""
import html, re, statistics, subprocess, sys
from collections import Counter

MARGIN, TOL = 72.0, 6.0          # 1 inch in points, tolerance
LEADER = re.compile(r"\.{4,}|…{2,}|(\. ){3,}")  # dot leaders in contents / list-of-figures pages
PAGE_NO = re.compile(r"\d+|[ivxlcdm]+", re.I)
results = []                     # (status, message)


def say(status, msg):
    results.append((status, msg))


def pages_of(pdf):
    xml = subprocess.run(["pdftohtml", "-xml", "-i", "-stdout", "-zoom", "1", pdf],
                         capture_output=True, text=True, check=True).stdout
    fonts, pages = {}, []
    for pm in re.finditer(r'<page number="(\d+)"[^>]*height="([\d.]+)" width="([\d.]+)">(.*?)</page>', xml, re.S):
        body = pm.group(4)
        for f in re.finditer(r'<fontspec id="(\d+)" size="([\d.]+)" family="([^"]+)"', body):
            fonts[f.group(1)] = (float(f.group(2)), f.group(3).split("+")[-1])
        runs = []
        for t in re.finditer(r'<text top="([\d.-]+)" left="([\d.-]+)" width="([\d.]+)" height="([\d.]+)" font="(\d+)">(.*?)</text>', body, re.S):
            raw = t.group(6)
            text = html.unescape(re.sub(r"<[^>]+>", "", raw))
            if not text.strip():
                continue
            size, fam = fonts[t.group(5)]
            runs.append(dict(top=float(t.group(1)), left=float(t.group(2)), w=float(t.group(3)),
                             h=float(t.group(4)), size=size, fam=fam, text=text,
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

    body = [l for p in pages for l in body_lines(p) if l["size"] >= 10]
    chars = Counter()
    for l in body:
        for r in l["runs"]:
            chars[(r["fam"], r["size"])] += len(r["text"])
    (fam, size), _ = chars.most_common(1)[0]
    if re.search(r"Times|LiberationSerif|TeXGyreTermes", fam.replace(" ", ""), re.I):
        say("PASS", f"Body font is {fam} (Times New Roman or a metric twin)")
    else:
        say("FAIL", f"Body font is {fam}; the guide requires Times New Roman")
    say("PASS" if abs(size - 12) <= 0.6 else "FAIL", f"Body text size is {size:g} pt (needs 12)")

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

    ap, al = find_heading(pages, r"Abstract")
    if not ap:
        say("FAIL", "No bold 'Abstract' heading")
    else:
        ok = centered(al, W) and first_line_of_page(ap, al)
        say("PASS" if ok else "FAIL", f"'Abstract' heading on page {ap['n']}" + ("" if ok else " is not centered at the top of a new page"))
        words, kw = [], None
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
            if kw or len(words) > 400:
                break
        n = len(words)
        say("PASS" if 150 <= n <= 250 else "FAIL", f"Abstract is {n} words (needs 150-250)")
        if not kw:
            say("FAIL", "No 'Keywords:' line after the abstract")
        else:
            say("PASS" if kw["runs"][0]["i"] else "WARN", "Keywords line present" + ("" if kw["runs"][0]["i"] else ", but 'Keywords:' is not italic"))

    tp, _ = find_heading(pages, r"(Table of )?Contents")
    say("PASS" if tp else "FAIL", f"Table of contents on page {tp['n']}" if tp else "No 'Table of Contents' heading")

    # --- chapters and numbered sections ----------------------------------
    rp, rl = find_heading(pages, r"References")
    end = rp["n"] - 1 if rp else len(pages)
    main = pages[:end]
    chapters, problems, ch, s2, s3 = [], [], 0, 0, 0
    for p in main:
        for l in body_lines(p):
            if not l["bold"] or LEADER.search(l["text"]):
                continue
            t = l["text"]
            m = re.match(r"Chapter (\d+)\s*:?\s*(.*)", t)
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
            else:
                if b != s2 or int(c) != s3 + 1:
                    problems.append(f"p{p['n']}: '{t[:40]}' follows {ch}.{s2}" + (f".{s3}" if s3 else ""))
                s3 = int(c)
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

    # --- heading style ----------------------------------------------------
    sized, l3, l2 = [], [], []
    for p in pages:
        for l in body_lines(p):
            t = l["text"]
            if not l["bold"] or LEADER.search(t) or not re.match(
                    r"(Chapter \d+|Abstract$|References$|(Table of )?Contents|List of (Tables|Figures)|Appendix [A-Z]|\d+\.\d+(\.\d+)?\.?\s*[A-Za-z])", t):
                continue
            if abs(l["size"] - size) > 0.6:
                sized.append(f"p{p['n']} '{t[:30]}' {l['size']:g} pt")
            if re.match(r"\d+\.\d+\.\d+\.?\s*[A-Za-z]", t):
                if not l["italic"]:
                    l3.append(f"p{p['n']} '{t[:30]}'")
            elif re.match(r"\d+\.\d+\.?\s*[A-Za-z]", t) and l["italic"]:
                l2.append(f"p{p['n']} '{t[:30]}'")
    for bad, rule in ((sized, f"must be {size:g} pt like the text"), (l3, "are Level 3 and must be bold italic"),
                      (l2, "are Level 2 and must be bold, not italic")):
        if bad:
            say("FAIL", f"{len(bad)} headings {rule}: {'; '.join(bad[:3])}" + (" ..." if len(bad) > 3 else ""))
    if not (sized or l3 or l2):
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

    # --- tables and figures ----------------------------------------------
    text_main = " ".join(l["text"] for p in main for l in body_lines(p) if not LEADER.search(l["text"]))
    all_lines = [(p, l) for p in pages for l in body_lines(p) if not LEADER.search(l["text"])]
    for kind in ("Table", "Figure"):
        nums, issues, style = [], [], []
        for idx, (p, l) in enumerate(all_lines):
            m = re.fullmatch(kind + r"\s*([A-Z]?)(\d+(?:\.\d+)?)\s*([:.\-–—].*|.*)", l["text"])
            rest = m.group(3).strip() if m else ""
            # a label line is bold, or has a colon/full stop or nothing after the number; else it's prose
            if not m or not (l["bold"] or rest == "" or rest[0] in ":.-–—"):
                continue
            label = m.group(1) + m.group(2)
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
        if not nums and re.search(rf"\b{kind} \d", text_main):
            say("WARN", f"The text mentions {kind.lower()}s, but no '{kind} N' label lines were found")
        say("INFO" if issues or not nums else "PASS", f"{len(nums)} numbered {kind.lower()}s" + ("" if issues or not nums else ", numbered, titled and cited correctly"))

    # --- references -------------------------------------------------------
    if not rp:
        say("FAIL", "No bold 'References' heading")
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
    entries = []
    lefts = Counter(round(l["left"]) for l in ref_lines)
    for l in ref_lines:
        if abs(l["left"] - MARGIN) <= 3:
            entries.append(l["text"])
        elif entries:
            entries[-1] += " " + l["text"]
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
    for o in sorted(orphans):
        say("FAIL", f"Citation with no matching reference: ({o})")
    if entries and not uncited and not orphans and len(authors) and any(s.startswith("No in-text") for _, s in results) is False:
        say("PASS", "Every citation has a reference and every reference is cited")

    # --- appendices -------------------------------------------------------
    apps = [(p["n"], m.group(1), m.group(2)) for p in pages[rp["n"] - 1:] for l in body_lines(p)
            if l["bold"] and (m := re.fullmatch(r"Appendix ([A-Z])\b\s*[:.\-–—]?\s*(.*)", l["text"]))]
    letters = [a for _, a, _ in apps]
    inline = [f"p{n} 'Appendix {a}: {t[:25]}'" for n, a, t in apps if t]
    if inline:
        say("FAIL", f"Put 'Appendix A' alone on its line and the appendix title, also bold and centered, on the next line. Found: {'; '.join(inline[:3])}")
    if letters:
        exp = [chr(65 + i) for i in range(len(letters))]
        say("PASS" if letters == exp else "FAIL", f"Appendices {', '.join(letters)}" + ("" if letters == exp else " - letters out of order"))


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
