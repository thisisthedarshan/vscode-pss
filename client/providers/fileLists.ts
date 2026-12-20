// Copyright (c) 2026 Darshan(@thisisthedarshan)
// Licensed under the MIT License. See LICENSE file for details.

/*
 * Choosing the primary file list. When the workspace has more than one file
 * list (`.f`, `.psf`) that no other list includes, a status bar item shows
 * the one the language server treats as the project, and picking another
 * one writes it to the workspace's PSS.primaryFileList setting, which the
 * server follows. "All file lists" clears the setting.
 */

import * as path from 'path';
import * as vscode from 'vscode';
import type { LanguageClient } from 'vscode-languageclient/node';

export const SELECT_FILE_LIST_COMMAND = 'pss.selectFileList';

interface FileLists {
	lists: string[];
	primary?: string;
}

const isFileLists = (v: unknown): v is FileLists => !!v && typeof v === 'object'
	&& Array.isArray((v as FileLists).lists) && (v as FileLists).lists.every((l) => typeof l === 'string')
	&& ((v as FileLists).primary === undefined || typeof (v as FileLists).primary === 'string');

/** A list's path as the user knows it: relative to the workspace folder holding it. */
function label(list: string): string {
	const folder = vscode.workspace.getWorkspaceFolder(vscode.Uri.file(list));
	return folder ? path.relative(folder.uri.fsPath, list) : list;
}

export function registerFileListPicker(context: vscode.ExtensionContext, client: LanguageClient): void {
	let current: FileLists = { lists: [] };
	const item = vscode.window.createStatusBarItem('pss.fileList', vscode.StatusBarAlignment.Right, 100);
	item.name = 'PSS File List';
	item.command = SELECT_FILE_LIST_COMMAND;

	const refresh = (): void => {
		const pss = vscode.window.activeTextEditor?.document.languageId === 'pss';
		if (current.lists.length < 2 || !pss) {
			item.hide();
			return;
		}
		item.text = `$(list-tree) ${current.primary ? path.basename(current.primary) : 'All file lists'}`;
		item.tooltip = current.primary
			? `PSS project: ${label(current.primary)} and the lists it includes. Click to switch.`
			: `PSS project: every file list (${current.lists.length}). Click to choose one.`;
		item.show();
	};
	const update = (v: unknown): void => {
		if (!isFileLists(v)) return;
		current = v;
		refresh();
	};

	context.subscriptions.push(
		item,
		vscode.window.onDidChangeActiveTextEditor(refresh),
		vscode.commands.registerCommand(SELECT_FILE_LIST_COMMAND, async () => {
			const all = { label: '$(files) All file lists', description: current.primary ? '' : 'current', list: undefined as string | undefined };
			const picks = [all, ...current.lists.map((l) => ({ label: label(l), description: l === current.primary ? 'current' : '', list: l as string | undefined }))];
			const pick = await vscode.window.showQuickPick(picks, { placeHolder: 'File list to use as the PSS project' });
			if (!pick) return;
			const folder = pick.list ? vscode.workspace.getWorkspaceFolder(vscode.Uri.file(pick.list)) : undefined;
			// The server resolves a relative path against the first workspace folder.
			const first = vscode.workspace.workspaceFolders?.[0];
			const value = pick.list === undefined ? undefined : folder && first && folder.uri.fsPath === first.uri.fsPath ? path.relative(first.uri.fsPath, pick.list) : pick.list;
			await vscode.workspace.getConfiguration('PSS').update('primaryFileList', value, vscode.ConfigurationTarget.Workspace);
		}),
		client.onNotification('pss/fileLists', update),
	);
	void client.sendRequest('pss/fileLists').then(update, () => undefined);
}
