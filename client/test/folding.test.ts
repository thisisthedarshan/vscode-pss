// Copyright (c) 2026 Darshan(@thisisthedarshan)
// Licensed under the MIT License. See LICENSE file for details.
import * as assert from 'node:assert/strict';
import { test } from 'node:test';
import { foldingRanges } from '../providers/folding.ts';

const pairs = (text: string) => foldingRanges(text).map((f) => `${f.start}-${f.end}${f.comment ? 'c' : ''}`);

test('indentation: a comment heading indented lines folds them, blank lines inside but not at the end', () => {
	const text = [
		'///////// The following are variable declarations', // 0
		'  int a = 10;',
		'  bit fold = 0;',
		'',
		'  struct my_s;',
		'// End of variable declaration', // 5
		'',
		'/// Start of constraint',
		' constraint my_rand_var <10;',
		'// Start of exec init',
		'  exec init {', // 10
		'    my_var = 10;',
		'  }',
		'',
	].join('\n');
	assert.deepEqual(pairs(text), ['0-4', '7-8', '9-12', '10-11']);
});

test('braces and triple quotes fold whatever the indentation; the closing line stays visible', () => {
	const text = [
		'component c {', // 0
		'exec body C = """',
		'int x = 0; { /* not a brace */',
		'printf("}");',
		'""";',
		'function void f() { if (a) {', // 5
		'b();',
		'}}',
		'}',
	].join('\n');
	assert.deepEqual(pairs(text), ['0-7', '1-3', '5-6']);
});

test('braces in strings and comments do not count; block comments fold as comments', () => {
	const text = [
		'/**', // 0
		' * Doc {',
		' */',
		'struct s { string t = "{"; // }',
		'  int a;',
		'}', // 5
		'struct u { }',
	].join('\n');
	assert.deepEqual(pairs(text), ['0-2c', '3-4']);
});

test('tabs count to the tab size', () => {
	assert.deepEqual(foldingRanges('a\n\tb\n    c\nd', 4).map((f) => [f.start, f.end]), [[0, 2]]);
	assert.deepEqual(foldingRanges('a\n\tb\n        c\nd', 4).map((f) => [f.start, f.end]), [[0, 2], [1, 2]]);
});

test('indentation folds of a long file: as many as there are lines, in linear time', () => {
	const n = 200000;
	const t = performance.now();
	const folds = foldingRanges(Array.from({ length: n }, (_, i) => ' '.repeat(i % 200) + 'a').join('\n'));
	assert.ok(performance.now() - t < 2000);
	assert.equal(folds.length, n - n / 200);
	assert.deepEqual([folds[0], folds[1]], [{ start: 0, end: 199 }, { start: 1, end: 199 }]);
	// ever deeper
	const t2 = performance.now();
	foldingRanges('\t'.repeat(1) + Array.from({ length: 4000 }, (_, i) => ' '.repeat(i) + 'a').join('\n'));
	assert.ok(performance.now() - t2 < 2000);
});
