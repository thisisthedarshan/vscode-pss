// Regression checks for syntaxes/pss.tmLanguage.json.
//   node check.mjs            run all checks (exit 1 on failure)
//   node check.mjs --update   rewrite fixtures/*.tokens snapshots from the current grammar
//
// 1. The JSON matches what generate.py produces (catches hand edits / forgotten regeneration).
// 2. Every Table 3 keyword gets a scope.
// 3. fixtures/*.pss tokenize exactly as recorded in fixtures/*.tokens, with no rule left open.
// 4. If .corpus/ exists (see extract-lrm-examples.py): no rule left open and no invalid.* token in any
//    LRM example.
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { execFileSync } from 'node:child_process';
import { loadPssGrammar, loadMarkdownGrammar, tokenize, formatTokens, HERE, DEFAULT_GRAMMAR } from './lib.mjs';

const update = process.argv.includes('--update');
let failures = 0;
const fail = (msg) => { failures++; console.log(`  FAIL ${msg}`); };

// 1. generated == committed
console.log('generator');
{
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'pss-gen-'));
  execFileSync('python3', [path.join(HERE, 'generate.py'), path.join(dir, 'pss.tmLanguage.json')], { stdio: 'ignore' });
  for (const name of ['pss.tmLanguage.json', 'pss.markdownHighlighting.json']) {
    const committed = path.join(path.dirname(DEFAULT_GRAMMAR), name);
    if (fs.readFileSync(path.join(dir, name), 'utf8') !== fs.readFileSync(committed, 'utf8')) {
      fail(`syntaxes/${name} differs from generate.py output — run \`npm run generate\``);
    } else console.log(`  ok  syntaxes/${name} is up to date with generate.py`);
  }
}

const grammar = await loadPssGrammar();
const rawGrammar = JSON.parse(fs.readFileSync(DEFAULT_GRAMMAR, 'utf8'));

// 2. keywords
console.log('keywords');
{
  const missing = rawGrammar.tokenTypes.keywords.filter((kw) => {
    const { tokens } = tokenize(grammar, `${kw} `);
    const t = tokens.find((x) => x.text === kw);
    return !t || !t.scopes.some((s) => !s.startsWith('meta.') && s !== 'source.pss');
  });
  if (missing.length) fail(`keywords without a scope: ${missing.join(', ')}`);
  else console.log(`  ok  all ${rawGrammar.tokenTypes.keywords.length} keywords scoped`);
}

// 3. fixture snapshots
console.log('fixtures');
const fixtureDir = path.join(HERE, 'fixtures');
for (const f of fs.readdirSync(fixtureDir).filter((n) => n.endsWith('.pss')).sort()) {
  const src = path.join(fixtureDir, f);
  const snap = src.replace(/\.pss$/, '.tokens');
  const { tokens, leakDepth } = tokenize(grammar, fs.readFileSync(src, 'utf8'));
  if (leakDepth) fail(`${f}: ${leakDepth} rule(s) still open at end of file`);
  const got = formatTokens(tokens) + '\n';
  if (update) { fs.writeFileSync(snap, got); console.log(`  wrote ${path.basename(snap)}`); continue; }
  if (!fs.existsSync(snap)) { fail(`${f}: no snapshot — run \`npm run update\``); continue; }
  const want = fs.readFileSync(snap, 'utf8');
  if (got === want) { console.log(`  ok  ${f}`); continue; }
  const a = want.split('\n'), b = got.split('\n');
  const diffs = [];
  for (let i = 0; i < Math.max(a.length, b.length) && diffs.length < 8; i++) {
    if (a[i] !== b[i]) diffs.push(`      - ${a[i] ?? ''}\n      + ${b[i] ?? ''}`);
  }
  fail(`${f}: tokens differ from ${path.basename(snap)} (first differences below; \`npm run update\` if intended)\n${diffs.join('\n')}`);
}

// 3b. Markdown injection: fenced pss / c / sv blocks in .md files
console.log('markdown fences');
{
  const md = await loadMarkdownGrammar();
  const text = fs.readFileSync(path.join(fixtureDir, 'markdown-fences.md'), 'utf8');
  const { tokens, leakDepth } = tokenize(md, text);
  const want = [['action', 'source.pss'], ['int', 'source.c'], ['module', 'source.systemverilog'], ['after', null]];
  for (const [word, scope] of want) {
    const t = tokens.find((x) => x.text.trim() === word);
    const embedded = t && t.scopes.some((s) => s.startsWith('meta.embedded.block'));
    if (!t || (scope ? !embedded : embedded)) fail(`markdown-fences.md: "${word}" ${scope ? 'not highlighted as ' + scope : 'still inside a code block'}`);
  }
  if (leakDepth > 1) fail(`markdown-fences.md: ${leakDepth} rule(s) still open at end of file`);
  if (!failures) console.log('  ok  ```pss, ```c and ```sv blocks embed their language and close');
}

// 4. LRM example corpus
const corpusDir = path.join(HERE, '.corpus');
if (fs.existsSync(corpusDir)) {
  console.log('LRM corpus');
  let files = 0, problems = 0;
  for (const f of fs.readdirSync(corpusDir).filter((n) => n.endsWith('.pss')).sort()) {
    files++;
    const { invalid, leakDepth } = tokenize(grammar, fs.readFileSync(path.join(corpusDir, f), 'utf8'));
    if (leakDepth) { problems++; fail(`${f}: ${leakDepth} rule(s) still open at end of file`); }
    for (const t of invalid) { problems++; fail(`${f}:${t.line}:${t.col} ${JSON.stringify(t.text)} ${t.scopes.join(' ')}`); }
  }
  if (!problems) console.log(`  ok  ${files} examples, no open rules or invalid tokens`);
} else {
  console.log('LRM corpus: skipped (run `npm run corpus` to extract it from the PSS 3.1 KB)');
}

console.log(failures ? `\n${failures} failure(s)` : '\nall checks passed');
process.exit(failures ? 1 : 0);
