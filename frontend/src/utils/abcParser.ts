export interface AbcMetadata {
  title: string;
  key: string;
  meter: string;
  tempo: string;
  chords: string[];
  scaleNotes: string[];
}

export function parseAbcMetadata(abcText: string): AbcMetadata {
  let title = 'Untitled';
  let key = 'C';
  let meter = '4/4';
  let tempo = '120';
  const chords: string[] = [];

  for (const rawLine of abcText.split(/\r?\n/)) {
    const line = rawLine.trim();
    if (line.startsWith('T:')) {
      title = line.slice(2).trim() || title;
    } else if (line.startsWith('K:')) {
      key = line.slice(2).trim() || key;
    } else if (line.startsWith('M:')) {
      meter = line.slice(2).trim() || meter;
    } else if (line.startsWith('Q:')) {
      tempo = line.slice(2).trim() || tempo;
    } else if (line && !/^(X:|L:|V:|w:|%)/.test(line)) {
      const matches = line.matchAll(/"([A-G][#b]?[^"]*)"/g);
      for (const m of matches) {
        if (!chords.includes(m[1])) {
          chords.push(m[1]);
        }
      }
    }
  }

  return {
    title,
    key,
    meter,
    tempo,
    chords,
    scaleNotes: inferScaleNotes(key),
  };
}

function inferScaleNotes(key: string): string[] {
  const chromatic = ['C', 'C#', 'D', 'D#', 'E', 'F', 'F#', 'G', 'G#', 'A', 'A#', 'B'];
  const flatToSharp: Record<string, string> = {
    Db: 'C#',
    Eb: 'D#',
    Gb: 'F#',
    Ab: 'G#',
    Bb: 'A#',
  };

  const clean = (key.split(/\s+/)[0] || 'C').trim();
  const isMinor = clean.endsWith('m') && !clean.endsWith('maj');
  let root = isMinor ? clean.slice(0, -1) : clean.replace('maj', '');
  root = flatToSharp[root] || root;

  const idx = chromatic.indexOf(root);
  const baseIdx = idx >= 0 ? idx : 0;
  const intervals = isMinor ? [0, 2, 3, 5, 7, 8, 10] : [0, 2, 4, 5, 7, 9, 11];
  return intervals.map((step) => chromatic[(baseIdx + step) % 12]);
}
