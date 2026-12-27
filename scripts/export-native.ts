/** Build the portable catalog and bell samples from the existing engine. */
import fs from 'node:fs';
import path from 'node:path';
import { gzipSync } from 'node:zlib';
import { BUILTIN_ASSETS } from '../engine/src/library/library.js';
import {
  scoreFromMelody,
  pitchFrequency,
  type ArrangementStyle,
} from '../engine/src/melodies/types.js';
import { arrangeForCarillon } from '../engine/src/melodies/arranger.js';
import { arrangePerformance } from '../engine/src/melodies/performance.js';
import { synthesizeBell } from '../engine/src/bells/synth.js';

const root = path.resolve('native/custom_components/virtual_carillon_native/data');
const samples = process.env.NATIVE_SAMPLE_DIR;
fs.mkdirSync(root, { recursive: true });
const rate = 16000;
const profiles = ['near', 'church-grounds', 'quarter-mile', 'half-mile', 'one-mile'] as const;
const sampleSpecs = new Map<string, { pitch?: string; preset?: string; frequency?: number }>();
function sampleId(pitch?: string, preset?: string, frequency?: number) {
  const spec = {
    pitch,
    preset,
    frequency: frequency ?? (pitch ? pitchFrequency(pitch) : undefined),
  };
  const key = JSON.stringify([spec.pitch ?? '', spec.preset ?? '', spec.frequency ?? '']);
  const id = Buffer.from(key).toString('base64url');
  sampleSpecs.set(id, spec);
  return id;
}
function convertEvent(e: {
  pitch?: string;
  preset?: string;
  frequency?: number;
  startSeconds?: number;
  offset?: number;
  velocity?: number;
  gain?: number;
  durationSeconds?: number;
  duration?: number;
}) {
  return [
    sampleId(e.pitch, e.preset, e.frequency),
    e.startSeconds ?? e.offset ?? 0,
    e.velocity ?? e.gain ?? 1,
    e.durationSeconds ?? e.duration ?? 0,
  ];
}
const references: Record<string, unknown> = {};
const assets = BUILTIN_ASSETS.map((asset) => {
  const { melody, events, preset, frequency, ...meta } = asset;
  // Notation remains in the development source and is unnecessary at runtime.
  delete (meta as Partial<typeof meta>).notation;
  if (melody) {
    const score = scoreFromMelody(melody);
    const written = [score, ...(score.additionalVerses ?? [])];
    const needed = written.map(() => new Set<ArrangementStyle>());
    const styles: ArrangementStyle[] = ['chorale', 'flowing', 'solemn', 'grand'];
    for (let verses = 2; verses <= 10; verses++) {
      for (let verse = 0; verse < verses; verse++) {
        needed[verse % written.length].add(
          score.rhythmicCharacter === 'free'
            ? 'contemplative'
            : styles[verse === verses - 1 ? 3 : verse % 3],
        );
      }
    }
    const passes = written.map((current, index) => {
      const arrangements: Record<string, unknown> = {};
      for (const style of needed[index]) {
        const arranged = arrangeForCarillon(current, {
          arrangement: { ...score.arrangement, style },
        });
        arrangements[style] = {
          events: arranged.events.map(convertEvent),
          duration: arranged.durationSeconds,
        };
      }
      const beats = Math.max(...current.events.map((note) => note.startBeat + note.durationBeats));
      return { span: (beats * 60) / Math.max(24, current.tempoBpm) + 1.2, arrangements };
    });
    const single = arrangeForCarillon(score);
    const plans = {
      1: { events: single.events.map(convertEvent), duration: single.durationSeconds },
    };
    references[asset.id] = Array.from({ length: 10 }, (_, index) => {
      const reference = arrangePerformance(score, index + 1);
      return [reference.events.length, reference.durationSeconds];
    });
    return { ...meta, plans, performance: { free: score.rhythmicCharacter === 'free', passes } };
  }
  const plans: Record<string, { events: unknown[]; duration: number }> = {};
  if (events) {
    plans[1] = { events: events.map(convertEvent), duration: asset.duration ?? 0 };
  } else {
    plans[1] = { events: [[sampleId(undefined, preset, frequency), 0, 1, 0]], duration: 0 };
  }
  return { ...meta, plans };
});
fs.writeFileSync(
  path.join(root, 'catalog.json.gz'),
  gzipSync(JSON.stringify({ version: 2, rate, assets })),
);
fs.writeFileSync('native/tests/performance-reference.json', JSON.stringify(references));
if (samples) {
  fs.mkdirSync(samples, { recursive: true });
  const lengths: Record<string, number> = {};
  for (const [id, spec] of sampleSpecs) {
    for (const distance of profiles) {
      const data = synthesizeBell({ ...spec, distance, sampleRate: rate, velocity: 1 });
      const pcm = Buffer.alloc(data.length * 2);
      for (let i = 0; i < data.length; i++)
        pcm.writeInt16LE(Math.round(Math.max(-1, Math.min(1, data[i])) * 32767), i * 2);
      const name = distance + '/' + id + '.pcm';
      fs.mkdirSync(path.join(samples, distance), { recursive: true });
      fs.writeFileSync(path.join(samples, name), pcm);
      lengths[name] = pcm.length / 4;
    }
  }
  fs.writeFileSync(path.join(samples, 'lengths.json'), JSON.stringify(lengths));
}
process.stdout.write(JSON.stringify({ assets: assets.length, samples: sampleSpecs.size }) + '\n');
