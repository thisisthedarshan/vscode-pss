// Copyright (c) 2026 Darshan(@thisisthedarshan)
// Licensed under the MIT License. See LICENSE file for details.
import * as assert from 'node:assert/strict';
import { test } from 'node:test';
import { flipBit, parseLiteral } from '../providers/numberLiteral.ts';

test('parseLiteral: bases, prefixes, sizes, minus; anything else is not a literal', () => {
	assert.deepEqual(parseLiteral('0x1F'), { minus: '', prefix: '0x', digits: '1F', radix: 16, value: 31n });
	assert.deepEqual(parseLiteral("12'sh1_23"), { minus: '', prefix: "12'sh", digits: '1_23', radix: 16, size: 12, value: 0x123n });
	assert.deepEqual(parseLiteral('- 5'), { minus: '- ', prefix: '', digits: '5', radix: 10, value: 5n });
	assert.equal(parseLiteral('017')!.value, 15n);
	assert.equal(parseLiteral('0')!.value, 0n);
	assert.equal(parseLiteral("'b1010")!.value, 10n);
	for (const bad of ['', 'x', '0x', '5a', "0'h1", "'h", '1 2', 'foo()', '0b2', '08', '--5']) {
		assert.equal(parseLiteral(bad), undefined, bad);
	}
});

test('flipBit: the literal again in its own style, with one bit flipped', () => {
	assert.equal(flipBit('16', 4, 8), '0');
	assert.equal(flipBit('16', 0, 8), '17');
	assert.equal(flipBit('3', 0, 8), '2');
	assert.equal(flipBit('1_000', 0, 16), '1_001');
	assert.equal(flipBit('0x0F', 4, 8), '0x1F');
	assert.equal(flipBit('0xff', 7, 8), '0x7f');
	assert.equal(flipBit('0x00_FF', 8, 16), '0x01_FF');
	assert.equal(flipBit('0b0101', 1, 8), '0b0111');
	assert.equal(flipBit('017', 0, 8), '016');
	assert.equal(flipBit("12'h123", 11, 16), "12'h923");
	assert.equal(flipBit("8'sh80", 7, 8), "8'sh00");
	assert.equal(flipBit("'d10", 0, 8), "'d11");
	assert.equal(flipBit("16'b1010_1010", 0, 16), "16'b1010_1011");
	assert.equal(flipBit('0xDEAD_BEEF_CAFE', 63, 64), '0x8000_DEAD_BEEF_CAFE');
});

test('flipBit: a negative number is two\'s complement; its new bits are read back as signed', () => {
	assert.equal(flipBit('-5', 0, 8), '-6');
	assert.equal(flipBit('-5', 7, 8), '123');
	assert.equal(flipBit('- 5', 0, 8), '- 6');
	assert.equal(flipBit('-0x05', 1, 8), '-0x07');
	assert.equal(flipBit('-128', 7, 8), '0');
	assert.equal(flipBit('-1', 0, 8), '-2');
});

test('flipBit: bits that cannot change, and arguments that make no sense', () => {
	assert.equal(flipBit("12'h123", 12, 16), undefined); // past the size
	assert.equal(flipBit("4'hFF", 0, 8), undefined); // does not fit its size
	assert.equal(flipBit("-8'd5", 0, 8), undefined); // sized, with a minus
	assert.equal(flipBit('300', 0, 8), undefined); // wider than the width
	assert.equal(flipBit('-200', 0, 8), undefined);
	assert.equal(flipBit('5', 8, 8), undefined);
	assert.equal(flipBit('5', -1, 8), undefined);
	assert.equal(flipBit('5', 1.5, 8), undefined);
	assert.equal(flipBit('5', 0, 12), undefined); // not a width the hover shows
	assert.equal(flipBit('5', 0, 144), undefined); // past the widths that get links
	assert.equal(flipBit('a', 0, 8), undefined);
});

test('flipBit: a literal with an enormous size', () => {
	assert.equal(flipBit("99999999999'h1", 3, 128), "99999999999'h9");
	assert.equal(flipBit("500000000'h1", 3, 128), "500000000'h9");
	assert.equal(flipBit("128'h1", 3, 128), "128'h9");
});
