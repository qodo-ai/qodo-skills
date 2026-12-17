import { cpSync } from 'node:fs';
import { join } from 'node:path';

// The evidence tests read thousands of review transcripts from the real checkout.
// Release fixtures never consume them, but would copy, commit and clone them per case.
export function copyReleaseFixture(source, destination, omit = []) {
  const excluded = new Set([
    '.git', 'node_modules', 'test/fixtures/qodo-review-behavior', ...omit,
  ].map((path) => join(source, path)));
  cpSync(source, destination, { recursive: true, filter: (path) => !excluded.has(path) });
}
