import { readFile } from 'node:fs/promises';

const packageJson = JSON.parse(await readFile('package.json', 'utf8'));
const manifest = JSON.parse(
  await readFile('native/custom_components/virtual_carillon_native/manifest.json', 'utf8'),
);
const expected = process.argv[2] ?? manifest.version;
if (!/^\d+\.\d+\.\d+$/.test(expected)) {
  throw new Error(`Invalid stable version: ${expected}`);
}
if (packageJson.version !== expected || manifest.version !== expected) {
  throw new Error('Package and integration versions must match');
}
const changelog = await readFile('CHANGELOG.md', 'utf8');
const heading = expected === '1.0.0' ? '## v1' : `## ${expected}`;
if (!changelog.includes(heading)) {
  throw new Error('Add the release version to CHANGELOG.md');
}
console.log(`Release metadata matches ${expected}`);
