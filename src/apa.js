// Helpers that turn simple content calls into APA 7 student-paper formatted docx-js elements.
// Inline markup in any text: *italic*, **bold**, `code`.
const fs = require('fs');
const path = require('path');
const D = require('docx');

const FONT = 'Times New Roman';
const SIZE = 24;            // 12 pt
const DOUBLE = 480;         // double line spacing
const IND = 720;            // 0.5 in
const A4 = { width: 11906, height: 16838 };
const MARGIN = 1440;        // 1 in
const TEXT_W = A4.width - 2 * MARGIN;
const ASSETS = path.join(__dirname, '..', 'assets');

// Typographic quotes and apostrophes, as Word's AutoFormat would produce.
const typo = (t) => t.replace(/'(\d\d)/g, '\u2019$1').replace(/"([^"]*)"/g, '\u201C$1\u201D').replace(/(\w)'/g, '$1\u2019').replace(/'(\w)/g, '\u2018$1');

function runs(text, base = {}) {
  const out = [];
  for (const tok of String(text).split(/(\*\*[^*]+\*\*|\*[^*]+\*|`[^`]+`)/)) {
    if (!tok) continue;
    if (tok.startsWith('**')) out.push(new D.TextRun({ ...base, text: tok.slice(2, -2), bold: true }));
    else if (tok.startsWith('*')) out.push(new D.TextRun({ ...base, text: tok.slice(1, -1), italics: !base.italics }));
    else if (tok.startsWith('`')) out.push(new D.TextRun({ ...base, text: tok.slice(1, -1), font: 'Courier New' }));
    else out.push(new D.TextRun({ ...base, text: typo(tok) }));
  }
  return out;
}

const AUTO = { lineRule: 'auto' }; // without it LibreOffice treats line spacing as exact and clips images
const sp = (extra = {}) => ({ spacing: { line: DOUBLE, before: 0, after: 0, ...AUTO }, ...extra });

// Body paragraph: first line indented 0.5 in, left aligned, double spaced.
const p = (text, o = {}) => new D.Paragraph({ ...sp(), indent: { firstLine: IND }, children: runs(text), ...o });
const pFlush = (text, o = {}) => new D.Paragraph({ ...sp(), children: runs(text), ...o });
const center = (text, o = {}) => new D.Paragraph({ ...sp(), alignment: D.AlignmentType.CENTER, children: runs(text, o.run || {}), ...(o.para || {}) });
const blank = () => new D.Paragraph({ ...sp(), children: [] });
const pageBreak = () => new D.Paragraph({ ...sp(), children: [new D.PageBreak()] });

// APA heading levels. 1-3 stand alone; 4-5 run in with the paragraph text.
const h1 = (t, o = {}) => new D.Paragraph({ heading: D.HeadingLevel.HEADING_1, children: runs(t), ...o });
const h2 = (t) => new D.Paragraph({ heading: D.HeadingLevel.HEADING_2, children: runs(t) });
const h3 = (t) => new D.Paragraph({ heading: D.HeadingLevel.HEADING_3, children: runs(t) });
const h4 = (t, text) => new D.Paragraph({ heading: D.HeadingLevel.HEADING_4,
  children: [...runs(t, { bold: true }), new D.TextRun({ text: ' ', bold: false }), ...runs(text, { bold: false })] });
const h5 = (t, text) => new D.Paragraph({ heading: D.HeadingLevel.HEADING_5,
  children: [...runs(t, { bold: true, italics: true }), new D.TextRun({ text: ' ', bold: false, italics: false }), ...runs(text, { bold: false, italics: false })] });

// Block quotation (40+ words): whole block indented 0.5 in, no quotation marks.
const quote = (text) => new D.Paragraph({ ...sp(), indent: { left: IND }, children: runs(text) });

const bullets = (items) => items.map((t) => new D.Paragraph({ ...sp(), numbering: { reference: 'bullets', level: 0 }, children: runs(t) }));
let listInstance = 0;
const numbered = (items) => { listInstance++; return items.map((t) => new D.Paragraph({ ...sp(),
  numbering: { reference: 'numbers', level: 0, instance: listInstance }, children: runs(t) })); };

// APA table: bold number, italic title, horizontal rules only, optional note.
function table({ num, title, widths, header, rows, note, align }) {
  const total = widths.reduce((a, b) => a + b, 0);
  const scale = TEXT_W / total;
  const w = widths.map((x) => Math.round(x * scale));
  const line = { style: D.BorderStyle.SINGLE, size: 8, color: '000000' };
  const none = { style: D.BorderStyle.NONE, size: 0, color: 'FFFFFF' };
  const cell = (t, i, isHead, isLast) => new D.TableCell({
    width: { size: w[i], type: D.WidthType.DXA },
    margins: { top: 60, bottom: 60, left: 100, right: 100 },
    borders: { top: isHead ? line : none, bottom: isHead || isLast ? line : none, left: none, right: none },
    children: [new D.Paragraph({ spacing: { line: 240, before: 0, after: 0, ...AUTO }, keepNext: !isLast, // keep short tables on one page
      alignment: isHead ? D.AlignmentType.CENTER : (align && align[i] === 'c' ? D.AlignmentType.CENTER : D.AlignmentType.LEFT),
      children: runs(t) })],
  });
  const trs = [new D.TableRow({ tableHeader: true, children: header.map((t, i) => cell(t, i, true, false)) })]
    .concat(rows.map((r, ri) => new D.TableRow({ cantSplit: true, children: r.map((t, i) => cell(t, i, false, ri === rows.length - 1)) })));
  const out = [
    new D.Paragraph({ ...sp(), keepNext: true, children: [new D.TextRun({ text: `Table ${num}`, bold: true })] }),
    new D.Paragraph({ ...sp(), keepNext: true, children: runs(title, { italics: true }) }),
    new D.Table({ width: { size: TEXT_W, type: D.WidthType.DXA }, columnWidths: w, rows: trs,
      borders: { top: none, bottom: none, left: none, right: none, insideHorizontal: none, insideVertical: none } }),
  ];
  if (note) out.push(new D.Paragraph({ ...sp(), children: [new D.TextRun({ text: 'Note.', italics: true }), new D.TextRun(' '), ...runs(note)] }));
  else out.push(blank());
  return out;
}

// APA figure: bold number, italic title, image, optional note. widthIn = printed width in inches.
function figure({ num, title, file, widthIn, note }) {
  const buf = fs.readFileSync(path.join(ASSETS, file));
  const W = buf.readUInt32BE(16), H = buf.readUInt32BE(20); // PNG header
  const wPx = Math.round(widthIn * 96), hPx = Math.round(wPx * H / W);
  const out = [
    new D.Paragraph({ ...sp(), keepNext: true, children: [new D.TextRun({ text: `Figure ${num}`, bold: true })] }),
    new D.Paragraph({ ...sp(), keepNext: true, children: runs(title, { italics: true }) }),
    new D.Paragraph({ spacing: { line: 240, before: 120, after: 120, ...AUTO }, alignment: D.AlignmentType.CENTER, keepNext: !!note,
      children: [new D.ImageRun({ type: 'png', data: buf, transformation: { width: wPx, height: hPx } })] }),
  ];
  if (note) out.push(new D.Paragraph({ ...sp(), children: [new D.TextRun({ text: 'Note.', italics: true }), new D.TextRun(' '), ...runs(note)] }));
  return out;
}

// Code listing (APA has no rule; monospace, single spaced, indented).
const code = (lines) => lines.split('\n').map((l) => new D.Paragraph({ spacing: { line: 240, before: 0, after: 0, ...AUTO },
  children: [new D.TextRun({ text: l || ' ', font: 'Courier New', size: 19 })] }));

// Reference entry: hanging indent 0.5 in, double spaced.
const ref = (text) => new D.Paragraph({ ...sp(), indent: { left: IND, hanging: IND }, children: runs(text) });

const styles = {
  default: { document: { run: { font: FONT, size: SIZE }, paragraph: { spacing: { line: DOUBLE, before: 0, after: 0, ...AUTO } } } },
  paragraphStyles: [
    { id: 'Heading1', name: 'Heading 1', basedOn: 'Normal', next: 'Normal', quickFormat: true,
      run: { font: FONT, size: SIZE, bold: true, color: '000000' },
      paragraph: { alignment: D.AlignmentType.CENTER, spacing: { line: DOUBLE, before: 0, after: 0, ...AUTO }, keepNext: true, outlineLevel: 0 } },
    { id: 'Heading2', name: 'Heading 2', basedOn: 'Normal', next: 'Normal', quickFormat: true,
      run: { font: FONT, size: SIZE, bold: true, color: '000000' },
      paragraph: { spacing: { line: DOUBLE, before: 0, after: 0, ...AUTO }, keepNext: true, outlineLevel: 1 } },
    { id: 'Heading3', name: 'Heading 3', basedOn: 'Normal', next: 'Normal', quickFormat: true,
      run: { font: FONT, size: SIZE, bold: true, italics: true, color: '000000' },
      paragraph: { spacing: { line: DOUBLE, before: 0, after: 0, ...AUTO }, keepNext: true, outlineLevel: 2 } },
    { id: 'Heading4', name: 'Heading 4', basedOn: 'Normal', next: 'Normal', quickFormat: true,
      run: { font: FONT, size: SIZE, color: '000000' },
      paragraph: { indent: { firstLine: IND }, spacing: { line: DOUBLE, before: 0, after: 0, ...AUTO }, outlineLevel: 3 } },
    { id: 'Heading5', name: 'Heading 5', basedOn: 'Normal', next: 'Normal', quickFormat: true,
      run: { font: FONT, size: SIZE, color: '000000' },
      paragraph: { indent: { firstLine: IND }, spacing: { line: DOUBLE, before: 0, after: 0, ...AUTO }, outlineLevel: 4 } },
    { id: 'FootnoteText', name: 'footnote text', basedOn: 'Normal', run: { font: FONT, size: 20 }, paragraph: { spacing: { line: 240, before: 0, after: 0, ...AUTO } } },
  ],
};

const numbering = { config: [
  { reference: 'bullets', levels: [{ level: 0, format: D.LevelFormat.BULLET, text: '\u2022', alignment: D.AlignmentType.LEFT,
    style: { paragraph: { indent: { left: IND * 2, hanging: 360 } } } }] },
  { reference: 'numbers', levels: [{ level: 0, format: D.LevelFormat.DECIMAL, text: '%1.', alignment: D.AlignmentType.LEFT,
    style: { paragraph: { indent: { left: IND * 2, hanging: 360 } } } }] },
] };

// Page number top right on every page, including the title page (student papers have no running head).
const pageNumberHeader = () => new D.Header({ children: [new D.Paragraph({ alignment: D.AlignmentType.RIGHT,
  children: [new D.TextRun({ children: [D.PageNumber.CURRENT], font: FONT, size: SIZE })] })] });

function writeDoc(file, { children, footnotes, title }) {
  const doc = new D.Document({
    creator: 'Project supervision', title, styles, numbering, footnotes,
    features: { updateFields: true },
    sections: [{ properties: { page: { size: A4, margin: { top: MARGIN, bottom: MARGIN, left: MARGIN, right: MARGIN, header: 720 } } },
      headers: { default: pageNumberHeader() }, children }],
  });
  return D.Packer.toBuffer(doc).then((b) => fs.writeFileSync(file, b));
}

module.exports = { D, runs, p, pFlush, center, blank, pageBreak, h1, h2, h3, h4, h5, quote, bullets, numbered, table, figure, code, ref,
  writeDoc, FONT, SIZE, DOUBLE, IND, TEXT_W, sp };
