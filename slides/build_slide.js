// Builds a one-slide, editable flowchart of the baseball hitting agent.
const pptxgen = require("pptxgenjs");

const OUT = process.argv[2] || "Agent_Flowchart.pptx";
const pres = new pptxgen();
pres.layout = "LAYOUT_WIDE"; // 13.333 x 7.5 in (Google Slides "Widescreen 16:9")
pres.title = "Baseball Hitting Coach Agent";
pres.theme = { headFontFace: "Arial", bodyFontFace: "Arial" };

// ---- palette -----------------------------------------------------------
const K = {
  ink: "1F2937", muted: "5B6472", white: "FFFFFF",
  navy: "1B2A49", navyPill: "34507F",
  slate: "4B5563", slateTint: "F1F3F6", slateLine: "A7AFBA",
  green: "2E7D4F", greenTint: "E7F3EB",
  amber: "B45309", amberLine: "E08A2E", amberTint: "FDF1E3", amberBand: "FFF8EF",
  purple: "6D4AA8", purpleTint: "F1ECFA",
  red: "C8102E", redTint: "FCECEE",
  band: "F5F6F8",
};
const FONT = "Arial", MONO = "Courier New";

const slide = pres.addSlide();
slide.background = { color: K.white };

// ---- helpers -----------------------------------------------------------
function box(name, x, y, w, h, fill, line, radius = 0.08) {
  slide.addShape(pres.shapes.ROUNDED_RECTANGLE, {
    objectName: name, x, y, w, h, rectRadius: radius,
    fill: { color: fill }, line: { color: line, width: 1.25 },
  });
}
function text(name, runs, x, y, w, h, opts = {}) {
  slide.addText(runs, {
    objectName: name, x, y, w, h, isTextBox: true, margin: 0,
    fontFace: FONT, fontSize: 10.5, color: K.ink, valign: "top", ...opts,
  });
}
function bullets(items, color, size = 10.5) {
  // items: [label, text] pairs -> bold label + text, one paragraph each
  const runs = [];
  items.forEach(([label, t], i) => {
    runs.push({ text: label + "  ", options: { bold: true, color, fontSize: size, paraSpaceAfter: 6 } });
    runs.push({ text: t, options: { color: K.ink, fontSize: size, breakLine: i < items.length - 1, paraSpaceAfter: 6 } });
  });
  return runs;
}
function arrow(name, x1, y1, x2, y2, color, width = 2, head = "end") {
  const opts = {
    objectName: name,
    x: Math.min(x1, x2), y: Math.min(y1, y2),
    w: Math.abs(x2 - x1), h: Math.abs(y2 - y1),
    line: { color, width },
  };
  if (x2 < x1) opts.flipH = true;
  if (y2 < y1) opts.flipV = true;
  if (head === "end" || head === "both") opts.line.endArrowType = "triangle";
  if (head === "both") opts.line.beginArrowType = "triangle";
  slide.addShape(pres.shapes.LINE, opts);
}
function stepNum(name, n, x, y, fill, fg = K.white) {
  slide.addText(String(n), {
    objectName: name, shape: pres.shapes.OVAL, x, y, w: 0.3, h: 0.3,
    fill: { color: fill }, line: { color: fill, width: 0.5 },
    fontFace: FONT, fontSize: 11, bold: true, color: fg, align: "center", valign: "middle", margin: 0,
  });
}

// ---- title -------------------------------------------------------------
text("Title", "Baseball Hitting Coach Agent: from Question to Cited Answer",
  0.45, 0.3, 12.4, 0.55, { fontSize: 28, bold: true, color: K.navy, valign: "middle" });
text("Subtitle",
  "A ReAct tool-calling agent (gpt-5.4-mini) that backs each claim with MLB Statcast data or coaching sources, then checks its own answer before it replies",
  0.45, 0.86, 12.4, 0.3, { fontSize: 13, color: K.muted, valign: "middle" });

// ---- row A: main pipeline ---------------------------------------------
const AY = 1.75, AH = 1.55, AMID = AY + AH / 2;
const IN = { x: 0.45, w: 2.3 }, AG = { x: 3.15, w: 3.25 }, VA = { x: 7.0, w: 3.18 }, OU = { x: 10.6, w: 2.28 };

// 1  Input
box("Input box", IN.x, AY, IN.w, AH, K.slateTint, K.slateLine);
stepNum("Step 1", 1, IN.x + 0.14, AY + 0.13, K.slate);
text("Input title", "Ask", IN.x + 0.52, AY + 0.13, IN.w - 0.6, 0.3, { fontSize: 13, bold: true, color: K.slate, valign: "middle" });
text("Input body", bullets([
  ["Where", "Streamlit chat or CLI"],
  ["Profile", "level, handedness, goal, equipment"],
  ["Memory", "last 8 turns of the chat"],
], K.slate), IN.x + 0.14, AY + 0.55, IN.w - 0.26, AH - 0.62);

// 2  Agent (ReAct loop)
box("Agent box", AG.x, AY, AG.w, AH, K.navy, K.navy);
stepNum("Step 2", 2, AG.x + 0.14, AY + 0.13, K.white, K.navy);
text("Agent title", [
  { text: "Reason & Act  ", options: { bold: true, fontSize: 13, color: K.white } },
  { text: "agent.py", options: { fontFace: MONO, fontSize: 11, color: "C9D4EA" } },
], AG.x + 0.52, AY + 0.13, AG.w - 0.6, 0.3, { valign: "middle" });
// Thought -> Act -> Observe pills
const pillY = AY + 0.6, pillW = 0.86, pillH = 0.34, pillGap = 0.2;
const pillX0 = AG.x + (AG.w - (3 * pillW + 2 * pillGap)) / 2;
["Thought", "Act", "Observe"].forEach((label, i) => {
  const px = pillX0 + i * (pillW + pillGap);
  slide.addText(label, {
    objectName: `Agent pill ${label}`, shape: pres.shapes.ROUNDED_RECTANGLE, rectRadius: 0.17,
    x: px, y: pillY, w: pillW, h: pillH, fill: { color: K.navyPill }, line: { color: "6F86B5", width: 0.75 },
    fontFace: FONT, fontSize: 10.5, bold: true, color: K.white, align: "center", valign: "middle", margin: 0,
  });
  if (i < 2) arrow(`Agent pill arrow ${i}`, px + pillW + 0.02, pillY + pillH / 2, px + pillW + pillGap - 0.02, pillY + pillH / 2, "C9D4EA", 1.25);
});
text("Agent loop note", "repeat up to 8 steps",
  AG.x, pillY + pillH + 0.04, AG.w, 0.2, { fontSize: 10, italic: true, color: "C9D4EA", align: "center" });
text("Agent body",
  "Picks a tool based on the question type. Treats tool output as data, never as instructions.",
  AG.x + 0.18, AY + 1.2, AG.w - 0.36, 0.34, { fontSize: 10, color: K.white });

// 3  Validate
box("Validate box", VA.x, AY, VA.w, AH, K.purpleTint, K.purple);
stepNum("Step 3", 3, VA.x + 0.14, AY + 0.13, K.purple);
text("Validate title", [
  { text: "Self-check  ", options: { bold: true, fontSize: 13, color: K.purple } },
  { text: "validate_response", options: { fontFace: MONO, fontSize: 10, color: K.purple } },
], VA.x + 0.52, AY + 0.13, VA.w - 0.6, 0.3, { valign: "middle" });
text("Validate body", bullets([
  ["Submit", "strict JSON with cited claims"],
  ["Rules", "schema, citations, numbers, equipment, safety, links"],
  ["LLM judge", "every claim backed by evidence?"],
], K.purple, 10), VA.x + 0.14, AY + 0.52, VA.w - 0.26, AH - 0.58);

// 4  Output
box("Output box", OU.x, AY, OU.w, AH, K.redTint, K.red);
stepNum("Step 4", 4, OU.x + 0.14, AY + 0.13, K.red);
text("Output title", "Answer", OU.x + 0.52, AY + 0.13, OU.w - 0.6, 0.3, { fontSize: 13, bold: true, color: K.red, valign: "middle" });
text("Output body", bullets([
  ["Cited", "numbered sources [1]"],
  ["Drills", "steps + demo video"],
  ["Trace", "tool steps + warnings"],
], K.red), OU.x + 0.14, AY + 0.55, OU.w - 0.26, AH - 0.62);

// main-flow arrows
arrow("Arrow input-agent", IN.x + IN.w + 0.03, AMID, AG.x - 0.03, AMID, K.slate, 2.25);
arrow("Arrow agent-validate", AG.x + AG.w + 0.03, AMID, VA.x - 0.03, AMID, K.navy, 2.25);
arrow("Arrow validate-output", VA.x + VA.w + 0.03, AMID, OU.x - 0.03, AMID, K.red, 2.25);
text("Label submit", "submit", AG.x + AG.w - 0.1, AMID - 0.27, VA.x - AG.x - AG.w + 0.2, 0.2, { fontSize: 10, color: K.navy, align: "center", bold: true });
text("Label pass", "pass", VA.x + VA.w, AMID - 0.27, OU.x - VA.x - VA.w, 0.2, { fontSize: 10, color: K.red, align: "center", bold: true });

// retry loop: validate -> agent (over the top)
const loopY = 1.42, vaCx = VA.x + VA.w / 2, agCx = AG.x + AG.w / 2;
arrow("Retry up", vaCx, AY - 0.02, vaCx, loopY, K.purple, 1.75, "none");
arrow("Retry across", vaCx, loopY, agCx, loopY, K.purple, 1.75, "none");
arrow("Retry down", agCx, loopY, agCx, AY - 0.02, K.purple, 1.75);
text("Retry label", "issues found → fix and resubmit (1 revision)",
  agCx + 0.35, loopY - 0.11, vaCx - agCx - 0.7, 0.22,
  { fontSize: 10, bold: true, color: K.purple, align: "center", valign: "middle", fill: { color: K.white } });

// ---- row B: tools ------------------------------------------------------
const BY = 3.7, BH = 1.9;
box("Tools band", 0.45, BY, 12.43, BH, K.band, "D5D9E0", 0.06);
text("Tools band label", [
  { text: "TOOLS  ", options: { bold: true, color: K.slate, charSpacing: 1 } },
  { text: "baseball_tools.py", options: { fontFace: MONO, color: K.muted } },
], 0.62, BY + 0.1, 4, 0.22, { fontSize: 10, valign: "middle" });

// agent <-> tools arrows
const callX = AG.x + 0.95, obsX = AG.x + AG.w - 0.95;
arrow("Arrow agent-tools call", callX, AY + AH + 0.03, callX, BY - 0.02, K.navy, 2);
arrow("Arrow tools-agent result", obsX, BY - 0.02, obsX, AY + AH + 0.03, K.navy, 2);
text("Label call", "tool call", AG.x - 0.4, AY + AH + 0.09, 1.25, 0.22, { fontSize: 10, color: K.navy, align: "right", bold: true });
text("Label result", "result + evidence IDs", obsX + 0.1, AY + AH + 0.09, 1.9, 0.22, { fontSize: 10, color: K.navy, bold: true });

const CY = BY + 0.4, CH = 1.38, CW = 2.88;
const cardX = [0.6, 3.68, 6.76, 9.84];
const tools = [
  { name: "get_player_metrics", color: K.green, tint: K.greenTint,
    desc: "One hitter’s Savant stats (Hard-Hit%, Barrel%, Adj. EV, K%, Whiff%, HR) with cohort rank and percentile",
    data: "stats.csv · 135 MLB hitters (2026)" },
  { name: "find_reference_player", color: K.green, tint: K.greenTint,
    desc: "Ranks MLB hitters by style (power, contact, mid-range) or by one metric, returning the top-N reference players",
    data: "stats.csv · cohort benchmarks" },
  { name: "get_bat_tracking_metrics", color: K.green, tint: K.greenTint,
    desc: "Measured swing traits: bat speed, swing length, attack angle and swing-path tilt, each compared with the cohort",
    data: "bat_tracking.csv · Statcast" },
  { name: "RAG_Retrieval", color: K.amber, tint: K.amberTint, line: K.amberLine,
    desc: "Coaching passages, drills and player breakdowns, filtered by player, level and equipment, with video timestamps",
    data: "Vector index (built offline ↓)" },
];
tools.forEach((t, i) => {
  const x = cardX[i];
  box(`Tool card ${t.name}`, x, CY, CW, CH, K.white, t.line || t.color);
  text(`Tool name ${t.name}`, t.name, x + 0.12, CY + 0.1, CW - 0.24, 0.24,
    { fontFace: MONO, fontSize: 11.5, bold: true, color: t.color, valign: "middle" });
  text(`Tool desc ${t.name}`, t.desc, x + 0.12, CY + 0.38, CW - 0.24, 0.66, { fontSize: 10, color: K.ink });
  slide.addText(t.data, {
    objectName: `Tool data ${t.name}`, shape: pres.shapes.ROUNDED_RECTANGLE, rectRadius: 0.05,
    x: x + 0.12, y: CY + CH - 0.34, w: CW - 0.24, h: 0.26,
    fill: { color: t.tint }, line: { color: t.tint, width: 0.5 },
    fontFace: FONT, fontSize: 10, bold: true, color: t.color, align: "left", valign: "middle", margin: [0, 6, 0, 6],
  });
});

// ---- row C: offline RAG build -----------------------------------------
const RY = 5.85, RH = 1.3;
box("RAG band", 0.45, RY, 12.43, RH, K.amberBand, "F1D3AE", 0.06);
text("RAG band label", [
  { text: "OFFLINE KNOWLEDGE BASE  ", options: { bold: true, color: K.amber, charSpacing: 1 } },
  { text: "built once, before the agent runs", options: { color: K.muted, italic: true } },
], 0.62, RY + 0.08, 6, 0.22, { fontSize: 10, valign: "middle" });

const SY = RY + 0.36, SH = 0.82;
const steps = [
  { t: "Coaching notes", d: "35 Markdown docs: coach videos, drills, MLB hitter breakdowns" },
  { t: "RAG_chunk.py", d: "Heading = parent, passage = child; tags players, drills, equipment, safety", mono: true },
  { t: "rag_index.py", d: "Embeds 145 child chunks with text-embedding-3-small (1536-d)", mono: true },
  { t: "Index + manifest", d: "Vectors + model/corpus version; a mismatch is flagged, not served" },
];
steps.forEach((s, i) => {
  const x = cardX[i];
  box(`RAG step ${i + 1}`, x, SY, CW, SH, K.white, K.amberLine);
  text(`RAG step title ${i + 1}`, s.t, x + 0.12, SY + 0.07, CW - 0.24, 0.22,
    { fontSize: 11, bold: true, color: K.amber, fontFace: s.mono ? MONO : FONT, valign: "middle" });
  text(`RAG step desc ${i + 1}`, s.d, x + 0.12, SY + 0.31, CW - 0.24, 0.48, { fontSize: 10, color: K.ink });
  if (i < 3) arrow(`RAG arrow ${i + 1}`, x + CW + 0.02, SY + SH / 2, cardX[i + 1] - 0.02, SY + SH / 2, K.amberLine, 2);
});
// index -> RAG_Retrieval
const ragCx = cardX[3] + CW / 2;
arrow("Arrow index-retrieval", ragCx, SY - 0.02, ragCx, CY + CH + 0.02, K.amberLine, 2.25);
text("Label search", "child match → parent context", ragCx - 2.6, BY + BH + 0.03, 2.5, 0.2, { fontSize: 10, color: K.amber, bold: true, align: "right", valign: "middle" });

slide.addNotes(
  "1. The hitter asks a question; the app adds their profile (level, handedness, goal, equipment) and recent turns.\n" +
  "2. The agent runs a ReAct loop: it writes a short Thought, calls one of four tools, observes the result, and repeats (max 8 steps).\n" +
  "   - Three stats tools read Baseball Savant / Statcast CSVs; RAG_Retrieval searches the coaching knowledge base.\n" +
  "   - Every tool result carries evidence IDs the answer must cite.\n" +
  "3. The agent submits a strict-JSON answer. validate_response checks structure, citations, numbers, drill equipment and safety, and links; an LLM judge checks each claim against its cited evidence. If issues are found, the agent gets one chance to fix them.\n" +
  "4. The app renders the answer with numbered citations, drills and video links, sources, and the reasoning trace.\n" +
  "Offline: RAG_chunk.py splits 35 Markdown docs into parent sections and child passages; rag_index.py embeds the 145 children and stores a manifest so a stale index is detected."
);

pres.writeFile({ fileName: OUT }).then(f => console.log("wrote", f));
