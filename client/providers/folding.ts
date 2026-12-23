// Copyright (c) 2026 Darshan(@thisisthedarshan)
// Licensed under the MIT License. See LICENSE file for details.

/*
 * Folding ranges for PSS: `{ }` blocks, triple-quoted strings, block
 * comments, and indentation (a line folds the more indented lines after it,
 * so a comment heading a group of indented declarations folds them). VS Code
 * drops its own indentation folding once a provider is registered, so it is
 * computed here too. No VS Code API here, so it can be tested on its own.
 */

export interface Fold {
	/** Zero-based lines: the line that stays visible, and the last line hidden. */
	start: number;
	end: number;
	comment?: true;
}

export function foldingRanges(text: string, tabSize = 4): Fold[] {
	const folds: Fold[] = [];
	const braces: number[] = [];
	let line = 0;
	for (let i = 0; i < text.length; i++) {
		const c = text[i];
		if (c === '\n') {
			line++;
		} else if (c === '/' && text[i + 1] === '/') {
			while (i + 1 < text.length && text[i + 1] !== '\n') {
				i++;
			}
		} else if (c === '/' && text[i + 1] === '*') {
			const from = line;
			i += 2;
			while (i < text.length && !(text[i] === '*' && text[i + 1] === '/')) {
				if (text[i] === '\n') {
					line++;
				}
				i++;
			}
			i++;
			if (line > from) {
				folds.push({ start: from, end: line, comment: true });
			}
		} else if (c === '"' && text.startsWith('"""', i)) {
			const from = line;
			i += 3;
			while (i < text.length && !text.startsWith('"""', i)) {
				if (text[i] === '\\') {
					i++;
				}
				if (text[i] === '\n') {
					line++;
				}
				i++;
			}
			i += 2;
			// the closing `"""` stays visible
			if (line - 1 > from) {
				folds.push({ start: from, end: line - 1 });
			}
		} else if (c === '"') {
			while (++i < text.length && text[i] !== '"' && text[i] !== '\n') {
				if (text[i] === '\\') {
					i++;
				}
			}
			if (text[i] === '\n') {
				line++;
			}
		} else if (c === '{') {
			braces.push(line);
		} else if (c === '}') {
			const from = braces.pop();
			// the closing `}` stays visible
			if (from !== undefined && line - 1 > from) {
				folds.push({ start: from, end: line - 1 });
			}
		}
	}
	// one range a line: the longest
	const best = new Map<number, Fold>();
	for (const f of folds.concat(indentFolds(text, tabSize))) {
		const b = best.get(f.start);
		if (!b || f.end > b.end) {
			best.set(f.start, f);
		}
	}
	return [...best.values()].sort((a, b) => a.start - b.start);
}

/** A line folds the lines after it that are more indented (blank lines inside, not at the end). */
function indentFolds(text: string, tabSize: number): Fold[] {
	const indents = text.split('\n').map((l) => {
		const m = /^[ \t]*/.exec(l)![0];
		if (m.length === l.replace(/\r$/, '').length) {
			return -1; // blank
		}
		let w = 0;
		for (const ch of m) {
			w = ch === '\t' ? w + tabSize - (w % tabSize) : w + 1;
		}
		return w;
	});
	const folds: Fold[] = [];
	// the lines whose fold is still open, ever more indented, and the last line that is not blank
	const open: number[] = [];
	let last = -1;
	const closeDownTo = (indent: number): void => {
		while (open.length && indents[open[open.length - 1]] >= indent) {
			const start = open.pop()!;
			if (last > start) {
				folds.push({ start, end: last });
			}
		}
	};
	indents.forEach((indent, i) => {
		if (indent < 0) {
			return;
		}
		closeDownTo(indent);
		open.push(i);
		last = i;
	});
	closeDownTo(0);
	return folds;
}
