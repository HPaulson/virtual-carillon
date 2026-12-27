import { defineHymn } from '../defineHymn.js';
import { melody, measure, note } from '../notation/index.js';

export const gloryBeToJesus = defineHymn({
  id: 'glory-be-to-jesus',
  name: 'Glory Be to Jesus (WEM IN LEIDENSTAGEN)',
  liturgical: {
    categories: ['passion', 'christological', 'penitential'],
    seasons: ['Lent', 'Holy Week'],
    offices: [],
    feasts: [],
  },
  notation: melody({
    meter: { numerator: 4, denominator: 4 },
    unitLength: 'eighth',
    key: 'F',
    tempo: 88,
    rhythmicCharacter: 'metered',
    measures: [
      measure([
        note('A4', 'quarter'),
        note('A4', 'quarter'),
        note('G4', 'quarter'),
        note('G4', 'quarter'),
      ]),
      measure([note('F4', 'half'), note('E4', 'half')], true),
      measure([
        note('F4', 'quarter'),
        note('F4', 'quarter'),
        note('G4', 'quarter'),
        note('G4', 'quarter'),
      ]),
      measure([note('A4', 'whole')], true),
      measure([
        note('C5', 'quarter'),
        note('C5', 'quarter'),
        note('Bb4', 'quarter'),
        note('Bb4', 'quarter'),
      ]),
      measure([note('A4', 'half'), note('G4', 'half')], true),
      measure([
        note('A4', 'quarter'),
        note('A4', 'quarter'),
        note('G4', 'quarter'),
        note('G4', 'quarter'),
      ]),
      measure([note('F4', 'whole')], true),
    ],
  }),
  arrangement: { style: 'solemn', tonic: 'F3' },
});
