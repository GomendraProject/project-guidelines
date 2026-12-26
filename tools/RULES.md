# What the checker covers

Every rule in the guide (`out/APA7-Project-Report-Guidelines.pdf`), and how `apa7check.py` handles it.

- **FAIL**: a reliable check. The report must be fixed.
- **WARN**: a heuristic. It is usually right, but read the flagged text before acting.
- **Manual**: a machine can't judge this from a PDF. The supervisor checks it by reading.

Section numbers refer to the guide.

## 1. Report structure

| Rule | Check |
|---|---|
| Parts in order: title page, abstract, contents, chapters, references, appendices | FAIL (each part found and placed) |
| The nine chapter titles, in order (ML variant for Chapters 4–5 allowed) | Manual (not checked, by decision) |
| Title page, abstract, contents, each chapter, references and each appendix start a new page | FAIL |
| Nothing else starts a new page | Manual |
| No acknowledgements, lists of figures/tables/abbreviations, preface, dedication or declaration | Manual (not checked, by decision) |
| Contents holds Level 1 and 2 headings only | FAIL |
| Contents is up to date (every entry matches a heading and its page number) | FAIL (wrong page) / WARN (entry with no heading) |
| Contents generated automatically | Manual |
| Content of each chapter (background, objectives, etc.), length, depth | Manual |

## 2. Page setup and typography

| Rule | Check |
|---|---|
| A4 paper | FAIL |
| Portrait; same size on every page | WARN |
| 1-inch margins: no text outside them | FAIL |
| 1-inch margins: not wider (binding margin) | FAIL |
| One allowed font at its size (Times New Roman 12, Calibri 11, Arial 11, Georgia 11, Lucida Sans Unicode 10) | FAIL |
| One font throughout | WARN (text inside figure images may differ) / FAIL for headings |
| Black text (headings) | FAIL |
| Black text (body) | WARN (links are exempt) |
| Double spacing: body text | FAIL |
| Double spacing: title page, abstract, references | FAIL |
| Double spacing: contents | WARN |
| 0 pt before and after paragraphs | FAIL |
| 0 pt before and after headings | FAIL |
| Left aligned, not justified | FAIL / WARN when only some paragraphs are justified |
| 0.5-inch first-line indent | FAIL |
| Page numbers top right, Arabic, from 1 on the title page | FAIL |
| No running head | FAIL |
| One space after a full stop | WARN |
| American spelling | WARN |

## 3. Title page

| Rule | Check |
|---|---|
| Bold, centered title in the upper half | FAIL |
| All text at body size | FAIL |
| Title not in capitals | FAIL |
| Title in title case | WARN |
| Title starts three or four lines down | WARN |
| Avoid "Report on" / "Project report" | WARN |
| Double spaced | FAIL |
| Layout matches the sample: bold title (one or two lines), one blank line, then exactly five plain centered lines in order: author(s); Department, University; course code: name; supervisor's name (no label); date in full | FAIL |
| No roll, registration or symbol numbers | FAIL |
| No "Submitted by / Submitted to" | FAIL |
| No logo, picture, drawing, shape or page border (pictures found directly; drawings and borders by looking for ink outside the text) | FAIL |
| Group members on one line, with "and" before the last name | FAIL (part of the layout check) |
| Names spelled correctly; correct course and supervisor | Manual |

## 4. Abstract and keywords

| Rule | Check |
|---|---|
| "Abstract" bold, centered, top of a new page | FAIL |
| 150–250 words | FAIL |
| One paragraph | FAIL |
| Not indented | FAIL |
| Double spaced | FAIL |
| No citations | FAIL |
| *Keywords:* line present, label in italics | FAIL / WARN (italics) |
| Three to five keywords, no full stop at the end | FAIL |
| Keywords line indented 0.5 inch | WARN |
| Content order (problem, what, how, results, conclusion); tense | Manual |

## 5. Headings and text

| Rule | Check |
|---|---|
| "Chapter N: Title", centered, bold, top of a new page, numbered in order | FAIL |
| Level 2/3 numbered N.N / N.N.N, in order, under the right chapter | FAIL |
| No full stop or bracket after the number | FAIL |
| Levels 4–5 not numbered; nothing deeper than three levels | FAIL |
| Headings at body size, in the body font | FAIL |
| Level 2 bold, flush left; Level 3 bold italic, flush left | FAIL |
| No capitals, no full stop at the end of Levels 1–3 | FAIL |
| Title case | WARN |
| At least two sub-sections, or none | FAIL |
| No heading or table/figure label alone at the bottom of a page | FAIL |
| Level 4–5 run-in headings (bold lines on their own look like misused headings) | WARN |
| Underlined headings | Manual (not visible in the PDF text) |
| Contractions, exclamation marks, "the author", emojis | WARN |
| Paragraph length, tense, anthropomorphism | Manual |
| Content each report should cover (Section 1): problem statement, objectives, scope, limitations, gap, development model, requirements gathering, functional and non-functional requirements, feasibility, data design, testing, ethics, future work | WARN (only checks the topic is mentioned anywhere) |
| Images at least 150 ppi (not blurry when printed) | WARN |
| Writing quality (beyond the guide): sentences over 40 words, passive voice in more than 40% of sentences, wordy phrases (*in order to*), filler words (*very*, *basically*), informal words and clichés (*nowadays*, *plays a vital role*), repeated words (*the the*), three sentences in a row with the same opening | WARN (surface patterns only; whether the argument holds is Manual) |
| Lists: numbered vs bulleted, punctuation | Manual |
| Abbreviations: defined at first use, not used before definition | WARN |
| Abbreviations: used three or more times | WARN |
| e.g., i.e., etc. only inside parentheses | WARN |
| Numbers: words below 10, numerals from 10; no numeral starting a sentence | WARN |
| Statistics: italic symbols, spaces around =, no leading zero for p and r | WARN |
| Commas in numbers of 1,000 or more; consistent decimals | Manual (can't tell quantities from IDs or ports) |
| Quotations: page or paragraph number; block quote from 40 words | WARN |
| Bias-free language | Manual |

## 6. Tables, figures, code, equations

| Rule | Check |
|---|---|
| Bold label "Table N" / "Figure N", alone on its line, flush left, no colon | FAIL |
| Italic title on the next line | FAIL |
| Numbered straight through (not 3.1), in order | FAIL |
| Appendix tables and figures lettered (Table B1) | FAIL |
| Mentioned in the text | WARN |
| Mentioned before it appears | WARN |
| "Note." in italics, with a full stop | FAIL |
| No "the table below / the following figure" | WARN |
| Title case of table/figure titles; no vertical lines; readable image text; copyright notes | Manual |
| No long code in the body | WARN (more than 25 lines of monospaced text) |
| No screenshots of code | Manual |
| Displayed equations numbered (1) | WARN |

## 7. Citations

| Rule | Check |
|---|---|
| Every citation has a reference | FAIL |
| Every reference is cited | WARN per entry / FAIL when nothing is cited |
| "&" inside parentheses, "and" in narrative citations | FAIL |
| "et al." for three or more authors | WARN |
| Surnames only, no initials | WARN |
| Several works in one parenthesis listed alphabetically | WARN |
| Group-author abbreviations; personal communications not in references; "as cited in" | Handled (not reported as errors) |
| Citing what was read; citing reused code; no padding | Manual |

## 8. Reference list

| Rule | Check |
|---|---|
| Labelled "References" (not Bibliography), centered, new page | FAIL |
| Double spaced, 0.5-inch hanging indent | FAIL |
| Alphabetical; same author oldest first | FAIL |
| Not numbered or bulleted | FAIL |
| No "et al." in entries | FAIL |
| DOI as https://doi.org/; no "Retrieved from" | FAIL / WARN |
| No full stop after a final DOI or URL | FAIL |
| (Year) in every entry | WARN |
| Sentence-case titles | WARN |
| Italics present (titles, journal + volume) | WARN |
| Wikipedia not cited | WARN |
| Every DOI exists (doi.org) and, where Crossref has it, matches the title (catches made-up references) | FAIL (needs internet; skipped offline) |
| Reference links open (no 404 or unreachable site) | WARN |
| A made-up reference with no DOI or link | Manual (searching for real works without a DOI gave too many false alarms) |
| Every reference real; DOI included when one exists | Manual |

## 9. Appendices

| Rule | Check |
|---|---|
| Label "Appendix A" centered at the top of a new page; title bold and centered on the next line | FAIL |
| Letters in sequence | FAIL |
| Each appendix mentioned in the text | WARN |
| Lettered in the order of first mention | WARN |
| One appendix only: "Appendix" with no letter | WARN |

## 10–13. AI use, Word setup, checklist

| Rule | Check |
|---|---|
| GitHub repository URL given | FAIL |
| AI use disclosed in Chapter 3 | WARN (looks for any mention of AI tools) |
| AI tool cited and listed in references | Covered by the citation checks |
| Objectives evaluated one by one in Chapter 7 or 9 | Manual |
| No plagiarism; the text is the student's own | Manual |
