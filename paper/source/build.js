const fs = require('fs');
const lib = require('./lib.js');
const { Document, Packer, Paragraph, TextRun, SectionType, AlignmentType, FONT, PAGE, MARGIN, GAP, runs, figure, cited, REFS, TabStopType } = lib;
const A = require('./build_a.js'), B = require('./build_b.js'), C = require('./build_c.js');

// ---- build in reading order (citation, table, figure and equation numbers follow call order)
const front = A.titleBlock();
const abs = A.abstractBlock();
const intro = A.intro();
const related = A.related();
const problem = A.problem();
const designA = B.design();
const fig1 = figure('/home/claude/paper/fig/fig1_architecture.png',
  'Architecture of the drafting pipeline. Data of the active context c is reachable only through the isolation boundary; claims are checked against the fact set built from that context, and flagged sentences can be removed and the draft re-verified.', 7.0, { centerCaption: false });
const designRest = B.design2();
const setup = C.setup();
const results = C.results();
const discussion = C.discussion();
const conclusion = C.conclusion();

const refHeading = new Paragraph({ alignment: AlignmentType.CENTER, spacing: { before: 200, after: 80 }, keepNext: true, children: [new TextRun({ text: 'REFERENCES', font: FONT, size: 20 })] });
const refs = cited.map((k, i) => new Paragraph({ alignment: AlignmentType.JUSTIFIED, spacing: { after: 30, line: 216 }, indent: { left: 360, hanging: 360 },
  tabStops: [{ type: TabStopType.LEFT, position: 360 }], children: [new TextRun({ text: `[${i + 1}]\t`, font: FONT, size: 16 }), ...runs(REFS[k], { size: 16 })] }));

const page = { size: { width: PAGE.w, height: PAGE.h }, margin: { top: MARGIN.top, bottom: MARGIN.bottom, left: MARGIN.left, right: MARGIN.right, header: 500, footer: 500 } };
const twoCol = { type: SectionType.CONTINUOUS, page, column: { count: 2, space: GAP, equalWidth: true } };
const oneCol = { type: SectionType.CONTINUOUS, page, column: { count: 1 } };

const doc = new Document({
  creator: 'Authors', title: A.TITLE, description: 'Context-scoped retrieval and claim verification for email drafting',
  styles: { default: { document: { run: { font: FONT, size: 20 }, paragraph: { spacing: { after: 0 } } } } },
  sections: [
    { properties: { page, column: { count: 1 } }, children: front },
    { properties: twoCol, children: [...abs, ...intro, ...related, ...problem, ...designA] },
    { properties: oneCol, children: fig1 },
    { properties: twoCol, children: [...designRest, ...setup, ...results, ...discussion, ...conclusion, refHeading, ...refs] },
  ],
});
Packer.toBuffer(doc).then((b) => { fs.writeFileSync('/home/claude/paper/paper.docx', b); console.log('written', b.length, 'bytes; references cited:', cited.length); });
