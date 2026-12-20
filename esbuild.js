const esbuild = require('esbuild');
const fs = require('fs');
const path = require('path');

const production = process.argv.includes('--production');
const watch = process.argv.includes('--watch');

async function main() {
  const ctx = await esbuild.context({
    /* The client and the language server (the `server` submodule) are each bundled into one file, so the
       extension ships no node_modules. The server also needs its two WebAssembly files next to it. */
    entryPoints: { "extension": 'client/extension.ts', "pss-langserver": 'server/src/pss-langserver.ts' },
    bundle: true,
    format: 'cjs',
    minify: production,
    sourcemap: !production,
    sourcesContent: false,
    platform: 'node',
    outdir: 'dist/',
    outbase: './',
    external: ['vscode'],
    /* web-tree-sitter's ES module build needs import.meta.url, which a CommonJS bundle does not have: use its
       CommonJS build, which finds web-tree-sitter.wasm in the bundle's folder (__dirname) */
    alias: { 'web-tree-sitter': './server/node_modules/web-tree-sitter/web-tree-sitter.cjs' },
    logLevel: 'warning',
    plugins: [
      copyWasmPlugin,
      /* add to the end of plugins array */
      esbuildProblemMatcherPlugin
    ]
  });
  if (watch) {
    await ctx.watch();
  } else {
    await ctx.rebuild();
    await ctx.dispose();
  }
}

/* web-tree-sitter loads its runtime from the bundle's folder, and the server looks for the PSS grammar there */
const WASM_FILES = [
  ['server/node_modules/web-tree-sitter/web-tree-sitter.wasm', 'run "npm run build-server"'],
  ['server/src/grammar/treesitter/tree-sitter-pss.wasm', 'run "npm run build-server"'],
];

/**
 * @type {import('esbuild').Plugin}
 */
const copyWasmPlugin = {
  name: 'copy-wasm',

  setup(build) {
    build.onEnd(result => {
      if (result.errors.length) return;
      for (const [from, hint] of WASM_FILES) {
        if (!fs.existsSync(from)) {
          console.error(`✘ [ERROR] ${from} is missing: ${hint}`);
          process.exitCode = 1;
          continue;
        }
        fs.copyFileSync(from, path.join('dist', path.basename(from)));
      }
    });
  }
};

/**
 * @type {import('esbuild').Plugin}
 */
const esbuildProblemMatcherPlugin = {
  name: 'esbuild-problem-matcher',

  setup(build) {
    build.onStart(() => {
      console.log('[watch] build started');
    });
    build.onEnd(result => {
      result.errors.forEach(({ text, location }) => {
        console.error(`✘ [ERROR] ${text}`);
        if (location == null) return;
        console.error(`    ${location.file}:${location.line}:${location.column}:`);
      });
      console.log('[watch] build finished');
    });
  }
};

main().catch(e => {
  console.error(e);
  process.exit(1);
});
