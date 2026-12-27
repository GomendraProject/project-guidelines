# Project Report Guidelines (APA 7)

Formatting rules, a complete sample report and a format checker for undergraduate project reports. Reports follow **APA Style, 7th edition (student paper)**, plus a few department additions such as numbered chapters and a table of contents.

---

## For students

> **Check your report online:** https://apa7-checker.onrender.com
> Upload your PDF and get a format report card: a score out of 100, a grade for each area (title page, page setup, citations and so on) and a list of exactly what to fix. Each item says how to fix it in Word, links to the right section of the guidelines, and can show you the page with the problem outlined. If others are checking at the same time, you see your place in line and the card appears when it's ready. Your file is deleted right after the check, and the card is discarded after 10 minutes.
>
> You can also upload the .docx: that checks your Word settings (page, font, spacing, headings) exactly, but only the PDF gets the full check.
>
> **Print report card** (at the top of the card) prints it or, with "Save as PDF" as the printer, keeps a copy with a verification code. If your supervisor asks for the card, hand in that PDF with the same report file you checked: the code matches only that exact file and score.
>
> The score counts each passed check as 1, each *Check* (warning) as ½ and each *Fail* as 0. It measures format only, not your project mark.

### 1. Get these three files

| File | What it is | Use it to |
|---|---|---|
| [**Guidelines (PDF)**](out/APA7-Project-Report-Guidelines.pdf) | The rules: report structure, page setup, headings, tables and figures, citations, references, appendices, AI-tool use, Word setup, common mistakes, and a final checklist | Read it before you start writing |
| [**Sample report (PDF)**](out/APA7-Sample-Project-Report.pdf) | A full 37-page report for a fictional project ("LabSlot"), formatted exactly as required | See what a finished report looks like |
| [**Sample report (Word)**](out/APA7-Sample-Project-Report.docx) | The same report as an editable .docx | Use it as your template: keep the styles and replace the content |

> The sample's project, university and people are fictional. Every work in its reference list is real, so you can use the entries as examples.

### 2. Structure

Each item starts on a new page. The chapter titles below are the recommended structure; you may adapt them to your project (agree large changes with your supervisor). An acknowledgements page (after the title page) and lists of figures, tables and abbreviations (after the contents) are optional.

1. Title page
2. Abstract (150–250 words, then a *Keywords:* line)
3. Table of Contents
4. **Chapter 1: Introduction**
5. **Chapter 2: Literature Review**
6. **Chapter 3: Methodology**
7. **Chapter 4: System Analysis**
8. **Chapter 5: System Design**
9. **Chapter 6: Implementation**
10. **Chapter 7: Testing and Evaluation**
11. **Chapter 8: Discussion**
12. **Chapter 9: Conclusion and Future Work**
13. References
14. Appendices (A, B, C …)

Machine-learning projects may replace Chapters 4 and 5 with *Data and Preprocessing* and *Model Design*. Section 1 of the guidelines lists what goes in each chapter.

### 3. The rules people most often get wrong

| Rule | Required |
|---|---|
| Paper and margins | A4, 1 inch (2.54 cm) on every side |
| Font | Times New Roman, 12 pt, for all text |
| Spacing | Double spacing everywhere, including the references. No extra space before or after paragraphs. |
| Paragraphs | 0.5-inch first-line indent, left aligned (not justified) |
| Page numbers | Top right on every page, starting at 1 on the title page. No running head. |
| Chapter headings | `Chapter 3: Methodology`: bold, centered, at the top of a new page |
| Section headings | `3.1 Title` and `3.1.1 Title`. Nothing deeper is numbered, and there is no full stop after the number. |
| Tables and figures | Numbered straight through the report (Table 1, 2, 3, not Table 3.1). Bold number, italic title above, *Note.* below. Every one must be mentioned in the text. |
| Citations | (Author, 2020) or Author (2020). Use *et al.* for three or more authors. |
| References | Own page, alphabetical, 0.5-inch hanging indent. Give DOIs as `https://doi.org/...`. |
| Code | Short snippets only in chapters. Long code goes in an appendix. |

### 4. Check your PDF before you submit

The easiest way is the website above. To run it on your own computer instead: the checker reads your exported PDF and reports what breaks the rules above.

```bash
python3 tools/apa7check.py my-report.pdf
```

It prints one line per rule: **PASS**, **WARN** (worth a look) or **FAIL** (must fix), with page numbers. For example:

```
[PASS] Paper size is A4
[FAIL] Line spacing looks less than double (median 16.0 pt between lines)
[FAIL] Heading: p17: 'Chapter 5: System Design' follows Chapter 3
[FAIL] p14: 'Table 3.1' - number tables and figures straight through (Table 1, 2, 3)
[WARN] Reference not cited in the text: Krasner (1988)
[FAIL] Citation with no matching reference: (Krasner, 1989)

11 fail, 2 warn. Machine checks only: still read it for writing, case and citation sense.
```

**What you need:** Python 3 and Poppler. No other packages.
- Linux: `sudo apt install poppler-utils`
- macOS: `brew install poppler`
- Windows: download Poppler for Windows, then add its `bin` folder to your PATH so that `pdftohtml` runs from a terminal. (The checker has not been tested on Windows yet.)

**Tips**
- Export the PDF from Word with *File → Save As → PDF*. Don't print to PDF and don't scan.
- One mistake can produce several lines. For example, a missing "Chapter 4:" label also flags every 4.x heading under it. Fix the first FAIL in each group and run it again.
- **FAIL** lines are reliable: fix them. **WARN** lines are educated guesses (abbreviations, spelling, number style, sentence case): read the flagged text and decide.
- A clean result doesn't guarantee a good mark. The checker can't judge your writing, your content, or whether a source supports your claim.

### 5. Before you submit

Go through the checklist in Section 13 of the guidelines. Then make sure the checker reports **0 fail**.

---

## For supervisors

- The checker returns exit code 1 when anything fails, so you can check a folder of submissions in one go:
  ```bash
  for f in submissions/*.pdf; do echo "== $f"; python3 tools/apa7check.py "$f" | grep -E "FAIL|WARN|fail,"; done
  ```
- **Verify a student's report card** at https://apa7-checker.onrender.com/verify: upload the submitted PDF and type the score and code from the card. It confirms the card was issued for exactly that file, so a student can't edit the score or check one file and submit another.
- **False alarms** students report with the "Wrong? Tell us" link arrive as GitHub issues labelled `false-alarm` (the message only, never the file).
- What it checks: every rule in the guide is listed in [tools/RULES.md](tools/RULES.md), each marked as checked (FAIL), estimated (WARN) or left to you (manual). In short:
  - **Page setup:** paper, margins (not narrower and not wider), the allowed fonts and sizes, one font, black text, double spacing everywhere, no extra space around paragraphs and headings, left alignment, first-line indent, page numbers, no running head.
  - **Front matter:** title page content (date written in full, course code, no roll numbers, no logo, no "Submitted by"), abstract (length, one paragraph, no indent, no citations), keywords (three to five), a table of contents whose page numbers match.
  - **Headings:** chapter and section numbering, level formats (size, bold/italic, flush left, title case), at least two sub-sections, no heading stranded at a page bottom.
  - **Tables, figures, equations, code:** label form, titles, numbering (with appendix letters), mentions, notes, long code in the body.
  - **Citations and references:** each citation matched to a reference and back, "&" and "and", et al., references in order, format, italics and sentence case. Every DOI is looked up online (a made-up DOI fails) and reference links are tested (dead links warn). References without a DOI or link can't be verified this way.
  - **Wording (warnings):** abbreviations, contractions, Latin abbreviations, British spelling, number style, statistics, quotations without page numbers.
  - **Writing quality (warnings):** sentences over 40 words, heavy passive voice, wordy phrases ("in order to"), filler words, informal words and clichés ("nowadays", "plays a vital role"), repeated words, three sentences in a row that start the same way. These are surface patterns: they cannot tell whether the argument makes sense.
  - **Appendices and checklist:** appendix labels, order of mention, GitHub URL, AI-use disclosure, and whether the report mentions each topic Section 1 asks for (problem statement, feasibility, testing and so on).
  - **Images:** pictures under 150 ppi (blurry when printed).
- It reads layout from the PDF, so unusual exports can confuse it. It has been tested on the sample, a planted-mistake copy, and three real student reports. Check the first few real submissions by hand against what it reports.
- Scanned or image-only PDFs can't be checked. The checker says so when it gets one.

---

## For maintainers

```
out/      Finished documents (docx + pdf). This is what students use.
src/      Document sources (docx-js): apa.js (APA helpers), sample.js, guideline.js, build.sh
assets/   Diagrams (Mermaid .mmd sources and rendered .png) and sample-page images used in the guide
tools/    apa7check.py (PDF checker), docxcheck.py (Word-settings checker), test.sh (self-test),
          regress.sh (compare with a private collection of real reports), docx_to_pdf.py (LibreOffice converter)
web/      app.py (upload page for the checker), smoke.sh (Docker smoke test)
Dockerfile, render.yaml   Hosting the web checker on Render
```

**Rebuild both documents** (needs Node.js, LibreOffice with its Python `uno` module, and Poppler):

```bash
cd src && npm install && ./build.sh
```

`build.sh` builds the sample, renders its pages into images for the guide, then builds the guide, and converts both to PDF. The converter updates the table of contents before exporting.

**Test the checker:** `tools/test.sh`. The sample must pass. A copy with planted mistakes must fail on each of them: 1.15 spacing, no first-line indent, justified text, a missing chapter label, a wrong chapter title, "Table 3.1", a "Figure 1:" label with a colon, a date without its day, a title-case reference title, "et al." inside a reference, and a citation whose year doesn't match its reference.

**Real reports:** `tools/regress.sh` runs the checker on every report in a private collection (default `../apa7-corpus`, never in this public repo) and shows any line that changed since the saved output. Run it after every checker change; `--update` saves the new output once you've reviewed the diff.

**Web checker:** `web/app.py` is a small Flask page that runs `tools/apa7check.py` (or `docxcheck.py` for a .docx) on an upload and shows the report card. Uploads go into an in-memory queue and one background thread checks them in order, one at a time (the free plan has a tenth of a CPU, so parallel checks only slow each other down). The upload redirects to `/job/<random id>`, which shows the place in line and an estimate, refreshes every 2 seconds, and turns into the card when done. The file is deleted as soon as its check ends; results are kept in memory for 10 minutes. At most 30 reports can wait; more get a "full, try again" message. A restart or deploy empties the queue, so avoid deploying near deadlines. Verification codes are an HMAC of the file's SHA-256 and the score, keyed by the `CARD_SECRET` environment variable (generated by `render.yaml`; if it is missing, codes stop matching after a restart). `web/smoke.sh` builds the Docker image and tests it: health, sample passes, guide fails, fixes, previews, .docx upload, verification, queue position, a non-PDF, a damaged PDF and an expired result. Uploads over 20 MB are refused, and a check times out after 120 seconds.

It is hosted on Render's free plan from `render.yaml` (Docker, Singapore region). Free services sleep after 15 idle minutes, so the app pings its own `/health` page every 10 minutes (using `RENDER_EXTERNAL_URL`, which Render sets). That keeps it awake, using about 744 of the free 750 hours a month. Don't put other free services in the same Render workspace. The app must run as one gunicorn worker so that the ping runs only once.

**Notes**
- **Diagrams:** rendered with `mmdc -c cfg.json -s 3 -b white`. The Gantt chart uses `-c gantt.json -s 2 -w 1300`, and its duplicated bottom axis was then painted out by hand.
- **Fonts:** the PDFs are built with LibreOffice, so they use Liberation Serif, which has the same letter widths as Times New Roman. The .docx opens in Word in Times New Roman, and Word offers to update the table of contents on first open.
- **Not yet done:** the documents have not been checked in Microsoft Word itself.

## Sources

American Psychological Association. (2020). *Publication manual of the American Psychological Association* (7th ed.). https://doi.org/10.1037/0000165-000

APA Style website: https://apastyle.apa.org
