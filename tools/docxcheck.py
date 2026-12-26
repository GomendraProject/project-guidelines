#!/usr/bin/env python3
"""Check the Word settings of a project report (.docx) against the APA 7 guide.

Exact where the PDF checker has to infer: page size, margins, font, line spacing,
spacing before/after, alignment, first-line indent, heading styles, page numbers.
It does not check the title page, contents, references or wording: upload the PDF for that.

Usage: python3 docxcheck.py report.docx     (exit code 1 if anything fails)
"""
import re, sys, zipfile
import xml.etree.ElementTree as ET
from collections import Counter

sys.path.insert(0, __import__("os").path.dirname(__file__))
from apa7check import FONTS, MONO, results, say  # noqa: E402  same font list and result list as the PDF checker

W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
P_KEYS = ("spacing", "ind", "jc")
R_KEYS = ("rFonts", "sz", "b", "i", "color")


def attr(el, name):
    return None if el is None else el.get(W + name)


def props(container, keys):
    """pPr/rPr element -> {key: element} for the keys we care about."""
    return {k: container.find(W + k) for k in keys if container is not None and container.find(W + k) is not None}


class Styles:
    """Resolves a style's properties through basedOn down to the document defaults."""

    def __init__(self, xml):
        root = ET.fromstring(xml)
        self.by_id = {s.get(W + "styleId"): s for s in root.iter(W + "style")}
        d = root.find(W + "docDefaults")
        self.p_def = props(d.find(f"{W}pPrDefault/{W}pPr") if d is not None else None, P_KEYS)
        self.r_def = props(d.find(f"{W}rPrDefault/{W}rPr") if d is not None else None, R_KEYS)
        self.default_p = next((i for i, s in self.by_id.items() if s.get(W + "type") == "paragraph" and s.get(W + "default") in ("1", "true")), "Normal")

    def chain(self, sid):
        seen = []
        while sid in self.by_id and sid not in seen:
            seen.append(sid)
            b = self.by_id[sid].find(W + "basedOn")
            sid = attr(b, "val")
        return seen

    def resolved(self, sid, kind, keys):
        out = dict(self.p_def if kind == "pPr" else self.r_def)
        for s in reversed(self.chain(sid or self.default_p)):
            out.update(props(self.by_id[s].find(W + kind), keys))
        return out

    def name(self, sid):
        n = self.by_id.get(sid or self.default_p)
        return (attr(n.find(W + "name"), "val") or "") if n is not None else ""


def merged(a, b, key, name):
    """Value of attribute `name` of element `key`, paragraph-level `b` over style-level `a` (attributes merge separately)."""
    for src in (b, a):
        v = attr(src.get(key), name)
        if v is not None:
            return v
    return None


def family_ok(font):
    return next((size for pat, size, _ in FONTS if re.search(pat, font.replace(" ", ""))), None)


def check(path):
    z = zipfile.ZipFile(path)
    doc = ET.fromstring(z.read("word/document.xml"))
    st = Styles(z.read("word/styles.xml"))
    body = doc.find(W + "body")

    # --- page setup -------------------------------------------------------
    sects = list(body.iter(W + "sectPr"))
    sizes = {(int(attr(s.find(W + "pgSz"), "w") or 0), int(attr(s.find(W + "pgSz"), "h") or 0)) for s in sects if s.find(W + "pgSz") is not None}
    a4 = all(abs(w - 11906) < 60 and abs(h - 16838) < 60 for w, h in sizes)
    say("PASS" if a4 else "FAIL", "Paper size is A4" if a4 else
        f"Paper size is not A4 portrait ({', '.join(f'{w / 567:.1f} x {h / 567:.1f} cm' for w, h in sizes)}); Layout, Size, A4")
    bad_m = set()
    for s in sects:
        m = s.find(W + "pgMar")
        for side in ("top", "bottom", "left", "right"):
            v = int(attr(m, side) or 0)
            if abs(abs(v) - 1440) > 30:
                bad_m.add(f"{side} {abs(v) / 567:.2f} cm")
    say("FAIL" if bad_m else "PASS", f"Page margins must be 2.54 cm (1 inch) on every side; found {', '.join(sorted(bad_m))}"
        if bad_m else "Page margins are 1 inch (2.54 cm)")
    headers = " ".join(z.read(n).decode("utf8", "ignore") for n in z.namelist() if re.match(r"word/header\d*\.xml", n))
    if re.search(r"\bPAGE\b", headers):
        right = re.search(r'<w:jc w:val="(right|end)"', headers) or "PTab" in headers or "w:tab" in headers
        say("PASS" if right else "FAIL", "Page number field in the header" + ("" if right else ", but not at the right; align it right"))
    else:
        say("FAIL", "Page numbers must run 1, 2, 3 ... at the top right: Insert, Page Number, Top of Page, Plain Number 3 (no page field in the header)")

    # --- paragraphs -------------------------------------------------------
    paras = [p for p in body if p.tag == W + "p"]   # top level only: table cells keep their own spacing
    fonts, sizes_pt, coloured = Counter(), Counter(), set()
    spacing_bad, extra, noindent, justified, prose = [], [], 0, 0, 0
    heads = {}
    for i, p in enumerate(paras):
        text = "".join(t.text or "" for t in p.iter(W + "t")).strip()
        if not text:
            continue
        ppr = p.find(W + "pPr")
        sid = attr(ppr.find(W + "pStyle") if ppr is not None else None, "val")
        sname = st.name(sid).lower()
        sp, pp = st.resolved(sid, "pPr", P_KEYS), props(ppr, P_KEYS)
        sr = st.resolved(sid, "rPr", R_KEYS)
        mono = True
        for r in p.iter(W + "r"):
            if not (r.findtext(W + "t") or "").strip():
                continue
            rp = props(r.find(W + "rPr"), R_KEYS)
            font = merged(sr, rp, "rFonts", "ascii") or merged(sr, rp, "rFonts", "hAnsi") or "Times New Roman"
            if not MONO.search(font.replace(" ", "")):
                mono = False
                fonts[font] += len(r.findtext(W + "t") or "")
                sizes_pt[int(merged(sr, rp, "sz", "val") or 22) / 2] += len(r.findtext(W + "t") or "")
            col = merged(sr, rp, "color", "val")
            if col and col.lower() not in ("auto", "000000"):
                coloured.add(text[:30])
        lev = re.match(r"heading (\d)", sname)
        if lev:
            heads.setdefault(int(lev.group(1)), []).append((text, sp, pp, sr, p))
            continue
        if mono or re.match(r"(toc|caption|title|list|table|bibliography|footnote|header|footer|code|source|html)", sname):  # code is single spaced
            continue
        line, rule = merged(sp, pp, "spacing", "line"), merged(sp, pp, "spacing", "lineRule") or "auto"
        if not (rule == "auto" and line and int(line) >= 470):
            spacing_bad.append(text[:40])
        if int(merged(sp, pp, "spacing", "before") or 0) > 0 or int(merged(sp, pp, "spacing", "after") or 0) > 0:
            extra.append(text[:40])
        if len(text.split()) >= 25 and not re.match(r"(Keywords|Table|Figure|Note)\b", text):
            prose += 1
            first = int(merged(sp, pp, "ind", "firstLine") or 0)
            if abs(first - 720) > 40:
                noindent += 1
            if merged(sp, pp, "jc", "val") in ("both", "distribute"):
                justified += 1

    body_font, _ = fonts.most_common(1)[0] if fonts else ("?", 0)
    want = family_ok(body_font)
    say("PASS" if want else "FAIL", f"Body font is {body_font}" + (f" (allowed)" if want else
        "; use Times New Roman 12, Calibri 11, Arial 11, Georgia 11 or Lucida Sans Unicode 10"))
    others = [f for f in fonts if f != body_font and fonts[f] > 200]
    if others:
        say("WARN", f"More than one font: {body_font} plus {', '.join(others)}. Use one font throughout")
    size = sizes_pt.most_common(1)[0][0] if sizes_pt else 0
    if want:
        say("PASS" if size == want else "FAIL", f"Body text size is {size:g} pt" + ("" if size == want else f"; {body_font} needs {want} pt"))
    if coloured:
        say("WARN", f"Coloured text: {'; '.join(sorted(coloured)[:3])}; APA text is black")
    say("FAIL" if spacing_bad else "PASS", f"Line spacing is not double in {len(spacing_bad)} paragraphs (first: '{spacing_bad[0]}'); set Line spacing: Double"
        if spacing_bad else "Line spacing is double")
    say("FAIL" if extra else "PASS", f"Extra space before or after {len(extra)} paragraphs (first: '{extra[0]}'); set Spacing Before and After to 0 pt"
        if extra else "No extra space between paragraphs")
    if prose:
        say("FAIL" if noindent > prose / 2 else "PASS", f"Paragraphs need a 0.5-inch (1.27 cm) first-line indent ({noindent} of {prose} have none)"
            if noindent > prose / 2 else "Paragraphs have a 0.5-inch first-line indent")
        say("FAIL" if justified > prose * 0.05 else "PASS", f"Text is justified in {justified} of {prose} paragraphs; use Align Left"
            if justified > prose * 0.05 else "Text is left-aligned")

    # --- heading styles ---------------------------------------------------
    if not heads:
        say("FAIL", "No Heading 1/2/3 styles used: apply them from Home, Styles so the table of contents and numbering work")
    for lev, items in sorted(heads.items()):
        if lev > 3:
            continue
        bad = set()
        for text, sp, pp, sr, p in items:
            runs = [props(r.find(W + "rPr"), R_KEYS) for r in p.iter(W + "r") if (r.findtext(W + "t") or "").strip()]
            rp = runs[0] if runs else {}
            sz = int(merged(sr, rp, "sz", "val") or 22) / 2
            bold = merged(sr, rp, "b", "val") not in ("0", "false") and ("b" in sr or "b" in rp)
            ital = merged(sr, rp, "i", "val") not in ("0", "false") and ("i" in sr or "i" in rp)
            col = (merged(sr, rp, "color", "val") or "auto").lower()
            jc = merged(sp, pp, "jc", "val") or "left"
            if size and sz != size:
                bad.add(f"{sz:g} pt (use {size:g})")
            if not bold:
                bad.add("not bold")
            if lev == 3 and not ital:
                bad.add("Level 3 must be bold italic")
            if lev < 3 and ital:
                bad.add("not italic")
            if col not in ("auto", "000000"):
                bad.add(f"coloured #{col}")
            if lev == 1 and jc != "center":
                bad.add("Level 1 is centered")
            if lev > 1 and jc not in ("left", "start", "both"):
                bad.add(f"Level {lev} is flush left")
        say("FAIL" if bad else "PASS", f"Heading {lev} style: {', '.join(sorted(bad))} (e.g. '{items[0][0][:40]}')" if bad else
            f"Heading {lev} style is right ({len(items)} headings)")



if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    check(sys.argv[1])
    for s, m in results:
        print(f"[{s}] {m}")
    fails = sum(s == "FAIL" for s, _ in results)
    warns = sum(s == "WARN" for s, _ in results)
    print(f"\n{fails} fail, {warns} warn. Word settings only: upload the PDF for the full check.")
    sys.exit(1 if fails else 0)
