import { arrangeForCarillon, type CarillonArrangement, type CarillonEvent } from './arranger.js';
import type { ArrangementStyle, Score } from './types.js';

export const PERFORMANCE_VERSION = 'strophic-v2';
export const MAX_HYMN_PASSES = 10;

/** Arrange each complete pass independently, preserving the source melody and phrase plan. */
export function arrangePerformance(score: Score, verses = 1): CarillonArrangement {
  if (!Number.isInteger(verses) || verses < 1 || verses > MAX_HYMN_PASSES)
    throw new RangeError('Verses must be an integer from 1 to 10');
  if (verses === 1) return arrangeForCarillon(score);
  const styles: ArrangementStyle[] = ['chorale', 'flowing', 'solemn', 'grand'];
  const events: CarillonEvent[] = [];
  let offset = 0;
  let last = arrangeForCarillon(score);
  const written = [score, ...(score.additionalVerses ?? [])];
  for (let verse = 0; verse < verses; verse++) {
    const current = written[verse % written.length];
    // Keep free chant in its modal texture. Metered tunes can use contrasting settings.
    const style =
      score.rhythmicCharacter === 'free'
        ? 'contemplative'
        : styles[verse === verses - 1 ? 3 : verse % 3];
    last = arrangeForCarillon(current, {
      arrangement: { ...score.arrangement, style },
    });
    events.push(
      ...last.events.map((event) => ({
        ...event,
        startSeconds: event.startSeconds + offset,
        velocity: Math.min(1, event.velocity * (0.88 + (0.12 * verse) / (verses - 1))),
      })),
    );
    // Use the written end of the score between passes, allowing a short breath.
    const beats = Math.max(...current.events.map((note) => note.startBeat + note.durationBeats));
    offset += (beats * 60) / Math.max(24, current.tempoBpm) + 1.2;
  }
  const finalScore = [score, ...(score.additionalVerses ?? [])][
    (verses - 1) % (1 + (score.additionalVerses?.length ?? 0))
  ];
  const finalBeats = Math.max(
    ...finalScore.events.map((note) => note.startBeat + note.durationBeats),
  );
  const lastPassStart = offset - ((finalBeats * 60) / Math.max(24, finalScore.tempoBpm) + 1.2);
  const all = arrangeForCarillon(score);
  return {
    events,
    durationSeconds: lastPassStart + last.durationSeconds,
    diagnostics: { ...all.diagnostics, voices: [...new Set(events.map((event) => event.voice))] },
  };
}
