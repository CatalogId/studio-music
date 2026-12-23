from typing import Optional
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from pydantic import BaseModel

from .abc_parser import parse_abc_metadata
from .engine import OUTPUT_DIR, _has_yue2_gpu, generate_plan, generate_song

app = FastAPI(title="Studio Music API (YuE2)", version="0.1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class PlanRequest(BaseModel):
    style: str
    lyrics: str
    cot: str = "full"
    seed: int = 42


class GenerateRequest(BaseModel):
    style: str
    lyrics: str
    abc: Optional[str] = None
    cot: str = "full"
    seed: int = 42


class ParseAbcRequest(BaseModel):
    abc: str


@app.get("/api/health")
def health():
    return {"status": "ok", "gpu_yue2_available": _has_yue2_gpu()}


@app.post("/api/plan")
def create_plan(req: PlanRequest):
    return generate_plan(style=req.style, lyrics=req.lyrics, cot=req.cot, seed=req.seed)


@app.post("/api/generate")
def create_song(req: GenerateRequest):
    return generate_song(
        style=req.style,
        lyrics=req.lyrics,
        abc=req.abc,
        cot=req.cot,
        seed=req.seed,
    )


@app.post("/api/parse-abc")
def parse_abc(req: ParseAbcRequest):
    return parse_abc_metadata(req.abc)


@app.get("/api/audio/{job_id}")
def get_audio(job_id: str):
    flac_path = OUTPUT_DIR / job_id / "audio.flac"
    if not flac_path.exists():
        raise HTTPException(status_code=404, detail="Audio file not found")
    return FileResponse(flac_path, media_type="audio/flac", filename=f"{job_id}.flac")
