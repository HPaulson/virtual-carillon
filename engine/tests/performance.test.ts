import { describe, expect, it } from 'vitest';
import { arrangePerformance } from '../src/melodies/performance.js';
import type { Score } from '../src/melodies/types.js';
import { dayFromHomeAssistant } from '../src/liturgical/litcal.js';

const score: Score = {
  id: 'exercise',
  name: 'Exercise',
  tempoBpm: 100,
  meter: { numerator: 4, denominator: 4 },
  ppq: 480,
  events: [
    { pitch: 'C4', startBeat: 0, durationBeats: 2, velocity: 0.8, voice: 'melody' },
    { pitch: 'D4', startBeat: 2, durationBeats: 2, velocity: 0.8, voice: 'melody' },
    { pitch: 'C4', startBeat: 4, durationBeats: 4, velocity: 0.8, voice: 'melody' },
  ],
};
describe('strophic performance', () => {
  it('preserves complete melody passes and extends the ending', () => {
    const result = arrangePerformance(score, 3);
    expect(result.events.filter((event) => event.voice === 'melody')).toHaveLength(9);
    expect(result.durationSeconds).toBeGreaterThan(arrangePerformance(score).durationSeconds);
    expect(result.events.every((event) => Number.isFinite(event.startSeconds))).toBe(true);
  });
  it('uses written stanzas in order and supports ten passes', () => {
    const alternate = { ...score, events: [{ ...score.events[0], pitch: 'E4' }] };
    const result = arrangePerformance({ ...score, additionalVerses: [alternate] }, 10);
    expect(result.events.filter((event) => event.voice === 'melody')).toHaveLength(20);
    expect(result.durationSeconds).toBeGreaterThan(arrangePerformance(score).durationSeconds);
  });
  it('rejects invalid pass counts', () => {
    expect(() => arrangePerformance(score, 0)).toThrow(RangeError);
    expect(() => arrangePerformance(score, 11)).toThrow(RangeError);
  });
});
describe('HA calendar adapter', () => {
  it('retains event keys, rank, season and alternate celebrations', () => {
    const day = dayFromHomeAssistant({
      date: '2026-12-25',
      event_key: 'Christmas',
      name: 'Nativity',
      grade: 7,
      season: 'CHRISTMAS',
      other_events: [{ event_key: 'Other', name: 'Other', grade: 2, season: 'CHRISTMAS' }],
    });
    expect(day?.source).toBe('home_assistant:liturgical_calendar');
    expect(day?.seasonIds).toContain('christmas');
    expect(day?.primaryCelebration?.key).toBe('Christmas');
    expect(day?.celebrations).toHaveLength(2);
  });
});

describe('calendar precedence', () => {
  it('keeps the HA primary day ahead of a higher numeric optional memorial', () => {
    const day = dayFromHomeAssistant({
      date: '2026-12-28',
      event_key: 'Weekday',
      name: 'Weekday',
      grade: 0,
      season: 'CHRISTMAS',
      other_events: [
        { event_key: 'OptionalSaint', name: 'Saint Example', grade: 2, season: 'CHRISTMAS' },
      ],
    });
    expect(day?.primaryCelebration?.key).toBe('Weekday');
    expect(day?.celebrations[0].key).toBe('Weekday');
  });
});
