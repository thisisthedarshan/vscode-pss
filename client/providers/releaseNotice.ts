// Copyright (c) 2026 Darshan(@thisisthedarshan)
// Licensed under the MIT License. See LICENSE file for details.

import * as vscode from 'vscode';
import { newerRelease } from './releaseCheck';

const SKIPPED_KEY = 'pss.skippedRelease';

/** Once per start: tell the user about a newer release on GitHub, unless `PSS.checkForUpdates` is off. */
export async function noticeNewRelease(context: vscode.ExtensionContext): Promise<void> {
	if (!vscode.workspace.getConfiguration('PSS').get<boolean>('checkForUpdates', true)) { return; }
	const current = String(context.extension.packageJSON.version);
	const r = await newerRelease(current, context.globalState.get<string>(SKIPPED_KEY));
	if (!r) { return; }
	const open = 'Open Release';
	const skip = 'Skip This Version';
	const choice = await vscode.window.showInformationMessage(`PSS Language Support ${r.version} is available (you have ${current}).`, open, skip);
	if (choice === open) { await vscode.env.openExternal(vscode.Uri.parse(r.url)); }
	else if (choice === skip) { await context.globalState.update(SKIPPED_KEY, r.version); }
}
