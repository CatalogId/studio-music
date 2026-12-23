import re
from typing import Dict, List

SECTION_RE = re.compile(
    r"^%\s*((?:Intro|Verse|Pre-?Chorus|Chorus|Post-?Chorus|Bridge|Solo|Interlude|Instrumental|Outro)(?:\s+\d+)?)\b",
    re.IGNORECASE,
)


def parse_abc_metadata(abc_text: str) -> Dict:
    """Extract key/scale, tempo, meter, title, chords, sections, voices, and bar count from ABC notation."""
    title = "Untitled"
    key = "C"
    meter = "4/4"
    tempo = "120"
    chords: List[str] = []
    voices: List[str] = []
    sections: List[Dict] = []

    current_voice = "default"
    voice_bars: Dict[str, int] = {}
    current_section: Dict | None = None

    for line in abc_text.splitlines():
        stripped = line.strip()
        if not stripped:
            continue

        if stripped.startswith("%"):
            m = SECTION_RE.match(stripped)
            if m and (not voices or current_voice == voices[0]):
                if current_section is not None:
                    sections.append(current_section)
                current_section = {
                    "name": m.group(1).strip(),
                    "bars": 0,
                    "chords": [],
                }
            continue

        if stripped.startswith("T:"):
            title = stripped[2:].strip()
        elif stripped.startswith("K:"):
            key = stripped[2:].strip()
        elif stripped.startswith("M:"):
            meter = stripped[2:].strip()
        elif stripped.startswith("Q:"):
            tempo = stripped[2:].strip()
        elif stripped.startswith("V:"):
            voice_spec = stripped[2:].strip()
            voice_id = voice_spec.split()[0] if voice_spec else "default"
            current_voice = voice_id
            if voice_id not in voices:
                voices.append(voice_id)
        elif stripped.startswith(("X:", "L:", "w:")):
            continue
        else:
            # Extract quoted chord symbols like "Am" or "G7"
            found = re.findall(r'"([A-G][#b]?[^"]*)"', stripped)
            for c in found:
                if c not in chords:
                    chords.append(c)
                if current_section is not None and c not in current_section["chords"]:
                    current_section["chords"].append(c)

            # Count barlines on music lines (ignore double/repeat markers as extra bars)
            cleaned_bars = re.sub(r"\|[\]|:]|[:\[]\|", "|", stripped)
            bars_on_line = cleaned_bars.count("|")
            if bars_on_line > 0:
                voice_bars[current_voice] = voice_bars.get(current_voice, 0) + bars_on_line
                if current_section is not None and (
                    current_voice in ("default", voices[0] if voices else "default")
                ):
                    current_section["bars"] += bars_on_line

    if current_section is not None:
        sections.append(current_section)

    bar_count = max(voice_bars.values(), default=0)
    scale_notes = _infer_scale_notes(key)
    return {
        "title": title,
        "key": key,
        "meter": meter,
        "tempo": tempo,
        "chords": chords,
        "scale_notes": scale_notes,
        "sections": sections,
        "voices": voices,
        "bar_count": bar_count,
    }


def _infer_scale_notes(key: str) -> List[str]:
    """Return the 7-note scale for common major/minor keys."""
    chromatic = ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"]
    flat_to_sharp = {"Db": "C#", "Eb": "D#", "Gb": "F#", "Ab": "G#", "Bb": "A#"}

    clean = key.split()[0] if key else "C"
    is_minor = clean.endswith("m") and not clean.endswith("maj")
    root = clean[:-1] if is_minor else clean.replace("maj", "")
    root = flat_to_sharp.get(root, root)

    if root not in chromatic:
        root = "C"

    idx = chromatic.index(root)
    intervals = [0, 2, 3, 5, 7, 8, 10] if is_minor else [0, 2, 4, 5, 7, 9, 11]
    return [chromatic[(idx + i) % 12] for i in intervals]
