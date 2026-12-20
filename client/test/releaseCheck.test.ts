// Copyright (c) 2026 Darshan(@thisisthedarshan)
// Licensed under the MIT License. See LICENSE file for details.

import * as assert from 'node:assert/strict';
import { test } from 'node:test';
import { isNewer, newerRelease, readRelease, RELEASES_API } from '../providers/releaseCheck.ts';

const github = (tag: string, extra: Record<string, unknown> = {}) => async (url: string) => {
	assert.equal(url, RELEASES_API);
	return { tag_name: tag, html_url: `https://github.com/thisisthedarshan/vscode-pss/releases/tag/${tag}`, ...extra };
};

test('versions: numeric parts in order, a leading v and suffixes ignored, nonsense never newer', () => {
	assert.ok(isNewer('v1.4.2', '1.4.1'));
	assert.ok(isNewer('1.10.0', '1.9.0'));
	assert.ok(!isNewer('v1.4.2', '1.4.2'));
	assert.ok(!isNewer('1.4.1', '1.4.2'));
	assert.ok(!isNewer('nightly', '1.0.0'));
});

test('release: a newer one is reported unless skipped; the same, an older, a pre-release or a failure is not', async () => {
	assert.deepEqual(await newerRelease('1.0.0', undefined, github('v1.4.2')), { version: '1.4.2', url: 'https://github.com/thisisthedarshan/vscode-pss/releases/tag/v1.4.2' });
	assert.equal(await newerRelease('1.0.0', '1.4.2', github('v1.4.2')), undefined, 'the user skipped it');
	assert.ok(await newerRelease('1.0.0', '1.4.1', github('v1.4.2')), 'a later release than the skipped one');
	assert.equal(await newerRelease('1.4.2', undefined, github('v1.4.2')), undefined);
	assert.equal(await newerRelease('2.0.0', undefined, github('v1.4.2')), undefined);
	assert.equal(await newerRelease('1.0.0', undefined, github('v9.0.0', { prerelease: true })), undefined);
	assert.equal(await newerRelease('1.0.0', undefined, async () => { throw new Error('offline'); }), undefined);
	assert.equal(readRelease({ tag_name: 'v2.0.0', html_url: 'https://example.com/' })?.url, 'https://github.com/thisisthedarshan/vscode-pss/releases/');
});
