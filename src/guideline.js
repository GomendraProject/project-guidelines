// Supervisor's guideline: writing the project report in APA 7 style. A handout, not itself an APA paper.
const fs = require('fs');
const path = require('path');
const D = require('docx');

const SANS = 'Arial', SERIF = 'Times New Roman';
const A4 = { width: 11906, height: 16838 }, M = 1134; // 2 cm margins
const W = A4.width - 2 * M;
const ASSETS = path.join(__dirname, '..', 'assets');
const SP = { line: 276, lineRule: 'auto', before: 0, after: 120 };

const typo = (t) => t.replace(/'(\d\d)/g, '\u2019$1').replace(/"([^"]*)"/g, '\u201C$1\u201D').replace(/(\w)'/g, '$1\u2019').replace(/'(\w)/g, '\u2018$1');
function runs(text, base = {}) {
  const out = [];
  for (const tok of String(text).split(/(\*\*\*[^*]+\*\*\*|\*\*[^*]+\*\*|\*[^*]+\*|`[^`]+`)/)) {
    if (!tok) continue;
    if (tok.startsWith('***')) out.push(new D.TextRun({ ...base, text: typo(tok.slice(3, -3)), bold: true, italics: true }));
    else if (tok.startsWith('**')) out.push(new D.TextRun({ ...base, text: typo(tok.slice(2, -2)), bold: true }));
    else if (tok.startsWith('*')) out.push(new D.TextRun({ ...base, text: typo(tok.slice(1, -1)), italics: !base.italics }));
    else if (tok.startsWith('`')) out.push(new D.TextRun({ ...base, text: tok.slice(1, -1), font: 'Courier New' }));
    else out.push(new D.TextRun({ ...base, text: typo(tok) }));
  }
  return out;
}
const c = [];
const add = (...xs) => xs.flat().forEach((x) => c.push(x));
const P = (t, o = {}) => new D.Paragraph({ spacing: SP, children: runs(t), ...o });
let n1 = 0, n2 = 0;
const H1 = (t) => { n1++; n2 = 0; return new D.Paragraph({ heading: D.HeadingLevel.HEADING_1, pageBreakBefore: n1 === 1, children: [new D.TextRun(`${n1}. ${t}`)] }); };
const H2 = (t) => { n2++; return new D.Paragraph({ heading: D.HeadingLevel.HEADING_2, children: [new D.TextRun(`${n1}.${n2} ${t}`)] }); };
const H3 = (t) => new D.Paragraph({ heading: D.HeadingLevel.HEADING_3, children: runs(t) });
const B = (items, ref = 'b') => items.map((t) => new D.Paragraph({ spacing: { ...SP, after: 60 }, numbering: { reference: ref, level: 0 }, children: runs(t) }));
let inst = 0;
const N = (items) => { inst++; return items.map((t) => new D.Paragraph({ spacing: { ...SP, after: 60 }, numbering: { reference: 'n', level: 0, instance: inst }, children: runs(t) })); };
const CHECK = (items) => B(items, 'box');

const thin = { style: D.BorderStyle.SINGLE, size: 4, color: '999999' };
const borders = { top: thin, bottom: thin, left: thin, right: thin };
function T(header, rows, widths, o = {}) {
  const tot = widths.reduce((a, b) => a + b, 0), w = widths.map((x) => Math.round(x * W / tot));
  const cell = (t, i, head) => new D.TableCell({ width: { size: w[i], type: D.WidthType.DXA }, borders,
    margins: { top: 60, bottom: 60, left: 100, right: 100 },
    shading: head ? { type: D.ShadingType.CLEAR, fill: 'E7E6E6', color: 'auto' } : undefined,
    children: String(t).split('\n').map((line) => new D.Paragraph({ spacing: { line: 252, lineRule: 'auto', before: 0, after: 0 },
      children: runs(line, { bold: head, size: 19, ...(o.serifCols && o.serifCols.includes(i) && !head ? { font: SERIF, size: 21 } : {}) }) })) });
  return [new D.Table({ width: { size: W, type: D.WidthType.DXA }, columnWidths: w,
    rows: [new D.TableRow({ tableHeader: true, children: header.map((t, i) => cell(t, i, true)) }),
      ...rows.map((r) => new D.TableRow({ cantSplit: true, children: r.map((t, i) => cell(t, i, false)) }))] }),
  new D.Paragraph({ spacing: { before: 0, after: 120 }, children: [] })];
}
// Shaded box showing text exactly as it should look in the report (Times New Roman, hanging indent for references).
function EX(lines, { hanging = false, label } = {}) {
  const paras = [];
  if (label) paras.push(new D.Paragraph({ spacing: { after: 60 }, children: [new D.TextRun({ text: label, bold: true, size: 18, font: SANS, color: '555555' })] }));
  for (const l of lines) paras.push(new D.Paragraph({ spacing: { line: 276, lineRule: 'auto', after: 80 }, indent: hanging ? { left: 567, hanging: 567 } : undefined,
    children: runs(l, { font: SERIF, size: 23 }) }));
  return [new D.Table({ width: { size: W, type: D.WidthType.DXA }, columnWidths: [W], rows: [new D.TableRow({ cantSplit: true, children: [new D.TableCell({
    width: { size: W, type: D.WidthType.DXA }, borders: { top: thin, bottom: thin, left: { style: D.BorderStyle.SINGLE, size: 24, color: '7F7F7F' }, right: thin },
    shading: { type: D.ShadingType.CLEAR, fill: 'F5F5F5', color: 'auto' }, margins: { top: 100, bottom: 60, left: 160, right: 160 }, children: paras })] })] }),
  new D.Paragraph({ spacing: { before: 0, after: 120 }, children: [] })];
}
function img(file, widthIn) {
  const buf = fs.readFileSync(path.join(ASSETS, file));
  const w = buf.readUInt32BE(16), h = buf.readUInt32BE(20);
  return new D.ImageRun({ type: 'png', data: buf, transformation: { width: Math.round(widthIn * 96), height: Math.round(widthIn * 96 * h / w) } });
}
// Row of sample-page thumbnails with captions.
function pages(items) {
  const w = Math.floor(W / items.length);
  const none = { style: D.BorderStyle.NONE, size: 0, color: 'FFFFFF' };
  return [new D.Table({ width: { size: W, type: D.WidthType.DXA }, columnWidths: items.map(() => w), rows: [new D.TableRow({ children: items.map(([f, cap]) =>
    new D.TableCell({ width: { size: w, type: D.WidthType.DXA }, borders: { top: none, bottom: none, left: none, right: none },
      children: [new D.Paragraph({ alignment: D.AlignmentType.CENTER, spacing: { after: 60 }, children: [img(f, 6.3 / items.length - 0.25)] }),
        new D.Paragraph({ alignment: D.AlignmentType.CENTER, spacing: { after: 120 }, children: runs(cap, { size: 18 }) })] })) })] }),
  new D.Paragraph({ children: [] })];
}

// ================= Content =================
add(new D.Paragraph({ spacing: { before: 1800, after: 200 }, alignment: D.AlignmentType.CENTER, children: [new D.TextRun({ text: 'Project Report Guidelines', bold: true, size: 48, font: SANS })] }));
add(new D.Paragraph({ spacing: { after: 600 }, alignment: D.AlignmentType.CENTER, children: [new D.TextRun({ text: 'Writing and formatting the final project report in APA Style, 7th edition', size: 28, font: SANS })] }));
add(new D.Paragraph({ alignment: D.AlignmentType.CENTER, spacing: { after: 120 }, children: [new D.TextRun({ text: 'For students doing their major project under supervision', size: 22 })] }));
add(new D.Paragraph({ alignment: D.AlignmentType.CENTER, spacing: { after: 1200 }, children: [new D.TextRun({ text: 'Read with the companion file: APA7-Sample-Project-Report (.docx and .pdf)', size: 22, italics: true })] }));
add(EX([
  '**How to use this guide.** Section 1 tells you which sections your report must have and in what order. Sections 2 to 10 give the APA 7 rules for each part, with examples. Section 11 explains how to set up Microsoft Word so the formatting happens automatically. Section 12 lists the mistakes we see most often, and Section 13 is a checklist to complete before you submit.',
  '**The sample report** applies every rule in this guide. When in doubt, open the sample and copy what it does. The fastest way to start is to save a copy of the sample .docx, delete its text, and write your own report into it: the styles, headings, page numbers, and table of contents are already set up.',
  '**One rule above all:** every source you use must be cited in the text and listed in the references, and every reference listed must be cited. Copying text, code, figures, or ideas without citation is plagiarism, whatever the source.',
]));
add(new D.Paragraph({ pageBreakBefore: true, spacing: { after: 200 }, children: [new D.TextRun({ text: 'Contents', bold: true, size: 32, font: SANS })] }));
add(new D.TableOfContents('Contents', { hyperlink: true, headingStyleRange: '1-2' }));

// ---- 1 Structure
add(H1('Report Structure'));
add(P('APA Style tells you how a paper must *look*: the page layout, headings, citations, references, tables, and figures. It does not prescribe chapters for a software project report. The structure below is the standard one for this department. Use these sections, in this order, with these exact Level 1 headings. Sub-sections (Level 2 and below) are suggestions; adapt them to your project.'));
add(P('The body of the report is divided into **numbered chapters**. Each chapter starts on a new page with a heading such as **Chapter 3: Methodology**, and its Level 2 and Level 3 headings carry decimal numbers (3.1, 3.1.1). This is a department rule: standard APA 7 does not number headings, but it allows institutions to set their own requirements for long reports. Everything else in the report follows APA 7 exactly. Heading formats are in Section 5.1.'));
add(T(['#', 'Part (heading as written)', 'What it must contain', 'New page?'], [
  ['1', 'Title page (no heading)', 'Title, your name, department and university, course code and name, supervisor\'s name, submission date (Section 3)', 'Yes'],
  ['2', '**Abstract**', '150–250 words in one paragraph: problem, what you built, how, key results, conclusion; then 3–5 keywords', 'Yes'],
  ['3', '**Table of Contents**', 'Level 1 and Level 2 headings with page numbers, generated automatically', 'Yes'],
  ['4', '**Chapter 1: Introduction**', 'Background and context; Problem Statement; Objectives (main and specific); Scope and Limitations; optionally a short overview of the rest of the report', 'Yes'],
  ['5', '**Chapter 2: Literature Review**', 'Existing research, systems, technologies, and theories relevant to your problem, compared and critically discussed; ends with the gap your project fills', 'Yes'],
  ['6', '**Chapter 3: Methodology**', 'Development model and why; how requirements were gathered (survey, interviews, documents); tools and technologies with reasons; how the system was tested and evaluated; ethics (consent, data); use of AI tools', 'Yes'],
  ['7', '**Chapter 4: System Analysis**', 'Findings from requirements gathering; functional and non-functional requirements (with IDs); feasibility (technical, economic, operational, schedule); use case, DFD, or activity models', 'Yes'],
  ['8', '**Chapter 5: System Design**', 'Architecture; database design (ER diagram, schema); key algorithms or flowcharts; interface design; security design', 'Yes'],
  ['9', '**Chapter 6: Implementation**', 'Development environment; how each major module was built; key code ideas explained (long code goes in an appendix); problems met and solved', 'Yes'],
  ['10', '**Chapter 7: Testing and Evaluation**', 'Test strategy; unit, integration, and system test results; performance; usability or accuracy results (for ML: dataset, metrics, comparison); evaluation against objectives', 'Yes'],
  ['11', '**Chapter 8: Discussion**', 'What the results mean; comparison with the literature; limitations of the work and of the evaluation', 'Yes'],
  ['12', '**Chapter 9: Conclusion and Future Work**', 'What was achieved against each objective; concrete recommendations for future work', 'Yes'],
  ['13', '**References**', 'Every work cited in the text, in APA format, alphabetical (Section 8)', 'Yes'],
  ['14', '**Appendix A**, **Appendix B**, ...', 'Questionnaires, full test cases, code excerpts, user manual, schedule (Gantt chart), extra screenshots (Section 9)', 'Yes, each'],
], [0.4, 2.1, 4.6, 0.9]));
add(H2('Notes on the Structure'));
add(B([
  '**New pages.** The title page, abstract, table of contents, each chapter, the references, and each appendix begin on a new page. Within a chapter, sections follow one another without page breaks.',
  '**Recommended chapter titles.** The nine chapters above are the recommended structure, and the sample report follows them. You may rename, merge, or add chapters to suit your project (for example the machine-learning variant below), as long as the report still covers the same ground and the chapters are numbered in order. Agree large changes with your supervisor. Write Abstract, Table of Contents, References, and the appendices without chapter numbers.',
  '**Table of Contents.** APA does not require one for a student paper, but this department requires it because project reports are long. Together with chapter numbering, it is one of the two additions to standard APA 7 student-paper format. It holds Level 1 and Level 2 headings only.',
  '**Optional front matter.** You may add an acknowledgements page after the title page, and lists of figures, tables, and abbreviations after the table of contents. Each starts on a new page with a bold, centered heading. A list of abbreviations does not replace defining each abbreviation in the text at first use (Section 5.4).',
  '**Machine learning and research-type projects** may replace System Analysis and System Design with **Data and Preprocessing** and **Model Design**, keeping all other sections. Agree this with your supervisor first.',
  '**Length.** Your supervisor sets the length. Spend the words where your own work is: analysis, design, implementation, and evaluation, not generic textbook explanations of what a database or a web browser is.',
]));

// ---- 2 Page setup
add(H1('Page Setup and Typography'));
add(P('These settings apply to the whole report, from the title page to the last appendix. Set them once in Word\'s styles (Section 11) and do not change them locally.'));
add(T(['Element', 'APA 7 rule', 'Common mistake'], [
  ['Paper', 'A4, portrait', 'Mixing page sizes; landscape pages for large tables (allowed only when unavoidable)'],
  ['Margins', '1 inch (2.54 cm) on all four sides', 'Leaving Word\'s default 1-inch top but wider left "binding" margin'],
  ['Font', 'One font throughout. Recommended: **Times New Roman 12 pt**. Also allowed: Calibri 11, Arial 11, Georgia 11, Lucida Sans Unicode 10', 'Larger or different fonts for headings; different fonts per section'],
  ['Line spacing', '**Double** everywhere: title page, abstract, text, headings, block quotes, references, table and figure numbers, titles, and notes', 'Using 1.5 lines; single-spacing the references'],
  ['Spacing before/after paragraphs', '0 pt. No extra blank lines between paragraphs or before headings', 'Word\'s default 8 pt after; pressing Enter twice'],
  ['Exceptions to double spacing', 'Table body (single, 1.5, or double); text inside figure images; footnotes at the page foot (single); code listings (single)', '—'],
  ['Alignment', 'Left aligned, ragged right edge. **Never justify**', 'Justified text with stretched spacing'],
  ['Paragraph indent', 'First line indented 0.5 inch (1.27 cm), set with the ruler or style, not the Tab key or spaces', 'Indenting with spaces; block paragraphs with no indent'],
  ['Page numbers', 'Top right corner of **every** page, starting at 1 on the title page, Arabic numerals', 'Roman numerals for front matter; numbers at the bottom center'],
  ['Running head', 'None (student papers do not use a running head)', 'Copying the professional-paper running head'],
  ['Spaces', 'One space after a full stop at the end of a sentence', 'Two spaces'],
  ['Spelling', 'American English, consistently (as in APA\'s own manual and the sample)', 'Mixing "color" and "colour"'],
], [1.4, 3.4, 2.6]));

// ---- 3 Title page
add(H1('Title Page'));
add(P('Use the APA 7 **student** title page. Everything is centered and double spaced. Start the title three or four double-spaced lines from the top of the page.'));
add(T(['Line', 'Content', 'Format'], [
  ['Title', 'Full title of the project. It should state the topic and what you did, for example "LabSlot: A Web-Based Booking System for Shared Computer Laboratories in an Undergraduate College". Avoid "Project Report on", abbreviations, and filler words', 'Bold, title case, centered; may run to two lines'],
  ['(blank)', 'One blank double-spaced line', '—'],
  ['Author', 'Your full name. Group projects: all members on one line, separated by commas, with "and" before the last name. No titles, roll numbers, or degrees', 'Plain, centered'],
  ['Affiliation', 'Department, University (for example "Department of Computer Applications, Example University")', 'Plain, centered'],
  ['Course', 'Course code and name as in the syllabus (for example "CAP 499: Project Work")', 'Plain, centered'],
  ['Supervisor', 'Supervisor\'s name as they prefer it (for example "Sarita Gurung" or "Dr. Sarita Gurung")', 'Plain, centered'],
  ['Date', 'Submission date written in full (for example "July 10, 2026")', 'Plain, centered'],
], [1.2, 4.2, 2.0]));
add(P('Do not add logos, borders, colored text, or a "Submitted by / Submitted to" block. The page number 1 appears at the top right as on every other page.'));
add(pages([['sample-p1.png', 'Sample: title page'], ['sample-p2.png', 'Sample: abstract']]));

// ---- 4 Abstract
add(H1('Abstract and Keywords'));
add(B([
  'Start on a new page. Write the label **Abstract** in bold, centered, at the top.',
  'One paragraph, **not indented**, double spaced, 150 to 250 words.',
  'Cover, in this order: the problem; what you built; how (method, technologies, evaluation); the main results with numbers; the conclusion. Do not cite references or use undefined abbreviations.',
  'Write it last, in the past tense for what you did and the present tense for conclusions.',
  'On the line below, indented 0.5 inch: the label *Keywords:* in italics, followed by three to five keywords in lowercase (except proper nouns), separated by commas, with no full stop at the end.',
]));
add(EX(['     *Keywords:* resource booking, web application, Django, concurrency control, usability evaluation'], { label: 'EXAMPLE' }));

// ---- 5 Text
add(H1('Headings and Text'));
add(H2('Heading Levels'));
add(P('APA Style has five heading levels. Level 1 is used for chapter headings and for Abstract, References, and the appendix labels; most chapters need Levels 2 and 3; Levels 4 and 5 are for fine detail. Headings use title case (capitalize major words). As a department rule, chapters and Levels 2 and 3 are numbered; Levels 4 and 5 are not.'));
add(T(['Level', 'Format', 'Example as it appears'], [
  ['1', 'Centered, Bold, Title Case, at the top of a new page: "Chapter N: Title"\nText starts as a new indented paragraph', '**Chapter 2: Literature Review** (centered)'],
  ['2', 'Flush Left, Bold, Title Case, numbered N.N\nText starts as a new indented paragraph', '**2.2 Web Application Architecture**'],
  ['3', 'Flush Left, Bold Italic, Title Case, numbered N.N.N\nText starts as a new indented paragraph', '***4.2.1 Functional Requirements***'],
  ['4', 'Indented 0.5", Bold, Title Case, Ending With a Full Stop. Text continues on the same line', '      **Concurrency Control.** The booking service wraps each booking...'],
  ['5', 'Indented 0.5", Bold Italic, Title Case, Ending With a Full Stop. Text continues on the same line', '      ***Handling Clock Differences.*** Early tests showed that...'],
], [0.6, 3.6, 3.2], { serifCols: [2] }));
add(B([
  'Use levels in order: a Level 3 heading must sit under a Level 2 heading, never directly under Level 1.',
  'If a section has sub-sections, give it **at least two**. A single sub-heading under a section is wrong; remove it or add a second.',
  'Number with a space after the number and no full stop: "3.2 Requirements Gathering", not "3.2. Requirements Gathering" or "3.2) Requirements Gathering". Do not number Levels 4 and 5, and do not go deeper than three numbered levels.',
  'Do not underline headings, put them in capitals, or add a full stop to Levels 1 to 3.',
  'Do not end a page with a heading: Word\'s "Keep with next" (set in the heading styles) prevents this.',
]));
add(H2('Paragraphs, Tense, and Voice'));
add(B([
  'Each paragraph develops one idea, usually in three to eight sentences. One-sentence paragraphs and page-long paragraphs both signal a problem.',
  'Use the **past tense** for what you did and found ("The questionnaire received 64 responses"), the **present tense** for what remains true and for discussing results ("These results suggest..."), and the present perfect for prior work continuing into the present ("Several studies have shown...").',
  'The first person is acceptable and often clearer: "I tested..." or, for a group, "We tested...". Do not refer to yourself as "the author" or "the researcher".',
  'Write formally: no contractions (don\'t, can\'t), slang, emojis, rhetorical questions, or exclamation marks.',
  'Avoid anthropomorphism: "The system stores...", not "The system wants to...".',
]));
add(H2('Lists (Seriation)'));
add(B([
  'Use a **numbered list** when order or sequence matters (steps, ranked objectives); use a **bulleted list** otherwise.',
  'For a short list inside a sentence, use lowercase letters in parentheses: "The system supports (a) booking, (b) cancellation, and (c) check-in."',
  'Items that complete the introductory sentence start with a lowercase letter and end with a semicolon or comma, with "and" before the last item and a full stop after it; items that are full sentences start with a capital and end with a full stop.',
  'Lists are double spaced and indented like the rest of the text.',
]));
add(H2('Abbreviations'));
add(B([
  'Define an abbreviation the first time you use it in the text: write the full term followed by the abbreviation in parentheses, then use only the abbreviation: "the System Usability Scale (SUS)". Define it again in each table or figure note where it appears.',
  'Use an abbreviation only if the term appears at least three times. Do not define abbreviations in headings; define them in the text below.',
  'Abbreviations that appear as words in the dictionary need no definition (for example HTML, URL, IQ). Common Latin abbreviations (e.g., i.e., etc.) are used only inside parentheses; in running text write "for example", "that is", "and so on".',
  'A list of abbreviations at the front of the report is optional, but it does not replace defining each abbreviation in the text.',
]));
add(H2('Numbers and Statistics'));
add(T(['Use numerals for', 'Use words for'], [
  ['10 and above (12 participants, 64 responses)', 'zero to nine (three iterations, five tasks)'],
  ['any number with a unit of measurement or time (5 minutes, 2 weeks, 4 GB, 180 ms)', 'any number that begins a sentence ("Twelve participants...")'],
  ['percentages, ratios, statistics, scores (64%, SUS = 78.5)', 'common fractions (one third of the students)'],
  ['numbers grouped for comparison with a number ≥ 10 ("2 of the 30 cases")', 'approximations of days, months, years ("about three months ago")'],
  ['numbered items, tables, figures, pages (Table 2, Figure 4, Item 3)', '—'],
], [3.7, 3.7]));
add(B([
  'Statistical symbols are italic: *M* (mean), *SD* (standard deviation), *n* (subsample size), *N* (total sample), *p*, *r*, *t*. Example: "the mean SUS score was 78.5 (*SD* = 8.2)". Put spaces around =, <, and >.',
  'Use a zero before the decimal point when the value can exceed 1 (0.75 seconds) but not when it cannot (*p* = .03, *r* = .45, accuracy can be written as 92.4%).',
  'Report percentages to whole numbers or one decimal place, consistently. Use commas in numbers of 1,000 or more.',
]));
add(H2('Quotations'));
add(B([
  'Paraphrase in your own words wherever possible; quote only when the exact wording matters. A report built from quotations shows little understanding.',
  'Short quotations (under 40 words): in the text, in double quotation marks, with the page or paragraph number: (Author, 2020, p. 47) or (Author, 2020, para. 3).',
  'Block quotations (40 words or more): start on a new line, indent the whole block 0.5 inch, no quotation marks, double spaced; the citation goes after the final full stop.',
]));
add(H2('Bias-Free Language'));
add(P('Describe people with respect and precision: "participants" rather than "subjects"; "students with visual impairments" rather than "the blind"; the singular "they" for a person whose gender is unknown or irrelevant. Mention gender, age, disability, caste, or ethnicity only when relevant to your work.'));

// ---- 6 Tables and figures
add(H1('Tables, Figures, and Code'));
add(P('Anything that is not plain text is either a **table** (data in rows and columns) or a **figure** (everything else: diagrams, charts, screenshots, photographs, flowcharts, UML, ER diagrams, wireframes). Both follow the same pattern.'));
add(T(['Part', 'Rule'], [
  ['Number', 'Bold, flush left, above the table or figure: **Table 1**, **Figure 1**. Number tables and figures separately, in the order they are first mentioned, straight through the report (Table 1, 2, 3 ...), not by chapter (not Table 3.1). In appendices use the appendix letter: **Table B1**, **Figure D1**'],
  ['Title', 'One double-spaced line below the number, *italic, title case*, brief but descriptive: *Results of System Testing by Test Level*'],
  ['Body', 'The table or image, sized to fit within the margins. Tables: no vertical lines, horizontal lines only above and below the column headings and at the bottom; column headings centered. Figures: clear, readable text in the image (minimum about 8 pt when printed), consistent styles, a legend inside the image if needed'],
  ['Note', 'Optional, below the table or figure, double spaced, starting with the word *Note.* in italics: explains abbreviations, gives units, or states the source'],
  ['Mention in text', 'Every table and figure must be referred to by number in the text **before** it appears: "Table 3 lists the functional requirements" or "(see Figure 2)". Never write "the table below" or "the following figure"'],
  ['Placement', 'Embed each one in the text shortly after its first mention (as in the sample). Do not split a short table or a figure across pages'],
  ['Others\' work', 'A table or figure copied or adapted from a source needs a copyright note, for example: *Note.* Adapted from "Title of Article," by A. A. Author, 2020, *Journal Name, 12*(3), p. 45. And the source goes in the references'],
], [1.4, 6.0]));
add(pages([['sample-table.png', 'Sample: a table and its note'], ['sample-figure.png', 'Sample: a figure with its note']]));
add(H2('Screenshots'));
add(P('Screenshots of your own system are figures. Crop them to the relevant part of the screen, make sure text in them is readable when printed, and remove personal data. Give each a number and a title like any other figure ("Figure 6: *Booking Grid on a Mobile Phone*"). Put the full set of screens in a user-manual appendix and only the important ones in the text.'));
add(H2('Code'));
add(P('APA Style has no rule for source code. In this department: do not paste long code in the body. Explain the idea in the text, show at most a few lines inline in a monospaced font (`select_for_update()`), and place longer excerpts (no more than a page or two, the interesting parts only) in an appendix in Courier New 9.5–10 pt, single spaced. Never paste screenshots of code. Your full code belongs in your GitHub repository, whose URL you give in the Methodology or Implementation section.'));
add(H2('Equations'));
add(P('Write equations with Word\'s equation editor. Short equations can sit in the sentence; display important equations centered on their own line and number them at the right margin in parentheses, (1), so you can refer to "Equation 1". Define every symbol in the text.'));

// ---- 7 Citations
add(H1('Citing Sources in the Text'));
add(P('APA uses the author–date system. Every citation in the text points to one entry in the reference list, and every entry in the list is cited at least once. A citation has two forms:'));
add(B([
  '**Parenthetical:** the author and date in parentheses, usually at the end of the clause: "Usability strongly affects adoption (Davis, 1989)."',
  '**Narrative:** the author in the sentence and the year in parentheses right after: "Davis (1989) showed that usability strongly affects adoption."',
]));
add(T(['Situation', 'Parenthetical', 'Narrative'], [
  ['One author', '(Codd, 1970)', 'Codd (1970)'],
  ['Two authors (cite both every time; "&" in parentheses, "and" in text)', '(Pressman & Maxim, 2020)', 'Pressman and Maxim (2020)'],
  ['Three or more authors ("et al." from the first citation)', '(Bangor et al., 2008)', 'Bangor et al. (2008)'],
  ['Group author with abbreviation (define in first citation, then use the abbreviation)', 'First: (International Organization for Standardization [ISO], 2011)\nLater: (ISO, 2011)', 'First: International Organization for Standardization (ISO, 2011)\nLater: ISO (2011)'],
  ['Group author without abbreviation', '(OWASP Foundation, 2021)', 'OWASP Foundation (2021)'],
  ['No date', '(Author, n.d.)', 'Author (n.d.)'],
  ['Several works, same parentheses (alphabetical, semicolons)', '(Brooke, 1996; Lewis, 2018)', '—'],
  ['Same author, same year (add a, b in the references too)', '(Author, 2020a, 2020b)', 'Author (2020a)'],
  ['Direct quotation (add page or paragraph)', '(Author, 2020, p. 76)', 'Author (2020) wrote that "..." (p. 76).'],
  ['Software or AI tool', '(Django Software Foundation, 2025)\n(OpenAI, 2026)', 'ChatGPT (OpenAI, 2026)'],
  ['Personal communication: interview, email, lecture notes (not in reference list)', '(B. Thapa, personal communication, March 4, 2026)', 'B. Thapa (personal communication, March 4, 2026)'],
  ['Secondary source (you read B, which cites A; avoid when possible)', '(Royce, 1970, as cited in Sommerville, 2016)\nOnly Sommerville goes in the references', '—'],
], [2.8, 2.4, 2.2], { serifCols: [1, 2] }));
add(H2('Citation Rules That Students Often Miss'));
add(B([
  'Use only the surname in citations, never initials or first names (except for personal communications).',
  'Cite the source each time you use its ideas in a new paragraph. Within one paragraph, after a narrative citation, you can leave out the year in later narrative citations of the same work.',
  'Cite what you actually read. If you read only a blog\'s summary of a research paper, cite the blog, or better, find and read the paper.',
  'Do not cite common knowledge or the general software you used without it shaping the work (Microsoft Word, a browser, Python itself). Do cite frameworks, libraries, datasets, APIs, and models that are central to your work, and any code you reused.',
  'Code copied or adapted from Stack Overflow, GitHub, tutorials, or an AI tool must be acknowledged with a comment in the source code and, if it is substantial, cited in the report.',
  'Do not add sources to the reference list that you did not cite, to make the list look longer.',
]));

// ---- 8 References
add(H1('The Reference List'));
add(H2('Format of the List'));
add(B([
  'Start on a new page with the label **References** in bold, centered (not "Bibliography" or "Works Cited").',
  'Double spaced, with a **hanging indent** of 0.5 inch: first line flush left, the rest indented. Set it in the paragraph style; never use Tab or spaces.',
  'Order entries alphabetically by the first author\'s surname, letter by letter; group authors by the first significant word of the name. Works by the same author: oldest first. Do not number the entries or use bullets.',
  'Each entry has four parts: **Author. (Date). Title. Source.**',
  'List up to 20 authors; for 21 or more, list the first 19, an ellipsis (...), and the last author.',
  'Use **sentence case** for titles of articles, books, webpages, and reports (only the first word, the first word after a colon, and proper nouns capitalized), and **title case** for journal names.',
  'Italicize the titles of stand-alone works (books, reports, webpages, software, datasets) and, for articles, the journal name and volume number, not the article title or issue number.',
  'Write DOIs as links: https://doi.org/10.xxxx. Include a DOI whenever the work has one (look it up on https://search.crossref.org). Without a DOI, include a URL for online works, but not for print books or articles from academic databases. Do not write "Retrieved from" before a URL, and do not end the entry with a full stop after a DOI or URL.',
  'Add a retrieval date ("Retrieved March 3, 2026, from https://...") only for pages that are designed to change and are not archived, such as a live dashboard.',
]));
add(H2('Examples by Type of Source'));
add(P('The examples below are real works (most are cited in the sample report) except those marked †, which are invented to show the pattern. Each example appears exactly as it should in your list, with the hanging indent.'));
const refs = [
  ['Journal article with DOI', ['Davis, F. D. (1989). Perceived usefulness, perceived ease of use, and user acceptance of information technology. *MIS Quarterly, 13*(3), 319–340. https://doi.org/10.2307/249008',
    'Bangor, A., Kortum, P. T., & Miller, J. T. (2008). An empirical evaluation of the System Usability Scale. *International Journal of Human-Computer Interaction, 24*(6), 574–594. https://doi.org/10.1080/10447310802205776']],
  ['Journal article without DOI', ['Krasner, G. E., & Pope, S. T. (1988). A cookbook for using the model-view controller user interface paradigm in Smalltalk-80. *Journal of Object-Oriented Programming, 1*(3), 26–49.']],
  ['Book (and edition)', ['Sommerville, I. (2016). *Software engineering* (10th ed.). Pearson.',
    'Fowler, M. (2002). *Patterns of enterprise application architecture*. Addison-Wesley.']],
  ['Chapter in an edited book', ['Brooke, J. (1996). SUS: A "quick and dirty" usability scale. In P. W. Jordan, B. Thomas, B. A. Weerdmeester, & I. L. McClelland (Eds.), *Usability evaluation in industry* (pp. 189–194). Taylor & Francis.']],
  ['Conference paper in published proceedings', ['Nielsen, J., & Landauer, T. K. (1993). A mathematical model of the finding of usability problems. In *Proceedings of the INTERACT \'93 and CHI \'93 Conference on Human Factors in Computing Systems* (pp. 206–213). Association for Computing Machinery. https://doi.org/10.1145/169059.169166']],
  ['Thesis or dissertation', ['Fielding, R. T. (2000). *Architectural styles and the design of network-based software architectures* [Doctoral dissertation, University of California, Irvine]. https://ics.uci.edu/~fielding/pubs/dissertation/top.htm',
    '† Karki, R. (2024). *Crop disease detection using convolutional neural networks* [Master\'s thesis, Example University]. Example University Repository. https://repository.example.edu/123']],
  ['Standard', ['International Organization for Standardization. (2011). *Systems and software engineering—Systems and software Quality Requirements and Evaluation (SQuaRE)—System and software quality models* (ISO/IEC Standard No. 25010:2011). https://www.iso.org/standard/35733.html']],
  ['Webpage or online guideline (group author)', ['OWASP Foundation. (2021). *OWASP Top 10:2021*. https://owasp.org/Top10/',
    'World Wide Web Consortium. (2023). *Web content accessibility guidelines (WCAG) 2.2*. https://www.w3.org/TR/WCAG22/']],
  ['Online documentation with no date', ['† Example Framework Project. (n.d.). *Database transactions*. Example Framework Documentation. Retrieved May 2, 2026, from https://docs.example.org/transactions']],
  ['Report from an organization', ['† Ministry of Education. (2025). *Annual report on information technology in higher education* (Report No. 12). https://www.example.gov.np/report-12.pdf']],
  ['Software, framework, or library', ['Django Software Foundation. (2025). *Django* (Version 5.2) [Computer software]. https://www.djangoproject.com/',
    'PostgreSQL Global Development Group. (2024). *PostgreSQL* (Version 17) [Computer software]. https://www.postgresql.org/']],
  ['GitHub repository', ['† Sharma, P. (2025). *nepali-date-converter* (Version 2.1) [Computer software]. GitHub. https://github.com/example/nepali-date-converter']],
  ['Dataset', ['Janosi, A., Steinbrunn, W., Pfisterer, M., & Detrano, R. (1988). *Heart disease* [Data set]. UCI Machine Learning Repository. https://doi.org/10.24432/C52P4X']],
  ['Online video', ['† Example Coding Channel. (2025, January 14). *Deploying a Django app to a Linux server* [Video]. YouTube. https://www.youtube.com/watch?v=example']],
  ['Generative AI tool', ['OpenAI. (2026). *ChatGPT* (GPT-5 version) [Large language model]. https://chatgpt.com/']],
  ['The APA manual itself', ['American Psychological Association. (2020). *Publication manual of the American Psychological Association* (7th ed.). https://doi.org/10.1037/0000165-000']],
];
for (const [label, entries] of refs) add(EX(entries, { hanging: true, label: label.toUpperCase() }));
add(H2('Sources to Avoid'));
add(P('A project report should rest mainly on books, journal articles, conference papers, standards, and official documentation. Use blogs, tutorials, and videos sparingly and only for practical details. Do not cite Wikipedia, lecture slides found online, or AI chatbots as a source of facts: follow them to the original source and cite that. Never cite a reference you have not seen. AI tools often invent plausible-looking references; any fabricated reference in your report will be treated as academic misconduct.'));

// ---- 9 Appendices
add(H1('Appendices'));
add(B([
  'Use appendices for material that supports the report but would interrupt the reader: questionnaires, full test case tables, code excerpts, a user manual, the project schedule, consent forms, extra screenshots.',
  'Each appendix starts on a new page after the references. The label (**Appendix A**, **Appendix B**, ...) is bold and centered; the appendix title is bold and centered on the next line. With only one appendix, label it **Appendix** with no letter.',
  'Order appendices by the order in which they are first mentioned in the text, and mention each one ("see Appendix C").',
  'Text in appendices follows the same rules as the body, including headings (Level 2 and below), double spacing, and table and figure numbering with the appendix letter (Table B1).',
]));

// ---- 10 AI tools
add(H1('Use of Generative AI Tools'));
add(P('You may use AI tools only in ways your supervisor permits. Whatever you use them for, the rules are:'));
add(N([
  '**Disclose.** Describe in the Methodology section which tool you used, for what, and how you checked its output (see "Use of Generative AI Tools" in the sample).',
  '**Cite.** Cite the tool in the text and list it in the references (Section 8.2). If you quote its output, give the prompt in the text and put the full exchange in an appendix.',
  '**Take responsibility.** You are the author of everything you submit. Check every fact, number, and reference an AI tool gives you against the original source.',
  '**Do not let it write the report.** Text produced by an AI tool and presented as your own writing is plagiarism, whether or not it is detected.',
]));

// ---- 11 Word setup
add(H1('Setting Up Microsoft Word'));
add(P('Formatting by hand leads to inconsistent pages and lost hours. Set up styles once and apply them; the sample report already contains these styles, so starting from a copy of it is the easiest route.'));
add(T(['Task', 'How to do it in Word'], [
  ['Margins and paper', 'Layout > Margins > Custom Margins: 2.54 cm on all sides; Layout > Size > A4'],
  ['Body text', 'Home > Styles > right-click Normal > Modify: Times New Roman 12; Format > Paragraph: Line spacing Double, Before 0, After 0, Special First line 1.27 cm, Alignment Left'],
  ['Headings', 'Modify Heading 1 to 5 to match Section 5.1 (font 12 pt, black, double spaced, 0 pt before and after); tick "Keep with next". Heading 4 and 5 have a first-line indent; type the run-in text after the heading in the same paragraph'],
  ['Page numbers', 'Insert > Page Number > Top of Page > Plain Number 3 (right). Make sure "Different First Page" is unticked so the title page shows 1'],
  ['Table of contents', 'References > Table of Contents > Custom: Show levels 2. Update it (right-click > Update Field > Entire table) before submitting'],
  ['Hanging indent', 'Select the reference list > Format > Paragraph > Special: Hanging, 1.27 cm'],
  ['New page', 'Tick "Page break before" in the Heading 1 style (Format > Paragraph > Line and Page Breaks), so every chapter, the references, and each appendix start on a new page automatically. Never press Enter repeatedly'],
  ['Heading numbers', 'Type the numbers as part of the heading text ("Chapter 4: System Analysis", "4.2 Requirements Analysis"), and check them after moving sections. Word\'s multilevel list numbering also works but is easily broken'],
  ['Tables', 'Insert > Table, then Table Design > Borders: remove all, add a top border, a bottom border, and a border under the header row'],
  ['Reference manager', 'Zotero (free) or Mendeley with the "American Psychological Association 7th edition" style inserts citations and builds the list automatically. Always check the output against Section 8: these tools often get capitalization and software entries wrong'],
], [1.6, 5.8]));

// ---- 12 Mistakes
add(H1('Common Mistakes'));
add(N([
  'Headings in capitals or larger font, or numbering that skips or repeats (3.1, 3.3; two sections 4.2) after sections are moved.',
  'Numbering Level 4 and 5 headings, or numbering beyond three levels (4.2.1.3).',
  'Chapters that do not start on a new page, or chapter numbers that skip or repeat.',
  'Numbering tables and figures by chapter (Table 3.1) instead of straight through the report (Table 1, 2, 3).',
  '1.5 line spacing, justified text, or extra space between paragraphs.',
  'Citations missing for figures, definitions, and statistics taken from sources.',
  'References in the list that are never cited, or citations with no reference entry.',
  'Numbered or bulleted reference lists, or lists sorted by order of citation (IEEE style).',
  'Title case for article and book titles in the reference list ("Software Engineering: A Practitioner\'s Approach" instead of "Software engineering: A practitioner\'s approach").',
  '"et al." used in the reference list, or not used in the text for three or more authors.',
  'Tables and figures without numbers or titles, titled below instead of above, or never mentioned in the text.',
  'Screenshots of code, or pages of code in the body of the report.',
  'Long theory about general technologies (what HTML is, history of databases) instead of your own analysis and results.',
  'Literature review that summarizes sources one by one without comparing them or showing the gap.',
  'Results without numbers ("the system works well") or test tables with no evidence.',
  'Abbreviations used without definition in the text (a list of abbreviations at the front does not count as defining them).',
  'Inconsistent tense, spelling, or terminology (calling the same thing "user", "customer", and "client").',
]));

// ---- 13 Checklist
add(H1('Submission Checklist'));
add(P('Tick every item before you submit. Your supervisor will use the same list when reviewing the final documentation.'));
add(H3('Structure'));
add(CHECK([
  'Title page, (acknowledgements), abstract, table of contents, (lists of figures, tables, abbreviations), text, references, and appendices, in that order',
  'Chapters numbered in order (Chapter 1: Introduction …), following Section 1 or a structure agreed with your supervisor',
  'Every section with sub-sections has at least two',
  'Title page, abstract, contents, each chapter, references, and each appendix start on a new page; nothing else does'
]));
add(H3('Format'));
add(CHECK([
  'A4, 1-inch margins, one font (Times New Roman 12), double spacing everywhere, 0 pt before and after',
  'Left aligned, not justified; first lines indented 0.5 inch (not in the abstract or reference list)',
  'Page numbers at the top right of every page, starting at 1 on the title page',
  'Headings formatted and numbered as in Section 5.1; tables and figures numbered straight through',
  'Table of contents updated and correct',
]));
add(H3('Content'));
add(CHECK([
  'Abstract is 150–250 words, one paragraph, with keywords',
  'Objectives stated in Chapter 1 are evaluated one by one in Chapter 7 or Chapter 9',
  'Every table and figure has a bold number, an italic title, and is mentioned in the text before it appears',
  'Abbreviations defined at first use; numbers and statistics follow Section 5.5',
  'GitHub repository URL and deployment URL (if any) given in the report',
  'AI tool use disclosed in the Methodology section and cited',
]));
add(H3('Sources'));
add(CHECK([
  'Every citation has a reference entry and every reference entry is cited',
  'References alphabetical, double spaced, hanging indent, sentence-case titles, correct italics',
  'DOIs given as https://doi.org/ links wherever they exist; every reference checked to be real',
  'No copied text, code, or figures without citation; the report passes the plagiarism check',
]));

// ---- references for the guide itself
add(new D.Paragraph({ heading: D.HeadingLevel.HEADING_1, pageBreakBefore: true, children: [new D.TextRun('Sources for This Guide')] }));
add(EX([
  'American Psychological Association. (2020). *Publication manual of the American Psychological Association* (7th ed.). https://doi.org/10.1037/0000165-000',
  'American Psychological Association. (n.d.). *APA Style*. Retrieved December 23, 2026, from https://apastyle.apa.org/',
], { hanging: true }));
add(P('Where this guide and the APA manual disagree, follow the manual, except for the department\'s additions stated in Section 1 (the report structure, numbered chapters and headings, and the table of contents) and Section 6.3 (code).'));

// ================= Document =================
const head = (lvl, size) => ({ id: `Heading${lvl}`, name: `Heading ${lvl}`, basedOn: 'Normal', next: 'Normal', quickFormat: true,
  run: { font: SANS, size, bold: true, color: lvl === 1 ? '1F3864' : '262626', italics: lvl === 3 },
  paragraph: { spacing: { before: lvl === 1 ? 0 : 240, after: 120, line: 276, lineRule: 'auto' }, keepNext: true, outlineLevel: lvl - 1 } });
const doc = new D.Document({
  creator: 'Project supervision', title: 'Project Report Guidelines (APA 7)', features: { updateFields: true },
  styles: { default: { document: { run: { font: SANS, size: 21 }, paragraph: { spacing: SP } } },
    paragraphStyles: [head(1, 32), head(2, 25), head(3, 22)] },
  numbering: { config: [
    { reference: 'b', levels: [{ level: 0, format: D.LevelFormat.BULLET, text: '\u2022', alignment: D.AlignmentType.LEFT, style: { paragraph: { indent: { left: 400, hanging: 280 } } } }] },
    { reference: 'box', levels: [{ level: 0, format: D.LevelFormat.BULLET, text: '\u2610', alignment: D.AlignmentType.LEFT, style: { paragraph: { indent: { left: 400, hanging: 320 } }, run: { font: 'DejaVu Sans' } } }] },
    { reference: 'n', levels: [{ level: 0, format: D.LevelFormat.DECIMAL, text: '%1.', alignment: D.AlignmentType.LEFT, style: { paragraph: { indent: { left: 400, hanging: 320 } } } }] },
  ] },
  sections: [{ properties: { page: { size: A4, margin: { top: M, bottom: M, left: M, right: M, footer: 500 } } },
    footers: { default: new D.Footer({ children: [new D.Paragraph({ alignment: D.AlignmentType.CENTER, children: [
      new D.TextRun({ text: 'Project Report Guidelines (APA 7)   |   Page ', size: 16, color: '777777' }), new D.TextRun({ children: [D.PageNumber.CURRENT], size: 16, color: '777777' })] })] }) },
    children: c }],
});
D.Packer.toBuffer(doc).then((b) => { fs.writeFileSync(process.argv[2] || '../out/APA7-Project-Report-Guidelines.docx', b); console.log('ok'); });
