// Run the shipped TF-IDF text classifier (app/engine.js) on a list of texts; prints raw probabilities (25 classes, incl. "other").
const fs = require("fs"), E = require("/home/claude/payroll-intent-poc/app/engine.js");
const tc = require("/home/claude/payroll-intent-poc/app/models/text_classifier.json"), im = require("/home/claude/payroll-intent-poc/app/models/intent_model.json");
E.load(tc, im);
const texts = JSON.parse(fs.readFileSync(process.argv[2], "utf8"));
fs.writeFileSync(process.argv[3], JSON.stringify({ classes: tc.classes, p: texts.map((t) => E.textProba(t).raw.map((x) => +x.toFixed(5))) }));
