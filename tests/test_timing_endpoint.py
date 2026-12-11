import io

import numpy as np
import soundfile as sf
from fastapi.testclient import TestClient

from elevenx import api


def _wav_bytes():
    buffer = io.BytesIO()
    samples = (0.2 * np.sin(2 * np.pi * 220 * np.arange(800) / 8000)).astype(np.float32)
    sf.write(buffer, samples, 8000, format="WAV", subtype="PCM_16")
    return buffer.getvalue()


def test_timing_render_endpoint_returns_wav_and_metadata():
    response = TestClient(api.app).post(
        "/v1/render-timed",
        data={
            "syllables_json": '[{"bar":1,"beat":1.0,"syllable":"GEN","stress":"S"}]',
            "alignments_json": '[{"syllable":"GEN","start_sample":0,"end_sample":800}]',
            "bpm": "92",
        },
        files={"audio_file": ("dry.wav", _wav_bytes(), "audio/wav")},
    )
    assert response.status_code == 200
    assert response.headers["content-type"] == "audio/wav"
    assert response.headers["x-elevenx-timing-status"] == "rendered_from_explicit_alignment"
    assert response.headers["x-elevenx-timing-syllables"] == "1"
    decoded, sample_rate = sf.read(io.BytesIO(response.content), dtype="float32")
    assert sample_rate == 8000
    assert decoded.size == 800


def test_timing_render_endpoint_rejects_mismatched_alignment():
    response = TestClient(api.app).post(
        "/v1/render-timed",
        data={
            "syllables_json": '[{"bar":1,"beat":1.0,"syllable":"GEN"}]',
            "alignments_json": '[{"syllable":"WRONG","start_sample":0,"end_sample":800}]',
            "bpm": "92",
        },
        files={"audio_file": ("dry.wav", _wav_bytes(), "audio/wav")},
    )
    assert response.status_code == 422
    assert "does not match" in response.json()["detail"]
