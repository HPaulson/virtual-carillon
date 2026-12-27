import { defineHymn } from '../defineHymn.js';
import { melody, measure, note } from '../notation/index.js';

export const toJesusHeartAllBurning = defineHymn({
  id: 'to-jesus-heart-all-burning',
  name: 'To Jesus’ Heart All Burning (COR JESU)',
  liturgical: {
    categories: ['christological', 'praise'],
    seasons: ['General'],
    offices: [],
    feasts: ['sacred-heart-of-jesus'],
  },
  notation: melody({
    meter: { numerator: 4, denominator: 4 },
    unitLength: 'sixteenth',
    key: 'A',
    tempo: 88,
    rhythmicCharacter: 'metered',
    pickup: [note('C#4', 'eighth'), note('D4', 'eighth')],
    measures: [
      measure([
        note('E4', 'dotted-quarter'),
        note('E4', 'eighth'),
        note('D#4', 'quarter'),
        note('F#4', 'quarter'),
      ]),
      measure([
        note('E4', 'dotted-quarter'),
        note('A4', 'eighth'),
        note('C#4', 'quarter'),
        note('C#4', 'quarter'),
      ]),
      measure([
        note('B3', 'quarter'),
        note('C#4', 'quarter'),
        note('D4', 'quarter'),
        note('F#4', 'eighth'),
        note('E4', 'eighth'),
      ]),
      measure([note('C#4', 'dotted-half'), note('C#4', 'eighth'), note('D4', 'eighth')], true),
      measure([
        note('E4', 'dotted-quarter'),
        note('E4', 'eighth'),
        note('D#4', 'quarter'),
        note('F#4', 'quarter'),
      ]),
      measure([
        note('E4', 'dotted-quarter'),
        note('A4', 'eighth'),
        note('C#4', 'quarter'),
        note('C#4', 'quarter'),
      ]),
      measure([
        note('B3', 'quarter'),
        note('E4', 'eighth'),
        note('G#4', 'eighth'),
        note('A4', 'dotted-quarter'),
        note('F#4', 'eighth'),
      ]),
      measure([note('E4', 'dotted-half')], true),
      measure([note('E4', 'quarter')]),
      measure([
        note('G#4', 'dotted-quarter'),
        note('G#4', 'eighth'),
        note('G#4', 'quarter'),
        note('G#4', 'quarter'),
      ]),
      measure([note('A4', 'half'), note('E4', 'quarter'), note('E4', 'quarter')]),
      measure(
        [
          note('B4', 'dotted-quarter'),
          note('A4', 'eighth'),
          note('G#4', 'eighth'),
          note('F#4', 'eighth'),
          note('E4', 'eighth'),
          note('D4', 'eighth'),
        ],
        true,
      ),
      measure([note('C#4', 'dotted-half'), note('C#4', 'eighth'), note('D4', 'eighth')]),
      measure([
        note('E4', 'quarter'),
        note('E4', 'quarter'),
        note('E4', 'quarter'),
        note('A4', 'quarter'),
      ]),
      measure([note('A4', 'half'), note('F#4', 'quarter'), note('F#4', 'quarter')]),
      measure(
        [
          note('E4', 'quarter'),
          note('E4', 'quarter'),
          note('D4', 'dotted-quarter'),
          note('D4', 'eighth'),
        ],
        true,
      ),
      measure([note('C#4', 'dotted-half'), note('C#4', 'eighth'), note('D4', 'eighth')]),
      measure([
        note('E4', 'quarter'),
        note('E4', 'quarter'),
        note('E4', 'quarter'),
        note('A4', 'quarter'),
      ]),
      measure([note('A4', 'half'), note('F#4', 'quarter'), note('F#4', 'quarter')]),
      measure(
        [
          note('E4', 'quarter'),
          note('E4', 'quarter'),
          note('G#4', 'dotted-quarter'),
          note('G#4', 'eighth'),
        ],
        true,
      ),
      measure([note('A4', 'dotted-half')], true),
    ],
  }),
  arrangement: { style: 'solemn', tonic: 'A3' },
});
