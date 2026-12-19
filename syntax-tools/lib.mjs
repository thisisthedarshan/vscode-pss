// Shared loader: tokenizes with vscode-textmate + vscode-oniguruma, the engine VS Code itself uses.
// Embedded C / C++ / SystemVerilog grammars come from the `tm-grammars` collection, so no editor install is needed.
import fs from 'node:fs';
import path from 'node:path';
import { createRequire } from 'node:module';
import { fileURLToPath } from 'node:url';
import { grammars as tmGrammars } from 'tm-grammars';

const require = createRequire(import.meta.url);
const vsctm = require('vscode-textmate');
const oniguruma = require('vscode-oniguruma');

export const HERE = path.dirname(fileURLToPath(import.meta.url));
export const DEFAULT_GRAMMAR = path.join(HERE, '..', 'syntaxes', 'pss.tmLanguage.json');

let onigReady;
function onigLib() {
  onigReady ??= oniguruma.loadWASM(fs.readFileSync(require.resolve('vscode-oniguruma/release/onig.wasm')).buffer);
  return onigReady.then(() => ({
    createOnigScanner: (s) => new oniguruma.OnigScanner(s),
    createOnigString: (s) => new oniguruma.OnigString(s),
  }));
}

const MD_INJECTION = path.join(HERE, '..', 'syntaxes', 'pss.markdownHighlighting.json');

function registry(grammarPath) {
  const byScope = new Map(tmGrammars.map((g) => [g.scopeName, g.name]));
  const load = (file) => vsctm.parseRawGrammar(fs.readFileSync(file, 'utf8'), file);
  return new vsctm.Registry({
    onigLib: onigLib(),
    loadGrammar: async (scope) => {
      if (scope === 'source.pss') return load(grammarPath);
      if (scope === 'markdown.pss.codeblock') return load(MD_INJECTION);
      const name = byScope.get(scope);
      return name ? load(require.resolve(`tm-grammars/grammars/${name}.json`)) : null;
    },
    // what package.json's `injectTo: ["text.html.markdown"]` does in VS Code
    getInjections: (scope) => (scope === 'text.html.markdown' ? ['markdown.pss.codeblock'] : undefined),
  });
}

/** Load source.pss (from `grammarPath`) with every grammar it embeds. */
export async function loadPssGrammar(grammarPath = DEFAULT_GRAMMAR) {
  return registry(grammarPath).loadGrammar('source.pss');
}

/** Load VS Code's Markdown grammar with the PSS fenced-code injection applied. */
export async function loadMarkdownGrammar(grammarPath = DEFAULT_GRAMMAR) {
  return registry(grammarPath).loadGrammar('text.html.markdown');
}

/**
 * Tokenize `text`. Returns { tokens: [{line, col, text, scopes}], invalid: [...], leakDepth }.
 * leakDepth > 0 means a begin/end rule was still open at end of file.
 */
export function tokenize(grammar, text) {
  const tokens = [];
  let state = vsctm.INITIAL;
  text.split(/\r?\n/).forEach((line, i) => {
    const r = grammar.tokenizeLine(line, state);
    for (const t of r.tokens) {
      tokens.push({ line: i + 1, col: t.startIndex + 1, text: line.substring(t.startIndex, t.endIndex), scopes: t.scopes.slice(1) });
    }
    state = r.ruleStack;
  });
  let leakDepth = 0;
  for (let s = state; s && s.parent; s = s.parent) leakDepth++;
  return { tokens, invalid: tokens.filter((t) => t.scopes.some((s) => s.startsWith('invalid'))), leakDepth };
}

/** One line per non-blank token: `line:col "text" scope scope ...` */
export function formatTokens(tokens) {
  return tokens
    .filter((t) => t.text.trim())
    .map((t) => `${t.line}:${t.col} ${JSON.stringify(t.text)} ${t.scopes.join(' ')}`)
    .join('\n');
}
