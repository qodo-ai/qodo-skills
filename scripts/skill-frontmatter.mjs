/** Shared canonical scalar-frontmatter parsing; no YAML execution or new dependency. */
export function parseSkillFrontmatter(text) {
  const match = text.replace(/\r\n/g, '\n').match(/^---\n([\s\S]*?)\n---/);
  if (!match) return null;
  const result = { metadata: {} };
  let section = '';
  for (const line of match[1].split('\n')) {
    const field = line.match(/^([a-z_-]+):(?:\s*(.*))?$/);
    if (field) {
      section = field[1];
      if (field[2]) result[field[1]] = field[2].replace(/^['"]|['"]$/g, '');
      continue;
    }
    const nested = line.match(/^  ([a-z_-]+):\s*(.+)\s*$/);
    if (section === 'metadata' && nested) {
      result.metadata[nested[1]] = nested[2].replace(/^['"]|['"]$/g, '');
    }
  }
  return result;
}

/**
 * Reads a one-line YAML scalar the way a host's YAML loader does. A plain scalar ends at ` #`
 * (a comment) and rejects `: `, so `value` can be shorter than the text or `error` set.
 */
export function readYamlScalar(raw) {
  const text = raw.trim();
  if (text.startsWith('"')) {
    try { return { value: JSON.parse(text) }; } catch { return { error: 'invalid double-quoted scalar' }; }
  }
  const single = text.match(/^'((?:[^']|'')*)'$/);
  if (single) return { value: single[1].replace(/''/g, "'") };
  if (/^[,[\]{}#&*!|>'"%@`]|^[-?:](\s|$)/.test(text)) return { error: 'plain scalar starts with a YAML indicator' };
  const value = text.split(/\s#/)[0].trimEnd();
  if (/:(\s|$)/.test(value)) return { error: 'plain scalar contains ": "' };
  return { value };
}
