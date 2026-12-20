// Copyright (c) 2026 Darshan(@thisisthedarshan)
// Licensed under the MIT License. See LICENSE file for details.

/*
 * PSS number literals, for flipping a bit of one from its hover: reading a
 * literal's text, and writing it again with a bit flipped in its own style.
 * No VS Code API here, so it can be tested on its own.
 */

type Radix = 2 | 8 | 10 | 16;

export interface Literal {
	/** The minus before the number (with any space after it), or ''. */
	minus: string;
	/** Everything before the digits: `0x`, `0b`, octal `0`, or `12'sh`. */
	prefix: string;
	digits: string;
	radix: Radix;
	/** The size of a sized literal (`12'h...`). */
	size?: number;
	/** The value of the digits, without the minus. */
	value: bigint;
}

const BASES: Record<string, Radix> = { b: 2, o: 8, d: 10, h: 16 };

/** A literal's text read, or undefined for text that is not a PSS number literal. */
export function parseLiteral(text: string): Literal | undefined {
	const sign = /^(-\s*)?([\s\S]*)$/.exec(text)!;
	const minus = sign[1] ?? '';
	const t = sign[2]!;
	let m: RegExpExecArray | null;
	let prefix: string;
	let digits: string;
	let radix: Radix;
	let size: number | undefined;
	// LRM Annex B: a size or plain decimal starts with 1-9; `0` and `0...` are octal
	if ((m = /^(?:([1-9][0-9_]*)\s*)?'[sS]?([bBoOdDhH])\s*/.exec(t))) {
		prefix = m[0];
		digits = t.slice(prefix.length);
		radix = BASES[m[2]!.toLowerCase()]!;
		if (m[1] !== undefined) {
			size = Number(m[1].replace(/_/g, ''));
		}
	} else if ((m = /^0[xX]/.exec(t)) || (m = /^0[bB]/.exec(t))) {
		prefix = m[0];
		digits = t.slice(2);
		radix = /[xX]/.test(prefix) ? 16 : 2;
	} else if (/^0[0-7_]+$/.test(t)) {
		prefix = '0';
		digits = t.slice(1);
		radix = 8;
	} else {
		prefix = '';
		digits = t;
		radix = 10;
	}
	const valid = { 2: /^[01][01_]*$/, 8: /^[0-7][0-7_]*$/, 10: prefix ? /^[0-9][0-9_]*$/ : /^(?:[1-9][0-9_]*|0)$/, 16: /^[0-9a-fA-F][0-9a-fA-F_]*$/ }[radix];
	if (!valid.test(digits) || (size !== undefined && !(size > 0))) {
		return undefined;
	}
	const plain = digits.replace(/_/g, '');
	const value = radix === 10 ? BigInt(plain) : BigInt({ 2: '0b', 8: '0o', 16: '0x' }[radix] + plain);
	return { minus, prefix, digits, radix, ...(size !== undefined ? { size } : {}), value };
}

function group(digits: string, size: number): string {
	const out: string[] = [];
	for (let i = digits.length; i > 0; i -= size) {
		out.unshift(digits.slice(Math.max(0, i - size), i));
	}
	return out.join('_');
}

/**
 * The digits of a non-negative value in the literal's style: its base, its
 * hex case, at least as many digits (but decimal), and underscores every as
 * many digits as its last group.
 */
export function digitsLike(lit: Literal, value: bigint): string {
	const plain = lit.digits.replace(/_/g, '');
	let d = value.toString(lit.radix);
	if (lit.radix === 16 && !/[a-f]/.test(plain)) {
		d = d.toUpperCase();
	}
	if (lit.radix !== 10) {
		d = d.padStart(plain.length, '0');
	}
	const us = lit.digits.lastIndexOf('_');
	if (us >= 0 && us < lit.digits.length - 1) {
		d = group(d, lit.digits.length - us - 1);
	}
	return d;
}

/** The widths a number hover shows: 8, 16, 32, 64, then steps of 16, up to the 128 that get links. */
function isWidth(w: number): boolean {
	return [8, 16, 32, 64].includes(w) || (w > 64 && w <= 128 && w % 16 === 0);
}

/**
 * The literal `text` with bit `bit` flipped, as the hover shows it at `width`
 * bits. A negative number (`-5`) is shown in two's complement, so its new bits
 * are read back as a signed number: the minus stays or goes. A sized literal
 * changes only within its size. Undefined when the bit cannot be flipped.
 */
export function flipBit(text: string, bit: number, width: number): string | undefined {
	const lit = parseLiteral(text);
	if (!lit || !isWidth(width) || !Number.isInteger(bit) || bit < 0 || bit >= width) {
		return undefined;
	}
	const one = 1n << BigInt(bit);
	if (lit.size !== undefined) {
		const mask = (1n << BigInt(lit.size)) - 1n;
		// not with a minus, not past its size, and not when it does not fit its size
		if (lit.minus || bit >= lit.size || lit.value > mask) {
			return undefined;
		}
		return lit.prefix + digitsLike(lit, lit.value ^ one);
	}
	if (!lit.minus) {
		if (lit.value >> BigInt(width) !== 0n) {
			return undefined;
		}
		return lit.prefix + digitsLike(lit, lit.value ^ one);
	}
	const top = 1n << BigInt(width - 1);
	if (lit.value > top) {
		return undefined;
	}
	const bits = (top * 2n - lit.value) & (top * 2n - 1n);
	const next = bits ^ one;
	const v = next & top ? next - top * 2n : next;
	return (v < 0n ? lit.minus : '') + lit.prefix + digitsLike(lit, v < 0n ? -v : v);
}
