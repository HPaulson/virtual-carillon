import { execFileSync } from 'node:child_process';
import { mkdtempSync, rmSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';

const directory = mkdtempSync(join(tmpdir(), 'carillon-check-'));
try {
  execFileSync('node', ['scripts/check-release.mjs'], { stdio: 'inherit' });
  execFileSync('python3', ['-m', 'unittest', 'discover', '-s', 'native/tests', '-v'], {
    stdio: 'inherit',
  });
  const archive = join(directory, 'virtual_carillon.zip');
  execFileSync('python3', ['scripts/build-native-release.py', archive], { stdio: 'inherit' });
  execFileSync('python3', ['-m', 'zipfile', '-t', archive], { stdio: 'inherit' });
} finally {
  rmSync(directory, { recursive: true, force: true });
}
