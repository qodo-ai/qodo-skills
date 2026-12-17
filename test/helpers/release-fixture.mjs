import { cpSync, mkdirSync, readdirSync } from 'node:fs';
import { join, toNamespacedPath } from 'node:path';

// The evidence tests read thousands of review transcripts from the real checkout.
// Release fixtures never consume them, but would copy, commit and clone them per case.
export function copyReleaseFixture(source, destination, omit = []) {
  // Never pass the checkout's Git directory to cpSync. On Windows, Node 20
  // can pass namespaced paths to its filter instead of the original paths.
  mkdirSync(destination, { recursive: true });
  const evidence = toNamespacedPath(join(source, 'test', 'fixtures', 'qodo-review-behavior'));
  for (const name of readdirSync(source)) {
    if (name === '.git' || name === 'node_modules' || omit.includes(name)) continue;
    cpSync(join(source, name), join(destination, name), {
      recursive: true,
      filter: (path) => toNamespacedPath(path) !== evidence,
    });
  }
}
