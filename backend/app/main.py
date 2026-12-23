from typing import Optional
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from pydantic import BaseModel

from .abc_parser import parse_abc_metadata
from .engine import (
    OUTPUT_DIR,
    VALID_LENGTHS,
    VALID_VAES,
    _has_yue2_gpu,
    generate_plan,
    generate_song,
    get_job,
    list_jobs,
)

app = FastAPI(title="Studio Music API (YuE2)", version="0.1.6")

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
    length: str = "short"
    cfg_scale: Optional[float] = None
    vae: str = "m-a-p/YuE2-Vae"


class GenerateRequest(BaseModel):
    style: str
    lyrics: str
    abc: Optional[str] = None
    cot: str = "full"
    seed: int = 42
    length: str = "short"
    cfg_scale: Optional[float] = None
    vae: str = "m-a-p/YuE2-Vae"
    plan_id: Optional[str] = None


class ParseAbcRequest(BaseModel):
    abc: str


@app.get("/api/health")
def health():
    return {
        "status": "ok",
        "gpu_yue2_available": _has_yue2_gpu(),
        "supported_lengths": list(VALID_LENGTHS),
        "supported_vaes": list(VALID_VAES),
    }


@app.post("/api/plan")
def create_plan(req: PlanRequest):
    try:
        return generate_plan(
            style=req.style,
            lyrics=req.lyrics,
            cot=req.cot,
            seed=req.seed,
            length=req.length,
            cfg_scale=req.cfg_scale,
            vae=req.vae,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.post("/api/generate")
def create_song(req: GenerateRequest):
    try:
        return generate_song(
            style=req.style,
            lyrics=req.lyrics,
            abc=req.abc,
            cot=req.cot,
            seed=req.seed,
            length=req.length,
            cfg_scale=req.cfg_scale,
            vae=req.vae,
            plan_id=req.plan_id,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@app.post("/api/parse-abc")
def parse_abc(req: ParseAbcRequest):
    return parse_abc_metadata(req.abc)


@app.get("/api/jobs")
def get_jobs():
    return {"jobs": list_jobs()}


@app.get("/api/jobs/{job_id}")
def get_job_detail(job_id: str):
    job = get_job(job_id)
    if job is None:
        raise HTTPException(status_code=404, detail="Job not found")
    return job


@app.get("/api/audio/{job_id}")
def get_audio(job_id: str):
    job_dir = OUTPUT_DIR / job_id
    flac_path = job_dir / "audio.flac"
    if flac_path.exists():
        return FileResponse(flac_path, media_type="audio/flac", filename=f"{job_id}.flac")
    wav_path = job_dir / "audio.wav"
    if wav_path.exists():
        return FileResponse(wav_path, media_type="audio/wav", filename=f"{job_id}.wav")
    raise HTTPException(status_code=404, detail="Audio file not found")
