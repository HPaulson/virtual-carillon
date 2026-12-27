import { BUILTIN_HYMNS } from '../engine/src/library/hymns.js';

const counts = (field: 'seasons' | 'categories' | 'feasts' | 'saints') => {
  const result = new Map<string, number>();
  for (const hymn of BUILTIN_HYMNS) {
    for (const tag of hymn.liturgicalTags[field]) result.set(tag, (result.get(tag) ?? 0) + 1);
  }
  return [...result]
    .sort(([a], [b]) => a.localeCompare(b))
    .map(([tag, count]) => `| ${tag} | ${count} |`)
    .join('\n');
};
console.log(`# Repertoire coverage

Bundled hymn assets ${BUILTIN_HYMNS.length}. Counts reflect metadata tags and can overlap.
A tag does not establish score provenance or the completeness of a verse.

${(['seasons', 'categories', 'feasts', 'saints'] as const)
  .map(
    (field) =>
      `## ${field}\n\n| Tag | Assets |\n| --- | ---: |\n${counts(field) || '| None | 0 |'}`,
  )
  .join('\n\n')}
`);
