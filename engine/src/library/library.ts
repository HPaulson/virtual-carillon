import fs from 'node:fs';
import fsp from 'node:fs/promises';
import path from 'node:path';
import { AudioEngine, RenderOptions, SequenceEvent } from '../audio/engine.js';
import { AudioOutput } from '../audio/outputs.js';
import { BellInstrument, BellRenderOptions } from '../bells/types.js';
import { BUILTIN_HYMNS, HymnAsset } from './hymns.js';
import { createLiturgicalTags, type LiturgicalTags } from '../liturgical/taxonomy.js';

export type AudioAssetType = 'recording' | 'bell' | 'sequence' | 'melody' | 'hymn';
export type AudioAssetSource = 'bundled' | 'user' | 'generated';
export type ContentKind = 'traditional' | 'signal' | 'generated' | 'custom';

export interface AudioAsset {
  id: string;
  name: string;
  type: AudioAssetType;
  source: AudioAssetSource;
  contentKind?: ContentKind;
  duration?: number;
  tags?: string[];
  liturgicalSeasons?: string[];
  feastTypes?: string[];
  liturgicalTags?: LiturgicalTags;
  instrument?: BellInstrument;
  description?: string;
}

export interface AssetDefinition extends AudioAsset {
  preset?: string;
  frequency?: number;
  events?: SequenceEvent[];
  melody?: HymnAsset['melody'];
  filePath?: string;
}

const PITCHES = {
  C3: 130.81,
  D3: 146.83,
  E3: 164.81,
  B3: 246.94,
  G3: 196,
  F3: 174.61,
  C4: 261.63,
  D4: 293.66,
  E4: 329.63,
  FSharp4: 369.99,
  F4: 349.23,
  GSharp4: 415.3,
  G4: 392,
};

export const WESTMINSTER_BEAT_SECONDS = 0.62;
/** Speaker-friendly voicing of the Westminster hour bell, above the sub-bass. */
export const WESTMINSTER_HOUR_FREQUENCY = PITCHES.G3;
export const WESTMINSTER_PHRASES = {
  Q1: ['G#4', 'F#4', 'E4', 'B3'],
  Q2: ['E4', 'G#4', 'F#4', 'B3'],
  Q3: ['G#4', 'E4', 'F#4', 'B3'],
  Q4: ['B3', 'F#4', 'G#4', 'E4'],
  MQ: ['E4', 'F#4', 'G#4', 'E4'],
} as const;

type WestminsterPhrase = keyof typeof WESTMINSTER_PHRASES;
export const WESTMINSTER_QUARTERS: Record<WestminsterQuarter, readonly WestminsterPhrase[]> = {
  Q1: ['Q1'],
  Q2: ['Q2', 'MQ'],
  Q3: ['Q3', 'Q4', 'Q1'],
  Q4: ['Q2', 'MQ', 'Q3', 'Q4'],
} as const;

type WestminsterQuarter = 'Q1' | 'Q2' | 'Q3' | 'Q4';

function westminsterEvents(quarters: WestminsterQuarter[]): SequenceEvent[] {
  const events: SequenceEvent[] = [];
  let phraseOffset = 0;
  for (const quarter of quarters) {
    const phraseNames = WESTMINSTER_QUARTERS[quarter];
    for (const phraseName of phraseNames) {
      const notes = WESTMINSTER_PHRASES[phraseName];
      for (let noteIndex = 0; noteIndex < 4; noteIndex++) {
        const pitch = notes[noteIndex];
        events.push({
          offset: phraseOffset + noteIndex * WESTMINSTER_BEAT_SECONDS,
          pitch,
          preset: 'clock',
          duration: 0.5,
          kind: 'note',
          gain: noteIndex === 3 ? 1.28 : 1.15,
          voice: 'clock-chime',
        });
      }
      phraseOffset += 6 * WESTMINSTER_BEAT_SECONDS;
    }
  }
  return events;
}

function westminsterAsset(
  id: string,
  name: string,
  quarters: WestminsterQuarter[],
  hour?: number,
): AssetDefinition {
  const events = westminsterEvents(quarters);
  if (hour !== undefined) {
    const firstStrike = Math.max(...events.map((event) => event.offset ?? 0)) + 3.4;
    for (let index = 0; index < hour; index++)
      events.push({
        offset: firstStrike + index * 2.35,
        frequency: WESTMINSTER_HOUR_FREQUENCY,
        preset: 'clock-tower',
        duration: 0.5,
        kind: 'strike',
        gain: 1.1,
        voice: 'hour-strike',
      });
  }
  const lastStrike = Math.max(...events.map((event) => event.offset ?? 0));
  const duration = lastStrike + (hour ? 12 : 7);
  return {
    id,
    name,
    type: 'sequence',
    source: 'generated',
    contentKind: 'traditional',
    events,
    duration,
    instrument: 'clock-bell',
    tags: ['Westminster', 'Clock', 'Clock chime'],
    description:
      'Westminster Chimes. The full-hour sequence is followed by the appropriate number of hour strikes.',
  };
}

function angelusEvents(groups: number[], finalPeal = false): SequenceEvent[] {
  const events: SequenceEvent[] = [];
  let offset = 0;
  for (const [groupIndex, count] of groups.entries()) {
    for (let index = 0; index < count; index++)
      events.push({
        offset: offset + index * 1.4,
        frequency: PITCHES.F4,
        preset: 'medium',
        duration: 4.6,
        kind: 'strike',
        gain: 0.9,
      });
    // Leave room for the prayer between the three toll groups, with a shorter
    // pause before an optional final peal.
    offset += count * 1.4 + (groupIndex < groups.length - 1 ? 15 : finalPeal ? 5 : 15);
  }
  if (finalPeal)
    for (let index = 0; index < 9; index++)
      events.push({
        offset: offset + index * 1.2,
        frequency: PITCHES.F4,
        preset: 'medium',
        duration: 4.6,
        kind: 'strike',
        gain: 0.9,
      });
  return events;
}

function sequenceDuration(events: SequenceEvent[], extra = 0.5): number {
  return Math.max(...events.map((event) => (event.offset ?? 0) + (event.duration ?? 0))) + extra;
}

function signalAsset(
  id: string,
  name: string,
  preset: string,
  frequency: number,
  count: number,
  spacing: number,
  description: string,
): AssetDefinition {
  return {
    id,
    name,
    type: 'sequence',
    source: 'generated',
    contentKind: 'signal',
    preset,
    events: Array.from({ length: count }, (_, index) => ({
      offset: index * spacing,
      frequency,
      preset,
      duration: preset === 'deep' ? 7.5 : 4.2,
      kind: 'strike',
      gain: 0.88,
    })),
    duration: (count - 1) * spacing + (preset === 'deep' ? 7.5 : 4.2),
    instrument: preset === 'deep' ? 'tower-bell' : 'monastery-bell',
    tags: ['Divine Office', name.split('·').pop()?.trim() ?? 'Office'],
    description,
  };
}

export const BUILTIN_ASSETS: AssetDefinition[] = [
  {
    id: 'test-bell',
    name: 'Test Bell · Dry Carillon',
    type: 'bell',
    source: 'generated',
    contentKind: 'generated',
    preset: 'bright',
    frequency: 523.25,
    instrument: 'carillon',
    tags: ['Bell', 'Carillon'],
    description: 'A clear single carillon bell for testing speaker playback.',
  },
  {
    id: 'small-bell',
    name: 'Small Monastery Bell',
    type: 'bell',
    source: 'generated',
    contentKind: 'generated',
    preset: 'small',
    instrument: 'monastery-bell',
    tags: ['Bell', 'Monastery'],
  },
  {
    id: 'medium-bell',
    name: 'Medium Monastery Bell',
    type: 'bell',
    source: 'generated',
    contentKind: 'generated',
    preset: 'medium',
    instrument: 'monastery-bell',
    tags: ['Bell', 'Monastery'],
  },
  {
    id: 'large-church-bell',
    name: 'Large Church Tower Bell',
    type: 'bell',
    source: 'generated',
    contentKind: 'generated',
    preset: 'large',
    instrument: 'tower-bell',
    tags: ['Bell', 'Church'],
  },
  {
    id: 'deep-church-bell',
    name: 'Deep Church Tower Bell',
    type: 'bell',
    source: 'generated',
    contentKind: 'generated',
    preset: 'deep',
    instrument: 'tower-bell',
    tags: ['Bell', 'Church'],
  },
  {
    id: 'bright-carillon-bell',
    name: 'Bright Carillon Bell',
    type: 'bell',
    source: 'generated',
    contentKind: 'generated',
    preset: 'bright',
    instrument: 'carillon',
    tags: ['Bell', 'Carillon'],
  },
  {
    id: 'clock-bell',
    name: 'Clock Chime Bell',
    type: 'bell',
    source: 'generated',
    contentKind: 'generated',
    preset: 'clock',
    instrument: 'clock-bell',
    tags: ['Bell', 'Clock'],
  },
  {
    id: 'clock-tower-bell',
    name: 'Clock Tower Hour Bell',
    type: 'bell',
    source: 'generated',
    contentKind: 'generated',
    preset: 'clock-tower',
    instrument: 'clock-tower',
    tags: ['Bell', 'Clock', 'Hour'],
  },
  westminsterAsset('westminster-quarter', 'Westminster Quarter', ['Q1']),
  westminsterAsset('westminster-half', 'Westminster Half', ['Q2']),
  westminsterAsset('westminster-three-quarter', 'Westminster Three Quarter', ['Q3']),
  westminsterAsset('westminster-hour', 'Westminster Hour · 12 strikes', ['Q4'], 12),
  ...Array.from({ length: 12 }, (_, index) =>
    westminsterAsset(
      `westminster-hour-${index + 1}`,
      `Westminster Hour · ${index + 1} strike${index ? 's' : ''}`,
      ['Q4'],
      index + 1,
    ),
  ),
  {
    id: 'angelus',
    name: 'Traditional Angelus · Three groups of three',
    type: 'sequence',
    source: 'generated',
    contentKind: 'traditional',
    events: angelusEvents([3, 3, 3], true),
    duration: sequenceDuration(angelusEvents([3, 3, 3], true)),
    instrument: 'tower-bell',
    tags: ['Angelus', 'Bell', 'Traditional'],
    description:
      'The traditional Angelus signal: three groups of three tolls, with a pause between each group. Local customs vary.',
  },
  {
    id: 'angelus-rome',
    name: 'Angelus · Roman evening variant',
    type: 'sequence',
    source: 'generated',
    contentKind: 'traditional',
    events: angelusEvents([3, 4, 5, 1]),
    duration: sequenceDuration(angelusEvents([3, 4, 5, 1])),
    instrument: 'tower-bell',
    tags: ['Angelus', 'Bell', 'Traditional', 'Rome'],
    description:
      'A Roman evening Angelus variation: three tolls, then four, then five, followed by one final toll.',
  },
  signalAsset(
    'divine-office-matins',
    'Divine Office · Matins signal',
    'deep',
    174.61,
    3,
    2.6,
    'Three low tolls for use before Matins. Bell customs for the Office vary by place.',
  ),
  signalAsset(
    'divine-office-lauds',
    'Divine Office · Lauds signal',
    'large',
    220,
    3,
    1.8,
    'Three tolls for use before Lauds. Bell customs for the Office vary by place.',
  ),
  signalAsset(
    'divine-office-vespers',
    'Divine Office · Vespers signal',
    'large',
    220,
    3,
    1.8,
    'Three tolls for use before Vespers. A local recording can be used when a community has its own custom.',
  ),
  signalAsset(
    'divine-office-compline',
    'Divine Office · Compline signal',
    'deep',
    174.61,
    1,
    0,
    'One low toll for use before Compline. Bell customs for the Office vary by place.',
  ),
  ...BUILTIN_HYMNS,
];

const USER_MANIFEST = 'index.json';
const RECORDING_EXTENSIONS = new Set(['.wav', '.flac', '.mp3', '.ogg', '.m4a', '.aac']);

export interface UserRecordingInput {
  id?: string;
  name: string;
  sourcePath: string;
  type?: 'recording' | 'hymn';
  tags?: string[];
  liturgicalSeasons?: string[];
  feastTypes?: string[];
  liturgicalTags?: Partial<LiturgicalTags>;
}

export class AssetLibrary {
  private readonly userAssetDir: string;
  private readonly userAssets: AssetDefinition[];

  constructor(
    private readonly engine: AudioEngine,
    private readonly cacheDir: string,
    userAssetDir = path.join(path.dirname(cacheDir), 'assets'),
  ) {
    this.userAssetDir = userAssetDir;
    this.userAssets = this.loadUserManifest();
  }

  list(): AssetDefinition[] {
    return [...BUILTIN_ASSETS, ...this.userAssets].map(
      (asset) =>
        Object.fromEntries(
          Object.entries(asset).filter(([key]) => key !== 'filePath'),
        ) as AssetDefinition,
    );
  }

  async resolveAndRender(assetId: string, options: RenderOptions = {}): Promise<string> {
    const asset = this.find(assetId);
    if (!asset) throw new Error(`Unknown asset: ${assetId}`);
    if (asset.filePath) return asset.filePath;
    if (asset.type === 'hymn' && asset.melody)
      return this.engine.renderMelody(asset.id, asset.melody, 'bright', options);
    if (asset.type === 'sequence') {
      // Westminster pitch/register has been tuned against the real Big Ben set;
      // force a fresh render so old cached F3/F4 experiments cannot leak through.
      const renderKey = asset.id.startsWith('westminster-') ? `${asset.id}-big-ben-v1` : asset.id;
      return this.engine.renderSequence(renderKey, asset.events ?? [], asset.duration, options);
    }
    const bellOptions: BellRenderOptions = {
      preset: asset.preset,
      frequency: asset.frequency,
      distance: options.distance,
      customDistance: options.customDistance,
    };
    return this.engine.renderBell(asset.id, bellOptions);
  }

  async playAsset(assetId: string, output?: AudioOutput, options: RenderOptions = {}) {
    return this.engine.playFile(await this.resolveAndRender(assetId, options), output);
  }

  async importRecording(input: UserRecordingInput): Promise<AssetDefinition> {
    const extension = path.extname(input.sourcePath).toLowerCase();
    if (!RECORDING_EXTENSIONS.has(extension))
      throw new Error(`Unsupported recording format: ${extension || 'none'}`);
    const source = await fsp.realpath(input.sourcePath);
    const id = sanitiseId(input.id ?? path.basename(source, extension));
    if (BUILTIN_ASSETS.some((asset) => asset.id === id))
      throw new Error(`Asset id is reserved by built-in content: ${id}`);
    const fileName = `${id}${extension}`;
    const target = path.join(this.userAssetDir, fileName);
    await fsp.mkdir(this.userAssetDir, { recursive: true });
    await fsp.copyFile(source, target);
    const asset: AssetDefinition = {
      id,
      name: input.name,
      type: input.type ?? 'recording',
      source: 'user',
      contentKind: 'custom',
      filePath: target,
      tags: input.tags ?? ['Recording'],
      liturgicalSeasons: input.liturgicalSeasons,
      feastTypes: input.feastTypes,
      liturgicalTags: input.liturgicalTags ? createLiturgicalTags(input.liturgicalTags) : undefined,
    };
    const existing = this.userAssets.findIndex((entry) => entry.id === id);
    if (existing >= 0) this.userAssets.splice(existing, 1, asset);
    else this.userAssets.push(asset);
    await this.saveUserManifest();
    return { ...asset };
  }

  async removeUserAsset(assetId: string): Promise<void> {
    const index = this.userAssets.findIndex((asset) => asset.id === assetId);
    if (index < 0) throw new Error(`User asset not found: ${assetId}`);
    const asset = this.userAssets[index];
    if (asset.filePath) await fsp.rm(asset.filePath, { force: true });
    this.userAssets.splice(index, 1);
    await this.saveUserManifest();
  }

  pathFor(id: string) {
    return path.join(this.cacheDir, `${id}-half-mile.wav`);
  }

  private find(assetId: string) {
    return [...BUILTIN_ASSETS, ...this.userAssets].find((entry) => entry.id === assetId);
  }

  private loadUserManifest(): AssetDefinition[] {
    try {
      const raw = JSON.parse(
        fs.readFileSync(path.join(this.userAssetDir, USER_MANIFEST), 'utf8'),
      ) as Array<Omit<AssetDefinition, 'filePath'> & { fileName: string }>;
      return raw.flatMap((entry) => {
        const filePath = path.join(this.userAssetDir, path.basename(entry.fileName));
        return fs.existsSync(filePath) ? [{ ...entry, filePath }] : [];
      });
    } catch {
      return [];
    }
  }

  private async saveUserManifest() {
    await fsp.mkdir(this.userAssetDir, { recursive: true });
    await fsp.writeFile(
      path.join(this.userAssetDir, USER_MANIFEST),
      JSON.stringify(
        this.userAssets.map(({ filePath, ...asset }) => ({
          ...asset,
          fileName: filePath ? path.basename(filePath) : undefined,
        })),
        null,
        2,
      ),
    );
  }
}

function sanitiseId(value: string): string {
  const id = value
    .toLowerCase()
    .replace(/[^a-z0-9_-]+/g, '-')
    .replace(/^-+|-+$/g, '');
  if (!id) throw new Error('Asset id must contain at least one letter or number');
  return id;
}
