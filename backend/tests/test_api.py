import os
import tempfile
import unittest
from pathlib import Path

from fastapi.testclient import TestClient

from app import engine
from app.main import app


class TestStudioMusicAPI(unittest.TestCase):
    def setUp(self):
        self._tmpdir = tempfile.TemporaryDirectory()
        self._orig_output = engine.OUTPUT_DIR
        self._orig_plans = engine.PLANS_DIR
        tmp_path = Path(self._tmpdir.name)
        engine.OUTPUT_DIR = tmp_path
        engine.PLANS_DIR = tmp_path / "plans"
        engine.PLANS_DIR.mkdir(parents=True, exist_ok=True)
        import app.main as main_mod
        main_mod.OUTPUT_DIR = tmp_path
        self.client = TestClient(app)

    def tearDown(self):
        import app.main as main_mod
        engine.OUTPUT_DIR = self._orig_output
        engine.PLANS_DIR = self._orig_plans
        main_mod.OUTPUT_DIR = self._orig_output
        self._tmpdir.cleanup()

    def test_health(self):
        res = self.client.get("/api/health")
        self.assertEqual(res.status_code, 200)
        data = res.json()
        self.assertEqual(data["status"], "ok")
        self.assertIn("gpu_yue2_available", data)
        self.assertEqual(data["supported_lengths"], ["short", "long"])
        self.assertIn("m-a-p/YuE2-Vae", data["supported_vaes"])

    def test_plan_and_generate_and_audio(self):
        plan_res = self.client.post(
            "/api/plan",
            json={"style": "pop", "lyrics": "Hello world", "cot": "full", "seed": 7, "length": "short"},
        )
        self.assertEqual(plan_res.status_code, 200)
        plan_data = plan_res.json()
        self.assertIn("plan_id", plan_data)
        self.assertIn("abc", plan_data)

        gen_res = self.client.post(
            "/api/generate",
            json={
                "style": "pop",
                "lyrics": "Hello world",
                "cot": "full",
                "seed": 7,
                "length": "short",
                "plan_id": plan_data["plan_id"],
            },
        )
        self.assertEqual(gen_res.status_code, 200)
        gen_data = gen_res.json()
        job_id = gen_data["job_id"]

        jobs_res = self.client.get("/api/jobs")
        self.assertEqual(jobs_res.status_code, 200)
        self.assertEqual(len(jobs_res.json()["jobs"]), 1)

        detail_res = self.client.get(f"/api/jobs/{job_id}")
        self.assertEqual(detail_res.status_code, 200)
        self.assertEqual(detail_res.json()["job_id"], job_id)

        audio_res = self.client.get(f"/api/audio/{job_id}")
        self.assertEqual(audio_res.status_code, 200)
        self.assertEqual(audio_res.headers["content-type"], "audio/wav")

    def test_validation_error_abc_with_cot_off(self):
        res = self.client.post(
            "/api/generate",
            json={"style": "pop", "lyrics": "Hi", "abc": "X:1\nK:C\nC4|", "cot": "off"},
        )
        self.assertEqual(res.status_code, 400)


if __name__ == "__main__":
    unittest.main()
