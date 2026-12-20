// Copyright (c) 2026 Darshan(@thisisthedarshan)
// Licensed under the MIT License. See LICENSE file for details.

/*
 * The new-release check, without VS Code: ask GitHub for the latest release
 * of this extension and say whether it is newer than the installed one.
 * Nothing about the user or the workspace is sent; any failure is silent.
 */

export const RELEASES_API = 'https://api.github.com/repos/thisisthedarshan/vscode-pss/releases/latest';
export const RELEASES_PAGE = 'https://github.com/thisisthedarshan/vscode-pss/releases/';

export interface Release {
	version: string;
	url: string;
}

/** `1.2.3` (with an optional `v`, and anything after a `-` or `+` ignored) as numbers. */
function parts(v: string): number[] | undefined {
	const m = /^v?(\d+)(?:\.(\d+))?(?:\.(\d+))?(?:[-+].*)?$/.exec(v.trim());
	return m ? [m[1], m[2], m[3]].map((x) => Number(x ?? 0)) : undefined;
}

/** Whether release `latest` is newer than `current`; false when either is not a version. */
export function isNewer(latest: string, current: string): boolean {
	const a = parts(latest);
	const b = parts(current);
	if (!a || !b) { return false; }
	for (let i = 0; i < 3; i++) {
		if (a[i] !== b[i]) { return a[i]! > b[i]!; }
	}
	return false;
}

/** GitHub's answer for the latest release, checked: a version tag and a page of this project's releases. */
export function readRelease(body: unknown): Release | undefined {
	if (typeof body !== 'object' || body === null) { return undefined; }
	const { tag_name: tag, html_url: url, draft, prerelease } = body as Record<string, unknown>;
	if (typeof tag !== 'string' || !parts(tag) || draft === true || prerelease === true) { return undefined; }
	const page = typeof url === 'string' && url.startsWith(RELEASES_PAGE) ? url : RELEASES_PAGE;
	return { version: tag.replace(/^v/, ''), url: page };
}

export type FetchJson = (url: string) => Promise<unknown>;

const fetchJson: FetchJson = async (url) => {
	const res = await fetch(url, {
		headers: { Accept: 'application/vnd.github+json', 'User-Agent': 'vscode-pss' },
		signal: AbortSignal.timeout(5000),
	});
	if (!res.ok) { throw new Error(`HTTP ${res.status}`); }
	return res.json();
};

/** The latest release when it is newer than `current` and not the one the user skipped, else undefined. */
export async function newerRelease(current: string, skipped?: string, get: FetchJson = fetchJson): Promise<Release | undefined> {
	try {
		const r = readRelease(await get(RELEASES_API));
		return r && isNewer(r.version, current) && r.version !== skipped ? r : undefined;
	} catch {
		return undefined;
	}
}
