// Copyright (c) 2026 Darshan(@thisisthedarshan)
// Licensed under the MIT License. See LICENSE file for details.
import * as assert from 'node:assert/strict';
import { test } from 'node:test';
import { formatFileHeader } from '../providers/headerFormatter.ts';

test('`$` in a header, or in the author, is text', () => {
	const src = "/**\n * @file a.pss\n * costs $' or $& or $` or $1\n */\ncomponent c {}\n";
	const out = formatFileHeader(src, 'a.pss', 'D', 'D', "$'me$&");
	assert.equal(out, "/**\n * @file a.pss\n * costs $' or $& or $` or $1\n * @date D\n * @author $'me$&\n * Last Modified on: D\n */\ncomponent c {}\n");
});

test('a header with a long run of spaces is read in linear time', () => {
	const t = performance.now();
	formatFileHeader(`/** a${' '.repeat(100000)}b */\n`, 'a.pss', 'D', 'D', 'me');
	assert.ok(performance.now() - t < 1000);
});
