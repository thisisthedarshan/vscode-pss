// Print the tokens and scopes the grammar produces, like VS Code's "Inspect Editor Tokens and Scopes".
// usage: node tokenize.mjs [--grammar path] [--no-meta] file.pss [...]
import fs from 'node:fs';
import { loadPssGrammar, tokenize, DEFAULT_GRAMMAR } from './lib.mjs';

const args = process.argv.slice(2);
let grammarPath = DEFAULT_GRAMMAR, noMeta = false;
const files = [];
for (let i = 0; i < args.length; i++) {
  if (args[i] === '--grammar') grammarPath = args[++i];
  else if (args[i] === '--no-meta') noMeta = true;
  else files.push(args[i]);
}
if (!files.length) {
  console.error('usage: node tokenize.mjs [--grammar path] [--no-meta] file.pss [...]');
  process.exit(2);
}

const grammar = await loadPssGrammar(grammarPath);
for (const f of files) {
  const { tokens, leakDepth } = tokenize(grammar, fs.readFileSync(f, 'utf8'));
  for (const t of tokens) {
    if (!t.text.trim()) continue;
    const scopes = noMeta ? t.scopes.filter((s) => !s.startsWith('meta.')) : t.scopes;
    console.log(`${f}:${t.line}:${t.col}  ${JSON.stringify(t.text).padEnd(28)} ${scopes.join(' ')}`);
  }
  if (leakDepth) console.log(`${f}: LEAK — ${leakDepth} rule(s) still open at end of file`);
}
