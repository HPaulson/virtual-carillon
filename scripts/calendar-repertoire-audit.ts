import { readFileSync } from 'node:fs';
import { gunzipSync } from 'node:zlib';
import { BUILTIN_HYMNS } from '../engine/src/library/hymns.js';
import { dayFromHomeAssistant } from '../engine/src/liturgical/litcal.js';

const input = process.argv[2];
if (!input) {
  console.error(
    'Usage: node --import tsx scripts/calendar-repertoire-audit.ts <calendar.json[.gz]>',
  );
  process.exit(1);
}
const bytes = readFileSync(input);
const raw = JSON.parse((input.endsWith('.gz') ? gunzipSync(bytes) : bytes).toString()) as unknown;
interface FixtureEvent {
  date: string;
  event_key: string;
  name: string;
  grade: number;
  grade_lcl?: string;
  liturgical_season: string;
  common?: string[];
  is_vigil_mass?: boolean;
}
const year = Number(process.argv[3] ?? input.match(/(?:19|20)\d{2}/)?.[0]);
if (!Number.isInteger(year)) throw new Error('Pass the civil year as the second argument');
const events = (raw as { litcal?: FixtureEvent[] }).litcal;
if (!Array.isArray(events)) throw new Error('Expected a LitCal response with litcal events');
// Mirror the HA calendar's daytime precedence and exclude vigil Masses.
const priority: Record<number, number> = { 7: 8, 6: 7, 5: 6, 4: 5, 3: 4, 2: 3, 0: 2, 1: 1 };
const grouped = new Map<string, FixtureEvent[]>();
for (const event of events) {
  const date = event.date.slice(0, 10);
  if (event.is_vigil_mass || !date.startsWith(`${year}-`)) continue;
  grouped.set(date, [...(grouped.get(date) ?? []), event]);
}
const days = [...grouped]
  .sort(([a], [b]) => a.localeCompare(b))
  .flatMap(([date, entries]) => {
    entries.sort((a, b) => (priority[b.grade] ?? 0) - (priority[a.grade] ?? 0));
    const convert = (event: FixtureEvent) => ({
      event_key: event.event_key,
      name: event.name,
      grade: event.grade,
      grade_label: event.grade_lcl,
      season: event.liturgical_season,
      common: event.common,
    });
    const day = dayFromHomeAssistant({
      date,
      ...convert(entries[0]),
      other_events: entries.slice(1).map(convert),
    });
    return day ? [day] : [];
  });
if (!days.length) throw new Error('No calendar days found');
const intersects = (a: string[], b: string[]) => a.some((value) => b.includes(value));
const rows = days.flatMap((day) => {
  const event = day.primaryCelebration;
  if (!event) return [];
  const tags = event.liturgicalTags;
  const level = BUILTIN_HYMNS.some((h) => intersects(h.liturgicalTags.feasts, tags.feasts))
    ? 'feast'
    : BUILTIN_HYMNS.some((h) => intersects(h.liturgicalTags.saints, tags.saints))
      ? 'saint'
      : BUILTIN_HYMNS.some((h) =>
            intersects(
              h.liturgicalTags.categories,
              tags.categories.filter((c) => c !== 'general'),
            ),
          )
        ? 'category'
        : BUILTIN_HYMNS.some((h) => intersects(h.liturgicalTags.seasons, tags.seasons))
          ? 'season'
          : 'general';
  return [
    { date: day.date, key: event.key ?? event.name, name: event.name, level, saints: tags.saints },
  ];
});
const counts = (level: string) => rows.filter((row) => row.level === level).length;
const missingSaints = new Map<string, string>();
for (const row of rows) {
  if (row.saints.length && row.level !== 'saint' && row.level !== 'feast')
    missingSaints.set(row.key, row.name);
}
console.log(`# Calendar repertoire audit

Input: ${input.split('/').pop()}. Primary celebrations evaluated using the engine's
daytime precedence rules. Vigil Masses and dates outside the civil year are excluded.
This measures available metadata matches, not musical
quality or guaranteed selection. A category match is thematic only.

| Best available match | Days |
| --- | ---: |
| Exact feast | ${counts('feast')} |
| Exact saint | ${counts('saint')} |
| Category | ${counts('category')} |
| Season | ${counts('season')} |
| General fallback | ${counts('general')} |

Evaluated ${rows.length} days. Exact feast or saint coverage ${((100 * (counts('feast') + counts('saint'))) / rows.length).toFixed(1)}%.

## Named celebrations without an exact match

| Event key | Celebration |
| --- | --- |
${
  [...missingSaints]
    .sort(([a], [b]) => a.localeCompare(b))
    .map(([key, name]) => `| ${key} | ${name.replaceAll('|', '/')} |`)
    .join('\n') || '| None | None |'
}
`);
