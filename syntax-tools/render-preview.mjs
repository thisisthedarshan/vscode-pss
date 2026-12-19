// Render PSS files to a standalone HTML page with Shiki and a VS Code theme, to eyeball the highlighting.
// usage: node render-preview.mjs out.html [--theme dark-plus|light-plus|...] file.pss [...]
import fs from 'node:fs';
import path from 'node:path';
import { createHighlighter } from 'shiki';
import { DEFAULT_GRAMMAR } from './lib.mjs';

const args = process.argv.slice(2);
const out = args.shift();
let theme = 'dark-plus';
const files = [];
for (let i = 0; i < args.length; i++) {
  if (args[i] === '--theme') theme = args[++i];
  else files.push(args[i]);
}
if (!out || !files.length) {
  console.error('usage: node render-preview.mjs out.html [--theme name] file.pss [...]');
  process.exit(2);
}

const pss = JSON.parse(fs.readFileSync(DEFAULT_GRAMMAR, 'utf8'));
const hl = await createHighlighter({
  themes: [theme],
  langs: ['c', 'cpp', 'system-verilog', { ...pss, name: 'pss', embeddedLangs: ['c', 'cpp', 'system-verilog'] }],
});
const bg = hl.getTheme(theme).bg;
const esc = (s) => s.replace(/[&<>]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;' }[c]));
const body = files.map((f) => `<h3>${esc(path.basename(f))}</h3>\n` +
  hl.codeToHtml(fs.readFileSync(f, 'utf8'), { lang: 'pss', theme })).join('\n');
fs.writeFileSync(out, `<!doctype html><meta charset="utf-8"><title>PSS highlighting preview</title>
<style>body{background:${bg};color:#888;font-family:system-ui,sans-serif;margin:24px}
pre{padding:12px;border-radius:6px;font-size:13px;line-height:1.45;overflow-x:auto;border:1px solid #8884}
h3{font-weight:500}</style>
<h2>PSS TextMate grammar — ${esc(theme)}</h2>
${body}
`);
console.log(`wrote ${out}`);
