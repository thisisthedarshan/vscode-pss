# syntax-tools

Generator and regression checks for the PSS TextMate grammar, [`../syntaxes/pss.tmLanguage.json`](../syntaxes/pss.tmLanguage.json).
Not part of the packaged extension (excluded in `.vscodeignore`).

The JSON is generated: edit [`generate.py`](generate.py), then regenerate. `npm run check` fails if the JSON was edited by hand.

## Setup

```bash
cd syntax-tools
npm install
```

Needs Node 18+ and Python 3.

## Workflow

```bash
npm run generate        # generate.py -> ../syntaxes/pss.tmLanguage.json
npm run check           # all checks (also: `npm run syntax:check` from the extension root)
npm run update          # accept intended token changes: rewrite fixtures/*.tokens
```

`check.mjs` runs five checks:

1. **Generator**: the committed `pss.tmLanguage.json` and `pss.markdownHighlighting.json` equal `generate.py` output.
2. **Keywords**: all 118 reserved words of LRM Table 3 (4.4) get a scope.
3. **Fixtures**: each `fixtures/*.pss` tokenizes exactly as its `fixtures/*.tokens` snapshot, with no begin/end rule left open at end of file. When a change is intended, review the diff it prints, run `npm run update`, and commit the snapshot with the grammar.
4. **Markdown fences**: in `fixtures/markdown-fences.md`, ```` ```pss ````, ```` ```c ```` and ```` ```sv ```` blocks embed their language (through the injection, as VS Code applies it) and close.
5. **LRM corpus** (only if `.corpus/` exists): every numbered LRM example tokenizes with no rule left open and no `invalid.*` token.

Tokenization uses `vscode-textmate` with `vscode-oniguruma`, the engine VS Code uses. Embedded C, C++ and SystemVerilog grammars come from `tm-grammars`, so no editor install is needed.

## LRM example corpus

```bash
npm run corpus          # python3 extract-lrm-examples.py [KB_SECTIONS_DIR] [OUT_DIR]
```

This extracts the 355 numbered examples from the local PSS 3.1 knowledge base (default `../../pss-kb`, or set `PSS_KB`) into `.corpus/`. That folder is git-ignored because the examples are Accellera LRM content. A few examples are C or SV code, or picked up stray prose during extraction, so treat corpus results as a smoke test, not a spec.

## Debugging a rule

```bash
node tokenize.mjs --no-meta my.pss                  # scopes per token, like "Inspect Editor Tokens and Scopes"
node tokenize.mjs --grammar /tmp/try.json my.pss    # try a candidate grammar without replacing the real one
python3 generate.py /tmp/try.json                   # ...generated to a scratch path
node render-preview.mjs /tmp/preview.html fixtures/constructs.pss   # HTML preview (Shiki, Dark+ by default)
```

## Grammar notes

- **Target templates.** `exec <kind> C|DPI_C|CPP|SV = """..."""` and `target <lang> function ... = """..."""` embed `source.c` (C and DPI_C), `source.cpp` and `source.systemverilog`. `exec file "x.c|.cpp|.sv" = ...` picks the language from the file extension. Any other language name gets plain template highlighting.
  - The embedded body is a `while` region that ends on the line holding the closing `"""`. Unbalanced foreign braces (for example, a C `{` opened in one `{% if %}` branch) are therefore dropped there instead of leaking past the string.
  - The top-level `injections` entry keeps `{{…}}`, `{%…%}` and `{#…#}` highlighted inside C and SV comments, strings and blocks.
- **No name-based guesses.** Variable, parameter, field, enum-member and constant names get no scope. TextMate cannot look up what a name was declared as, and guesses such as "ALL_CAPS means constant" or "`_c` suffix means type" are only naming habits. Colouring for these comes from the language server's semantic tokens. Declarator names are still captured, through `NAME_CAP`, so other rules don't re-match them; only escaped identifiers keep a scope there. Annex C library constants (`LOW`, `READ`, `nullhandle`, …) are a fixed list and keep `support.constant`.
- **Declarations.** A declaration statement can only start at a statement boundary: line start, or after `;`, `{`, `}` or `{%`. The `declaration-statement` region starts there and runs to `;`, so the type in `my_t a, b;` is scoped and value lists such as `x = {a, b}` are not mistaken for declarations. It consumes `{…}`, `(…)` and `[…]` groups whole, so only its top-level commas separate declarators. It also ends at a line that doesn't continue the statement, so a missing `;` can't swallow the lines after it.
- **Doc comments.** `/** */`, `/*! */`, banner blocks (`/*****` on a line of its own), `///` and `//!` lines, and the member forms (`///<`, `/**<`) are Doxygen doc comments. Inside them:
  - Doxygen commands (`@cmd` or `\cmd`), `@param[in,out] name`, `@tparam`, `@b`/`@e`/`@c` words, `@ref`/`@see` targets and escapes are scoped.
  - The brief (an explicit `@brief` paragraph, or else the first sentence, as with `JAVADOC_AUTOBRIEF`) gets `strong.brief.pss`. Dark+/Light+ show `strong` as bold in the comment colour; restyle it with `editor.tokenColorCustomizations`.
  - Markdown uses the standard `markup.*` scopes (`markup.bold`, `markup.italic`, `markup.strikethrough`, `markup.inline.raw`, `markup.heading`, `markup.underline.link`), so themes render it as they render Markdown files.
  - Fenced code (```` ``` ````, `~~~`) and `@code ... @endcode` are highlighted as PSS, or C/C++/SV when the fence names that language. A `while` guard stops them at the closing fence or `*/`, as for target templates.
  - Parameter hints: `@default V`, `@range R`, `@min V` and `@max V` are recognised only inside a `@param`/`\param` paragraph: after it, in any order, on the same or following lines, until a blank line or the next section command. Elsewhere they stay plain text. Ranges can be `1-20`, `1..20`, `[1..20]`, `1:20`, `1 to 20` or `[1, 20]`.
- **Rule order matters** in `statements`: when two rules match at the same column, the one listed first wins.
