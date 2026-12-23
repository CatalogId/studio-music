import os
import uuid
from pathlib import Path
from typing import Optional

from .abc_parser import parse_abc_metadata

OUTPUT_DIR = Path(os.environ.get("STUDIO_OUTPUT_DIR", "outputs"))
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)


def _has_yue2_gpu() -> bool:
    try:
        import torch
        import yue2  # noqa: F401
        return torch.cuda.is_available()
    except ImportError:
        return False


def generate_plan(style: str, lyrics: str, cot: str = "full", seed: int = 42) -> dict:
    """Generate an editable ABC score plan using YuE2Pipeline if GPU is available, else demo."""
    if _has_yue2_gpu():
        from yue2 import YuE2Pipeline
        with YuE2Pipeline.from_pretrained("m-a-p/YuE2-3B", device="cuda") as pipe:
            plan = pipe.plan(style=style, lyrics=lyrics, cot=cot, seed=seed)
            abc_text = getattr(plan, "abc", "") or ""
            return {
                "mode": "yue2-gpu",
                "abc": abc_text,
                "metadata": parse_abc_metadata(abc_text),
            }

    # Demo / CPU fallback ABC generation
    demo_abc = f"""X:1
T:{(lyrics.splitlines()[0][:32] if lyrics.strip() else "Studio Music Demo")}
M:4/4
L:1/8
Q:1/4=110
K:C
"C"C2 E2 G2 E2 | "Am"A2 G2 E2 C2 | "F"F2 A2 c2 A2 | "G"G4 z4 |
"C"E2 G2 c2 G2 | "Am"A2 c2 e2 c2 | "Dm"d2 c2 B2 A2 | "G"G6 z2 |
"""
    return {
        "mode": "demo-cpu",
        "abc": demo_abc,
        "metadata": parse_abc_metadata(demo_abc),
    }


def generate_song(
    style: str,
    lyrics: str,
    abc: Optional[str] = None,
    cot: str = "full",
    seed: int = 42,
) -> dict:
    """Generate a full song (audio + ABC score) using YuE2Pipeline or demo mode."""
    job_id = uuid.uuid4().hex[:10]
    job_dir = OUTPUT_DIR / job_id
    job_dir.mkdir(parents=True, exist_ok=True)

    if _has_yue2_gpu():
        from yue2 import YuE2Pipeline
        with YuE2Pipeline.from_pretrained("m-a-p/YuE2-3B", device="cuda") as pipe:
            kwargs = {"style": style, "lyrics": lyrics, "cot": cot, "seed": seed}
            if abc:
                kwargs["abc"] = abc
            song = pipe(**kwargs)
            song.save_artifacts(str(job_dir))
            score_path = job_dir / "score.abc"
            final_abc = score_path.read_text(encoding="utf-8") if score_path.exists() else (abc or "")
            return {
                "job_id": job_id,
                "mode": "yue2-gpu",
                "abc": final_abc,
                "metadata": parse_abc_metadata(final_abc),
                "audio_url": f"/api/audio/{job_id}",
            }

    plan_res = generate_plan(style=style, lyrics=lyrics, cot=cot, seed=seed)
    final_abc = abc if abc else plan_res["abc"]
    return {
        "job_id": job_id,
        "mode": "demo-cpu",
        "abc": final_abc,
        "metadata": parse_abc_metadata(final_abc),
        "audio_url": None,
    }
