import { defineHymn } from '../defineHymn.js';
import { melody, measure, note } from '../notation/index.js';

export const praiseMySoulTheKingOfHeaven = defineHymn({
  id: 'praise-my-soul-the-king-of-heaven',
  name: 'Praise, My Soul, the King of Heaven (LAUDA ANIMA)',
  liturgical: {
    categories: ['praise', 'psalm', 'thanksgiving'],
    seasons: ['General'],
    offices: [],
    feasts: [],
  },
  notation: melody({
    meter: { numerator: 4, denominator: 4 },
    unitLength: 'eighth',
    key: 'D',
    tempo: 88,
    rhythmicCharacter: 'metered',
    pickup: [note('A4', 'quarter'), note('A4', 'quarter')],
    measures: [
      measure([
        note('A4', 'quarter'),
        note('A4', 'quarter'),
        note('D5', 'quarter'),
        note('C#5', 'quarter'),
      ]),
      measure([note('B4', 'half'), note('A4', 'half')]),
      measure([
        note('G4', 'quarter'),
        note('F#4', 'quarter'),
        note('B4', 'quarter'),
        note('A4', 'quarter'),
      ]),
      measure([note('F#4', 'quarter'), note('G4', 'quarter'), note('E4', 'half')], true),
      measure([
        note('F#4', 'quarter'),
        note('F#4', 'quarter'),
        note('F#4', 'quarter'),
        note('F#4', 'quarter'),
      ]),
      measure([
        note('B4', 'quarter'),
        note('A4', 'quarter'),
        note('A4', 'quarter'),
        note('G#4', 'quarter'),
      ]),
      measure([
        note('A4', 'quarter'),
        note('B4', 'quarter'),
        note('C#5', 'quarter'),
        note('D5', 'quarter'),
      ]),
      measure([note('F#4', 'quarter'), note('G#4', 'quarter'), note('A4', 'half')], true),
      measure([
        note('D5', 'quarter'),
        note('C#5', 'quarter'),
        note('B4', 'quarter'),
        note('A4', 'quarter'),
      ]),
      measure([
        note('D5', 'quarter'),
        note('C#5', 'quarter'),
        note('B4', 'quarter'),
        note('A4', 'quarter'),
      ]),
      measure([
        note('B4', 'quarter'),
        note('A4', 'quarter'),
        note('G4', 'quarter'),
        note('E4', 'quarter'),
      ]),
      measure([note('D4', 'quarter'), note('C#4', 'quarter'), note('D4', 'half')], true),
    ],
  }),
  arrangement: { style: 'solemn', tonic: 'D3' },
});
