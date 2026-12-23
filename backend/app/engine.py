import json
import math
import os
import re
import struct
import time
import uuid
import wave
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, List, Optional

from .abc_parser import parse_abc_metadata

OUTPUT_DIR = Path(os.environ.get("STUDIO_OUTPUT_DIR", "outputs"))
PLANS_DIR = OUTPUT_DIR / "plans"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
PLANS_DIR.mkdir(parents=True, exist_ok=True)

VALID_COT = ("full", "melody", "off")
VALID_LENGTHS = ("short", "long")
VALID_VAES = ("m-a-p/YuE2-Vae", "m-a-p/YuE2-Vae-legacy")

_NOTE_SEMITONES = {
    "C": 0, "D": 2, "E": 4, "F": 5, "G": 7, "A": 9, "B": 11,
}


def _has_yue2_gpu() -> bool:
    try:
        import torch
        import yue2  # noqa: F401
        return torch.cuda.is_available()
    except ImportError:
        return False


def _validate_params(
    cot: str = "full",
    abc: Optional[str] = None,
    length: str = "short",
    vae: str = "m-a-p/YuE2-Vae",
    cfg_scale: Optional[float] = None,
) -> None:
    if cot not in VALID_COT:
        raise ValueError(f"Invalid cot '{cot}'. Must be one of {VALID_COT}.")
    if abc is not None and abc.strip() and cot not in ("full", "melody"):
        raise ValueError("Supplying 'abc' requires cot to be 'full' or 'melody'.")
    if length not in VALID_LENGTHS:
        raise ValueError(f"Invalid length '{length}'. Must be one of {VALID_LENGTHS}.")
    if vae not in VALID_VAES:
        raise ValueError(f"Invalid vae '{vae}'. Must be one of {VALID_VAES}.")
    if cfg_scale is not None and cfg_scale <= 0:
        raise ValueError("cfg_scale must be positive.")


def _strip_chords(abc_text: str) -> str:
    return re.sub(r'"[A-G][#b]?[^"]*"', "", abc_text)


def _build_demo_abc(
    style: str,
    lyrics: str,
    length: str = "short",
    cot: str = "full",
    seed: int = 42,
) -> str:
    """Build a structured ABC score for short (~10 bars) or long (~28 bars) demo songs."""
    if cot == "off":
        return ""

    first_line = lyrics.splitlines()[0].strip() if lyrics.strip() else ""
    title = (first_line[:36] if first_line else f"Studio Music {length.title()} Demo")
    bpm = 104 + (abs(seed) % 24)
    key = "Am" if "minor" in style.lower() or "sad" in style.lower() else "C"

    short_sections = [
        ("Verse", [
            '"C"E2 G2 A2 G2 | "Am"E2 C2 E2 G2 | "F"A2 c2 A2 F2 | "G"G4 E2 D2 |',
            '"C"C2 E2 G2 E2 | "Am"A2 G2 E2 C2 | "Dm"D2 F2 A2 F2 | "G"G6 z2 |',
        ]),
        ("Chorus", [
            '"C"c2 G2 E2 G2 | "F"A2 c2 d2 c2 | "Am"e2 c2 A2 c2 | "G"G6 z2 |',
        ]),
    ]

    # Wait: short = 12 bars (8 Verse + 4 Chorus)
    if length == "short":
        sections = short_sections
    else:
        # long = 28 bars: Intro(4) + Verse 1(4) + Chorus(4) + Verse 2(4) + Bridge(4) + Chorus(4) + Outro(4)
        sections = [
            ("Intro", [
                '"C"C4 E4 | "Am"A4 E4 | "F"F4 A4 | "G"G6 z2 |',
            ]),
            ("Verse 1", [
                '"C"E2 G2 A2 G2 | "Am"E2 C2 E2 G2 | "F"A2 c2 A2 F2 | "G"G4 E2 D2 |',
            ]),
            ("Chorus", [
                '"C"c2 G2 E2 G2 | "F"A2 c2 d2 c2 | "Am"e2 c2 A2 c2 | "G"G6 z2 |',
            ]),
            ("Verse 2", [
                '"C"G2 E2 C2 E2 | "Am"A2 E2 C2 E2 | "F"F2 A2 c2 A2 | "G"B2 A2 G4 |',
            ]),
            ("Bridge", [
                '"Dm"d2 c2 B2 A2 | "Am"c2 B2 A2 E2 | "F"F2 A2 c2 e2 | "G"d6 z2 |',
            ]),
            ("Chorus", [
                '"C"c2 G2 E2 G2 | "F"A2 c2 d2 c2 | "Am"e2 c2 A2 c2 | "G"G6 z2 |',
            ]),
            ("Outro", [
                '"F"A2 F2 C2 F2 | "C"E2 G2 c2 G2 | "G"G2 D2 B,2 D2 | "C"C8 |',
            ]),
        ]

    vocal_lines = [f"X:1", f"T:{title}", "M:4/4", "L:1/8", f"Q:1/4={bpm}", f"K:{key}", "V:Vocal"]
    for name, lines in sections:
        vocal_lines.append(f"% {name}")
        for line in lines:
            vocal_lines.append(line if cot == "full" else _strip_chords(line))

    ins_lines = ["V:Ins"]
    for name, lines in sections:
        ins_lines.append(f"% {name}")
        for _ in lines:
            ins_lines.append("C2 G2 C2 G2 | A,2 E2 A,2 E2 | F,2 C2 F,2 C2 | G,2 D2 G,4 |")

    return "\n".join(vocal_lines + ins_lines) + "\n"


def _abc_note_to_freq(token: str) -> float:
    """Convert a simple ABC note token like C, c, e, G, to Hz (returns 0 for rests)."""
    if not token or token[0] in ("z", "Z"):
        return 0.0
    m = re.match(r"^([_^=]?[A-Ga-g][,']*)", token)
    if not m:
        return 0.0
    raw = m.group(1)
    acc = 0
    idx = 0
    if raw[0] == "^":
        acc = 1
        idx = 1
    elif raw[0] == "_":
        acc = -1
        idx = 1
    elif raw[0] == "=":
        idx = 1

    letter = raw[idx]
    octave = 4 if letter.isupper() else 5
    semitone = _NOTE_SEMITONES.get(letter.upper(), 0) + acc
    for ch in raw[idx + 1:]:
        if ch == "'":
            octave += 1
        elif ch == ",":
            octave -= 1
    midi = (octave + 1) * 12 + semitone
    return 440.0 * (2.0 ** ((midi - 69) / 12.0))


def _synthesize_demo_wav(
    wav_path: Path,
    abc_text: str,
    length: str = "short",
    sample_rate: int = 22050,
) -> float:
    """Synthesize a real playable mono 16-bit PCM WAV file using pure Python stdlib."""
    # Parse simple melody notes from Vocal voice (or fallback arpeggio)
    tokens: List[tuple[float, float]] = []
    in_vocal = True
    for line in abc_text.splitlines():
        stripped = line.strip()
        if not stripped or stripped.startswith(("%", "X:", "T:", "M:", "L:", "Q:", "K:", "w:")):
            continue
        if stripped.startswith("V:"):
            in_vocal = "vocal" in stripped.lower()
            continue
        if not in_vocal:
            continue
        clean = re.sub(r'"[^"]*"', "", stripped)
        for m in re.finditer(r"([_^=]?[A-Ga-gzZ][,']*)(\d*)", clean):
            freq = _abc_note_to_freq(m.group(1))
            dur_units = int(m.group(2)) if m.group(2) else 1
            tokens.append((freq, max(1, min(dur_units, 8)) * 0.22))

    if not tokens:
        # Fallback simple C-major progression
        prog = [261.63, 329.63, 392.00, 329.63, 220.00, 261.63, 329.63, 261.63]
        repeats = 4 if length == "short" else 10
        tokens = [(f, 0.28) for f in prog * repeats]

    # Cap duration slightly so CPU fallback stays snappy
    max_seconds = 14.0 if length == "short" else 30.0
    total_samples = 0
    max_samples = int(max_seconds * sample_rate)

    with wave.open(str(wav_path), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sample_rate)

        frames = bytearray()
        for freq, dur in tokens:
            n_samples = int(dur * sample_rate)
            if total_samples + n_samples > max_samples:
                n_samples = max_samples - total_samples
            if n_samples <= 0:
                break

            attack = max(1, int(0.015 * sample_rate))
            release = max(1, int(0.04 * sample_rate))
            for i in range(n_samples):
                if freq <= 0:
                    sample = 0.0
                else:
                    t = (total_samples + i) / sample_rate
                    # Soft fundamental + gentle 2nd harmonic + bass drone
                    val = (
                        0.60 * math.sin(2.0 * math.pi * freq * t)
                        + 0.18 * math.sin(2.0 * math.pi * (freq * 2.0) * t)
                        + 0.12 * math.sin(2.0 * math.pi * (freq * 0.5) * t)
                    )
                    env = 1.0
                    if i < attack:
                        env = i / attack
                    elif i > n_samples - release:
                        env = (n_samples - i) / release
                    sample = val * env * 0.45

                int_sample = max(-32767, min(32767, int(sample * 32767)))
                frames += struct.pack("<h", int_sample)

            total_samples += n_samples
            if total_samples >= max_samples:
                break

        wf.writeframes(frames)

    return round(total_samples / sample_rate, 3)


def generate_plan(
    style: str,
    lyrics: str,
    cot: str = "full",
    seed: int = 42,
    length: str = "short",
    cfg_scale: Optional[float] = None,
    vae: str = "m-a-p/YuE2-Vae",
) -> dict:
    """Generate and persist an editable ABC score plan using YuE2Pipeline or demo fallback."""
    _validate_params(cot=cot, length=length, vae=vae, cfg_scale=cfg_scale)
    t0 = time.perf_counter()

    plan_id = uuid.uuid4().hex[:10]
    plan_dir = PLANS_DIR / plan_id
    plan_dir.mkdir(parents=True, exist_ok=True)

    settings = {
        "style": style,
        "lyrics": lyrics,
        "cot": cot,
        "seed": seed,
        "length": length,
        "cfg_scale": cfg_scale,
        "vae": vae,
    }

    if _has_yue2_gpu():
        from yue2 import YuE2Pipeline
        with YuE2Pipeline.from_pretrained("m-a-p/YuE2-3B", device="cuda", vae=vae) as pipe:
            kwargs = {"style": style, "lyrics": lyrics, "cot": cot, "seed": seed}
            if cfg_scale is not None:
                kwargs["cfg_scale"] = cfg_scale
            plan = pipe.plan(**kwargs)
            plan.save(str(plan_dir))
            score_path = plan_dir / "score.abc"
            abc_text = score_path.read_text(encoding="utf-8") if score_path.exists() else (getattr(plan, "abc", "") or "")
            if not score_path.exists():
                score_path.write_text(abc_text, encoding="utf-8")
            mode = "yue2-gpu"
    else:
        abc_text = _build_demo_abc(style=style, lyrics=lyrics, length=length, cot=cot, seed=seed)
        (plan_dir / "score.abc").write_text(abc_text, encoding="utf-8")
        mode = "demo-cpu"

    metadata = parse_abc_metadata(abc_text)
    elapsed_ms = round((time.perf_counter() - t0) * 1000, 1)
    plan_meta = {
        "plan_id": plan_id,
        "mode": mode,
        "length": length,
        "settings": settings,
        "metadata": metadata,
        "timings": {"plan_ms": elapsed_ms},
        "created_at": datetime.now(timezone.utc).isoformat(),
    }
    (plan_dir / "plan_meta.json").write_text(json.dumps(plan_meta, indent=2), encoding="utf-8")

    return {
        "plan_id": plan_id,
        "mode": mode,
        "length": length,
        "abc": abc_text,
        "metadata": metadata,
        "timings": plan_meta["timings"],
    }


def generate_song(
    style: str,
    lyrics: str,
    abc: Optional[str] = None,
    cot: str = "full",
    seed: int = 42,
    length: str = "short",
    cfg_scale: Optional[float] = None,
    vae: str = "m-a-p/YuE2-Vae",
    plan_id: Optional[str] = None,
) -> dict:
    """Generate a full song (audio + ABC score + result.json) using YuE2Pipeline or demo fallback."""
    _validate_params(cot=cot, abc=abc, length=length, vae=vae, cfg_scale=cfg_scale)
    t0 = time.perf_counter()

    job_id = uuid.uuid4().hex[:10]
    job_dir = OUTPUT_DIR / job_id
    job_dir.mkdir(parents=True, exist_ok=True)

    settings = {
        "style": style,
        "lyrics": lyrics,
        "cot": cot,
        "seed": seed,
        "length": length,
        "cfg_scale": cfg_scale,
        "vae": vae,
        "plan_id": plan_id,
        "has_custom_abc": bool(abc and abc.strip()),
    }

    truncated = False
    audio_file = "audio.wav"
    duration_sec = 0.0

    if _has_yue2_gpu():
        from yue2 import SymbolicPlan, YuE2Pipeline
        with YuE2Pipeline.from_pretrained("m-a-p/YuE2-3B", device="cuda", vae=vae) as pipe:
            if plan_id:
                plan_dir = PLANS_DIR / plan_id
                if not plan_dir.exists():
                    raise FileNotFoundError(f"Plan '{plan_id}' not found in {PLANS_DIR}.")
                restored = SymbolicPlan.load(str(plan_dir))
                semantic = pipe.generate_semantic(restored)
                latents = pipe.synthesize(semantic)
                audio = pipe.decode(latents)
                import soundfile as sf
                audio_file = "audio.flac"
                sf.write(str(job_dir / audio_file), audio, 48000)
                score_src = plan_dir / "score.abc"
                final_abc = score_src.read_text(encoding="utf-8") if score_src.exists() else ""
                (job_dir / "score.abc").write_text(final_abc, encoding="utf-8")
            else:
                kwargs = {"style": style, "lyrics": lyrics, "cot": cot, "seed": seed}
                if abc:
                    kwargs["abc"] = abc
                if cfg_scale is not None:
                    kwargs["cfg_scale"] = cfg_scale
                song = pipe(**kwargs)
                song.save_artifacts(str(job_dir))
                truncated = bool(getattr(song, "truncated", False))
                audio_file = "audio.flac" if (job_dir / "audio.flac").exists() else "audio.wav"
                score_path = job_dir / "score.abc"
                final_abc = score_path.read_text(encoding="utf-8") if score_path.exists() else (abc or "")
        mode = "yue2-gpu"
    else:
        if plan_id:
            plan_dir = PLANS_DIR / plan_id
            if not plan_dir.exists():
                raise FileNotFoundError(f"Plan '{plan_id}' not found in {PLANS_DIR}.")
            score_src = plan_dir / "score.abc"
            final_abc = score_src.read_text(encoding="utf-8") if score_src.exists() else ""
        elif abc and abc.strip():
            final_abc = abc
        else:
            final_abc = _build_demo_abc(style=style, lyrics=lyrics, length=length, cot=cot, seed=seed)

        (job_dir / "score.abc").write_text(final_abc, encoding="utf-8")
        audio_file = "audio.wav"
        duration_sec = _synthesize_demo_wav(job_dir / audio_file, final_abc, length=length)
        mode = "demo-cpu"

    metadata = parse_abc_metadata(final_abc)
    elapsed_ms = round((time.perf_counter() - t0) * 1000, 1)
    result = {
        "job_id": job_id,
        "plan_id": plan_id,
        "mode": mode,
        "length": length,
        "truncated": truncated,
        "audio_file": audio_file,
        "audio_url": f"/api/audio/{job_id}",
        "duration_sec": duration_sec,
        "settings": settings,
        "metadata": metadata,
        "timings": {"total_ms": elapsed_ms},
        "created_at": datetime.now(timezone.utc).isoformat(),
    }
    (job_dir / "result.json").write_text(json.dumps(result, indent=2), encoding="utf-8")

    return {
        **result,
        "abc": final_abc,
    }


def list_jobs() -> List[Dict]:
    """List saved generation jobs sorted newest first."""
    jobs: List[Dict] = []
    if not OUTPUT_DIR.exists():
        return jobs
    for entry in OUTPUT_DIR.iterdir():
        if not entry.is_dir() or entry.name == "plans":
            continue
        result_path = entry / "result.json"
        if not result_path.exists():
            continue
        try:
            data = json.loads(result_path.read_text(encoding="utf-8"))
            jobs.append(data)
        except (OSError, json.JSONDecodeError):
            continue
    jobs.sort(key=lambda j: j.get("created_at", ""), reverse=True)
    return jobs


def get_job(job_id: str) -> Optional[Dict]:
    """Load a single job result (including score.abc) by job_id."""
    job_dir = OUTPUT_DIR / job_id
    result_path = job_dir / "result.json"
    if not result_path.exists():
        return None
    data = json.loads(result_path.read_text(encoding="utf-8"))
    score_path = job_dir / "score.abc"
    data["abc"] = score_path.read_text(encoding="utf-8") if score_path.exists() else ""
    return data
