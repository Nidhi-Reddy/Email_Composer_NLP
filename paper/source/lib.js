const fs = require('fs');
const {
  Document, Packer, Paragraph, TextRun, Table, TableRow, TableCell, ImageRun, AlignmentType, WidthType, BorderStyle, ShadingType,
  SectionType, TabStopType, VerticalAlign, HeadingLevel, LineRuleType,
} = require('docx');

const FONT = 'Times New Roman';
const PAGE = { w: 11906, h: 16838 };
const MARGIN = { top: 1077, bottom: 2438, left: 1015, right: 1015 };      // IEEE A4: 19 / 43 / 17.9 / 17.9 mm
const GAP = 357;                                                          // 6.3 mm column gap
const FULL = PAGE.w - MARGIN.left - MARGIN.right;                         // 9876 dxa
const COL = Math.floor((FULL - GAP) / 2);                                 // 4759 dxa

// ---------------- citations: numbered in order of first appearance
const REFS = require('./refs.js');
const cited = [];
const cnum = (k) => { if (!REFS[k]) throw new Error('unknown reference key ' + k); let i = cited.indexOf(k); if (i < 0) { cited.push(k); i = cited.length - 1; } return i + 1; };
function citeText(keys) {
  const nums = keys.split(',').map((k) => cnum(k.trim())).sort((a, b) => a - b);
  const parts = []; let i = 0;
  while (i < nums.length) {
    let j = i; while (j + 1 < nums.length && nums[j + 1] === nums[j] + 1) j++;
    if (j - i >= 2) parts.push(`[${nums[i]}]\u2013[${nums[j]}]`); else for (let k = i; k <= j; k++) parts.push(`[${nums[k]}]`);
    i = j + 1;
  }
  return parts.join(', ');
}

// ---------------- inline markup: **bold**  *italic*  `mono`  ^{sup}  _{sub}  [[cite,keys]]
function runs(text, o = {}) {
  const size = o.size || 20;
  const out = [];
  const re = /(\*\*[^*]+\*\*|\*[^*]+\*|`[^`]+`|\^\{[^}]+\}|_\{[^}]+\}|\[\[[^\]]+\]\])/g;
  let last = 0, m;
  const push = (t, extra = {}) => out.push(new TextRun({ text: t, font: FONT, size, bold: o.bold, italics: o.italics, smallCaps: o.smallCaps, ...extra }));
  while ((m = re.exec(text))) {
    if (m.index > last) push(text.slice(last, m.index));
    const tok = m[0];
    if (tok.startsWith('**')) push(tok.slice(2, -2), { bold: true });
    else if (tok.startsWith('*')) push(tok.slice(1, -1), { italics: !o.italics });
    else if (tok.startsWith('`')) out.push(new TextRun({ text: tok.slice(1, -1), font: 'Courier New', size: size - 2 }));
    else if (tok.startsWith('^{')) push(tok.slice(2, -1), { superScript: true });
    else if (tok.startsWith('_{')) push(tok.slice(2, -1), { subScript: true });
    else push(citeText(tok.slice(2, -2)));
    last = m.index + tok.length;
  }
  if (last < text.length) push(text.slice(last));
  return out;
}

// ---------------- paragraph builders
const body = (t, o = {}) => new Paragraph({ alignment: AlignmentType.JUSTIFIED, indent: o.noIndent ? undefined : { firstLine: 227 },
  spacing: { after: 0, line: 228, lineRule: LineRuleType.AUTO }, keepLines: false, children: runs(t, { size: 20 }) });
const h1 = (num, t) => new Paragraph({ alignment: AlignmentType.CENTER, spacing: { before: 200, after: 80 }, keepNext: true,
  children: [new TextRun({ text: `${num}.  `, font: FONT, size: 20 }), new TextRun({ text: t.toUpperCase().replace(/^(.)/, '$1'), font: FONT, size: 20, smallCaps: false })] });
const h2 = (letter, t) => new Paragraph({ alignment: AlignmentType.LEFT, spacing: { before: 120, after: 60 }, keepNext: true,
  children: [new TextRun({ text: `${letter}.  ${t}`, font: FONT, size: 20, italics: true })] });
const para = (t, o = {}) => new Paragraph({ alignment: o.align || AlignmentType.JUSTIFIED, spacing: { after: o.after ?? 60, before: o.before ?? 0, line: 228 },
  indent: o.indent, keepNext: o.keepNext, keepLines: o.keepLines, children: runs(t, { size: o.size || 20, bold: o.bold, italics: o.italics }) });
const hang = (label, t) => new Paragraph({ alignment: AlignmentType.JUSTIFIED, spacing: { after: 40, line: 228 }, indent: { left: 340, hanging: 340 },
  children: [new TextRun({ text: label + '\t', font: FONT, size: 20, bold: true }), ...runs(t, { size: 20 })], tabStops: [{ type: TabStopType.LEFT, position: 340 }] });

// ---------------- tables (IEEE style: rules only, 8 pt)
let tableNo = 0, figNo = 0;
const ROMAN = ['', 'I', 'II', 'III', 'IV', 'V', 'VI', 'VII', 'VIII', 'IX', 'X', 'XI', 'XII', 'XIII', 'XIV'];
const NONE = { style: BorderStyle.NONE, size: 0, color: 'FFFFFF' };
const RULE = (sz = 8) => ({ style: BorderStyle.SINGLE, size: sz, color: '000000' });
function tableCaption(title) {
  tableNo++;
  return [new Paragraph({ alignment: AlignmentType.CENTER, spacing: { before: 120, after: 0 }, keepNext: true, children: [new TextRun({ text: `TABLE ${ROMAN[tableNo]}`, font: FONT, size: 16 })] }),
    new Paragraph({ alignment: AlignmentType.CENTER, spacing: { after: 60 }, keepNext: true, children: [new TextRun({ text: title.toUpperCase(), font: FONT, size: 16 })] })];
}
function table(title, widths, head, rows, o = {}) {
  const total = widths.reduce((a, b) => a + b, 0);
  const align = o.align || widths.map((_, i) => (i === 0 ? AlignmentType.LEFT : AlignmentType.CENTER));
  const cell = (t, i, isHead, rowIdx, last) => new TableCell({
    width: { size: widths[i], type: WidthType.DXA }, verticalAlign: VerticalAlign.CENTER,
    margins: { top: 20, bottom: 20, left: 50, right: 50 },
    borders: { top: isHead && rowIdx === 0 ? RULE(8) : NONE, bottom: isHead ? RULE(4) : last ? RULE(8) : NONE, left: NONE, right: NONE },
    children: [new Paragraph({ alignment: align[i], spacing: { after: 0, line: 216 }, keepNext: !last, children: runs(String(t), { size: o.size || 15, bold: isHead }) })],
  });
  const trs = [new TableRow({ tableHeader: true, cantSplit: true, children: head.map((t, i) => cell(t, i, true, 0, false)) }),
    ...rows.map((r, ri) => new TableRow({ cantSplit: true, children: r.map((t, i) => cell(t, i, false, ri, ri === rows.length - 1)) }))];
  const out = [...tableCaption(title), new Table({ width: { size: total, type: WidthType.DXA }, columnWidths: widths, rows: trs, alignment: AlignmentType.CENTER })];
  if (o.note) out.push(new Paragraph({ alignment: AlignmentType.JUSTIFIED, spacing: { before: 40, after: 120 }, children: runs(o.note, { size: 15 }) }));
  else out.push(new Paragraph({ spacing: { after: 100 }, children: [] }));
  return out;
}

// ---------------- figures
const pngSize = (p) => { const b = fs.readFileSync(p); return { w: b.readUInt32BE(16), h: b.readUInt32BE(20) }; };
function figure(path, caption, widthIn, o = {}) {
  figNo++;
  const { w, h } = pngSize(path);
  const wpx = Math.round(widthIn * 96), hpx = Math.round(wpx * h / w);
  return [new Paragraph({ alignment: AlignmentType.CENTER, spacing: { before: 80, after: 40 }, keepNext: true,
    children: [new ImageRun({ type: 'png', data: fs.readFileSync(path), transformation: { width: wpx, height: hpx },
      altText: { title: `Figure ${figNo}`, description: o.alt || caption, name: `fig${figNo}` } })] }),
  new Paragraph({ alignment: o.centerCaption ? AlignmentType.CENTER : AlignmentType.JUSTIFIED, spacing: { after: 140 },
    children: [new TextRun({ text: `Fig. ${figNo}.  `, font: FONT, size: 16 }), ...runs(caption, { size: 16 })] })];
}

// ---------------- numbered display equation (image, centre tab + right-aligned number)
let eqNo = 0;
const EQMETA = JSON.parse(fs.readFileSync('/home/claude/paper/eq/meta.json'));
function equation(key) {
  eqNo++;
  const [w, h] = EQMETA[key];
  return new Paragraph({ spacing: { before: 60, after: 60 }, tabStops: [{ type: TabStopType.CENTER, position: Math.floor(COL / 2) }, { type: TabStopType.RIGHT, position: COL }],
    children: [new TextRun({ text: '\t', font: FONT, size: 20 }),
      new ImageRun({ type: 'png', data: fs.readFileSync(`/home/claude/paper/eq/${key}.png`), transformation: { width: Math.round(w), height: Math.round(h) }, altText: { title: `Equation ${eqNo}`, description: `Equation ${eqNo}`, name: key } }),
      new TextRun({ text: `\t(${eqNo})`, font: FONT, size: 20 })] });
}

// ---------------- algorithm box
function algorithm(title, lines) {
  const mk = (children, top, bottom) => new TableCell({ width: { size: COL, type: WidthType.DXA }, margins: { top: 30, bottom: 30, left: 80, right: 60 },
    borders: { top: top ? RULE(8) : NONE, bottom: bottom ? RULE(8) : NONE, left: NONE, right: NONE }, children });
  const line = (t, indent) => new Paragraph({ spacing: { after: 0, line: 216 }, indent: { left: indent * 200, hanging: 0 }, children: runs(t, { size: 16 }) });
  const rows = [new TableRow({ children: [mk([new Paragraph({ spacing: { after: 0 }, children: [new TextRun({ text: title, font: FONT, size: 16, bold: true })] })], true, false)] }),
    new TableRow({ children: [mk(lines.map(([t, ind]) => line(t, ind || 0)), true, true)] })];
  return [new Table({ width: { size: COL, type: WidthType.DXA }, columnWidths: [COL], rows }), new Paragraph({ spacing: { after: 100 }, children: [] })];
}

module.exports = { Document, Packer, Paragraph, TextRun, Table, TableRow, TableCell, AlignmentType, WidthType, BorderStyle, SectionType, ShadingType, TabStopType,
  FONT, PAGE, MARGIN, GAP, FULL, COL, runs, body, h1, h2, para, hang, table, figure, equation, algorithm, cited, REFS, citeText, NONE, RULE, VerticalAlign };
