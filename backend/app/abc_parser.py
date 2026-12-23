import re
from typing import Dict, List


def parse_abc_metadata(abc_text: str) -> Dict:
    """Extract key/scale, tempo, meter, title, and chord progression from ABC notation."""
    title = "Untitled"
    key = "C"
    meter = "4/4"
    tempo = "120"
    chords: List[str] = []

    for line in abc_text.splitlines():
        stripped = line.strip()
        if stripped.startswith("T:"):
            title = stripped[2:].strip()
        elif stripped.startswith("K:"):
            key = stripped[2:].strip()
        elif stripped.startswith("M:"):
            meter = stripped[2:].strip()
        elif stripped.startswith("Q:"):
            tempo = stripped[2:].strip()
        elif not stripped.startswith(("X:", "L:", "V:", "w:", "%")) and stripped:
            # Extract quoted chord symbols like "Am" or "G7"
            found = re.findall(r'"([A-G][#b]?[^"]*)"', stripped)
            for c in found:
                if c not in chords:
                    chords.append(c)

    scale_notes = _infer_scale_notes(key)
    return {
        "title": title,
        "key": key,
        "meter": meter,
        "tempo": tempo,
        "chords": chords,
        "scale_notes": scale_notes,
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
