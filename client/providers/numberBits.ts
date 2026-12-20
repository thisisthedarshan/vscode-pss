// Copyright (c) 2026 Darshan(@thisisthedarshan)
// Licensed under the MIT License. See LICENSE file for details.

/*
 * Flipping a bit of a number from its hover. The language server puts a
 * link on each bit of a number literal's binary representation; the link runs
 * `pss.number.flipBit` with the document, the literal's range, its text and
 * the new text. The command checks the edit before it applies it:
 *  - the token must be the one this window gave the server, so a command
 *    link written anywhere else (a doc comment, say) does nothing;
 *  - the document must be an open PSS document, and the range must still
 *    hold exactly the old text;
 *  - the old and the new text must both be number literals.
 * Then it replaces the literal and shows the hover again.
 */

import { randomBytes } from 'crypto';
import * as vscode from 'vscode';

export const FLIP_BIT_COMMAND = 'pss.number.flipBit';

/** A secret for this window's server: links without it are refused. */
export const flipBitToken: string = randomBytes(24).toString('hex');

interface Pos {
	line: number;
	character: number;
}

interface BitEdit {
	uri: string;
	range: { start: Pos; end: Pos };
	old: string;
	text: string;
	token: string;
}

/** A PSS number literal, with a minus (and spaces) before it. */
const NUMBER = /^(?:-\s*)?(?:0[xX][0-9a-fA-F_]+|0[bB][01_]+|[0-9][0-9_]*|(?:[0-9][0-9_]*)?\s*'[sS]?(?:[bB]\s*[01_]+|[oO]\s*[0-7_]+|[dD]\s*[0-9_]+|[hH]\s*[0-9a-fA-F_]+))$/;

function isPos(p: unknown): p is Pos {
	const o = p as Pos | undefined;
	return typeof o === 'object' && o !== null && Number.isInteger(o.line) && Number.isInteger(o.character) && o.line >= 0 && o.character >= 0;
}

function isBitEdit(a: unknown): a is BitEdit {
	const o = a as BitEdit | undefined;
	return typeof o === 'object' && o !== null
		&& typeof o.uri === 'string' && typeof o.old === 'string' && typeof o.text === 'string' && typeof o.token === 'string'
		&& typeof o.range === 'object' && o.range !== null && isPos(o.range.start) && isPos(o.range.end);
}

/** Whether an edit may be applied: the token matches and both texts are number literals that differ. */
export function acceptable(a: unknown): a is BitEdit {
	return isBitEdit(a) && a.token === flipBitToken && a.old !== a.text && a.text.length <= 256 && NUMBER.test(a.old) && NUMBER.test(a.text);
}

async function flipBit(arg: unknown): Promise<void> {
	if (!acceptable(arg)) {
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
	edit.replace(doc.uri, range, arg.text);
	if (!(await vscode.workspace.applyEdit(edit))) {
		return;
	}
	// show the hover again on the new number, with the cursor in its last digit
	const editor = vscode.window.visibleTextEditors.find((e) => e.document === doc);
	if (editor) {
		const at = range.start.translate(0, Math.max(0, arg.text.length - 1));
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
