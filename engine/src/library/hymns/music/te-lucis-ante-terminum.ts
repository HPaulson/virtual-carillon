import { defineHymn } from '../defineHymn.js';
import { melody, measure, note } from '../notation/index.js';

export const teLucisAnteTerminum = defineHymn({
  id: 'te-lucis-ante-terminum',
  name: 'TE LUCIS ANTE TERMINUM — Gregorian Mode VIII',
  liturgical: {
    categories: ['christological', 'confidence'],
    seasons: ['General', 'Ordinary Time'],
    offices: ['Compline'],
    feasts: [],
  },
  notation: melody({
    meter: { numerator: 1, denominator: 1 },
    unitLength: 'sixteenth',
    key: 'G',
    tempo: 92,
    mode: 8,
    rhythmicCharacter: 'free',
    measures: [
      measure(
        [
          note('G4', 'quarter'),
          note('B4', 'quarter'),
          note('A4', 'quarter'),
          note('C5', 'quarter'),
          note('C5', 'quarter'),
          note('C5', 'quarter'),
          note('B4', 'quarter'),
          note('A4', 'quarter'),
        ],
        true,
      ),
      measure(
        [
          note('A4', 'quarter'),
          note('C5', 'quarter'),
          note('C5', 'quarter'),
          note('C5', 'quarter'),
          note('G4', 'quarter'),
          note('A5', 'quarter'),
          note('G4', 'quarter'),
          note('F4', 'quarter'),
        ],
        true,
      ),
      measure(
        [
          note('A4', 'quarter'),
          note('A5', 'quarter'),
          note('G4', 'quarter'),
          note('C5', 'quarter'),
          note('B4', 'quarter'),
          note('A5', 'quarter'),
          note('G4', 'quarter'),
          note('A4', 'quarter'),
          note('B4', 'quarter'),
          note('A5', 'quarter'),
        ],
        true,
      ),
      measure(
        [
          note('A4', 'quarter'),
          note('A5', 'quarter'),
          note('G4', 'quarter'),
          note('F4', 'quarter'),
          note('G4', 'quarter'),
          note('A5', 'quarter'),
          note('G4', 'quarter'),
          note('G4', 'quarter'),
        ],
        true,
      ),
    ],
  }),
  arrangement: { style: 'contemplative', tonic: 'G3' },
});
