// Copyright (c) 2026 Darshan(@thisisthedarshan)
// Licensed under the MIT License. See LICENSE file for details.

/*
 * Flipping a bit of a number from its hover. The language server renders
 * the hover and puts a link on each bit of the binary representation; the
 * link runs `pss.number.flipBit` with the document, the literal's range and
 * text (with its minus, when the minus is a sign: `v += -5` but not `a-5`),
 * the bit and the width the hover shows. The extension works out the new
 * text itself (numberLiteral.ts), after checking that:
 *  - the token is the one this window gave the server, so a command link
 *    written anywhere else (a doc comment, say) does nothing;
 *  - the document is an open PSS document, and the range still holds
 *    exactly that text;
 *  - the text is a number literal, and the bit one it can flip.
 * Then it replaces the literal and shows the hover again; the language
 * server reads the edit like any other.
 */

import { randomBytes } from 'crypto';
import * as vscode from 'vscode';
import { flipBit as flipped } from './numberLiteral';

export const FLIP_BIT_COMMAND = 'pss.number.flipBit';

/** A secret for this window's server: links without it are refused. */
export const flipBitToken: string = randomBytes(24).toString('hex');

interface Pos {
	line: number;
	character: number;
}

interface BitFlip {
	uri: string;
	range: { start: Pos; end: Pos };
	old: string;
	bit: number;
	width: number;
	token: string;
}

function isPos(p: unknown): p is Pos {
	const o = p as Pos | undefined;
	return typeof o === 'object' && o !== null && Number.isInteger(o.line) && Number.isInteger(o.character) && o.line >= 0 && o.character >= 0;
}

function isBitFlip(a: unknown): a is BitFlip {
	const o = a as BitFlip | undefined;
	return typeof o === 'object' && o !== null
		&& typeof o.uri === 'string' && typeof o.old === 'string' && typeof o.token === 'string'
		&& typeof o.bit === 'number' && typeof o.width === 'number'
		&& typeof o.range === 'object' && o.range !== null && isPos(o.range.start) && isPos(o.range.end);
}

async function flipBit(arg: unknown): Promise<void> {
	if (!isBitFlip(arg) || arg.token !== flipBitToken || arg.old.length > 256) {
		return;
	}
	const text = flipped(arg.old, arg.bit, arg.width);
	if (text === undefined) {
		return;
	}
	const doc = vscode.workspace.textDocuments.find((d) => d.uri.toString() === arg.uri);
	if (!doc || doc.languageId !== 'pss') {
		return;
	}
	const range = new vscode.Range(arg.range.start.line, arg.range.start.character, arg.range.end.line, arg.range.end.character);
	if (!range.isSingleLine || !doc.validateRange(range).isEqual(range) || doc.getText(range) !== arg.old) {
		vscode.window.setStatusBarMessage('PSS: the number has changed since the hover; hover it again.', 4000);
		return;
	}
	const edit = new vscode.WorkspaceEdit();
	edit.replace(doc.uri, range, text);
	if (!(await vscode.workspace.applyEdit(edit))) {
		return;
	}
	// show the hover again on the new number, with the cursor in its last digit
	const editor = vscode.window.visibleTextEditors.find((e) => e.document === doc);
	if (editor) {
		const at = range.start.translate(0, Math.max(0, text.length - 1));
		await vscode.window.showTextDocument(doc, { viewColumn: editor.viewColumn, selection: new vscode.Range(at, at) });
		// "Show or Focus Hover" only focuses a hover that is open, old text and all:
		// close it, then show it without focus, which asks for the hover again
		try {
			await vscode.commands.executeCommand('editor.action.hideHover');
		} catch {
			// older VS Code: no such command; noAutoFocus below still asks again
		}
		await vscode.commands.executeCommand('editor.action.showHover', { focus: 'noAutoFocus' });
	}
}

export function registerNumberBits(context: vscode.ExtensionContext): void {
	context.subscriptions.push(vscode.commands.registerCommand(FLIP_BIT_COMMAND, flipBit));
}
