import contextlib
import sys
import types

import numpy as np
import pytest

from elevenx.engine import ElevenXEngine
from elevenx.speakers import SpeakerEncoder


def _engine(tmp_path):
    config = tmp_path / "config.yaml"
    config.write_text(
        "audio:\n  sample_rate: 24000\n  reference_min_seconds: 3\n"
        "  reference_max_seconds: 30\n"
        "models:\n  device: cpu\n  language: en\n"
        "synthesis:\n  default_emotion: neutral\n  split_sentences: true\n"
        "  emotion_presets:\n    neutral: {temperature: 0.75, top_k: 50, top_p: 0.85, speed: 1.0}\n",
        encoding="utf-8",
    )
    return ElevenXEngine(config)


def _install_fake_torch(monkeypatch):
    fake = types.ModuleType("torch")
    fake.inference_mode = contextlib.nullcontext
    monkeypatch.setitem(sys.modules, "torch", fake)


def _install_stream_model(monkeypatch, chunks):
    calls = {}

    class Model:
        def get_conditioning_latents(self, **kwargs):
            calls["conditioning"] = kwargs
            return "latent", "speaker"

        def inference_stream(self, **kwargs):
            calls["stream"] = kwargs
            yield from chunks

    wrapper = types.SimpleNamespace(synthesizer=types.SimpleNamespace(tts_model=Model()))
    return wrapper, calls


def test_stream_yields_chunks_without_collecting_full_waveform(tmp_path, monkeypatch):
    _install_fake_torch(monkeypatch)
    monkeypatch.setattr(
        SpeakerEncoder, "read_reference",
        staticmethod(lambda *args, **kwargs: (np.zeros(48000, dtype=np.float32), 16000)),
    )
    wrapper, calls = _install_stream_model(
        monkeypatch, [np.array([0.1, 0.2], dtype=np.float32), np.array([0.3], dtype=np.float32)]
    )
    engine = _engine(tmp_path)
    engine._load_tts = lambda: wrapper

    stream = engine.synthesize_stream(" hello ", "reference.wav")
    first = next(stream)
    assert np.array_equal(first, np.array([0.1, 0.2], dtype=np.float32))
    assert calls["conditioning"] == {"audio_path": ["reference.wav"]}
    assert calls["stream"]["stream_chunk_size"] == 20
    assert np.allclose(list(stream)[0], np.array([0.3], dtype=np.float32))


def test_stream_rejects_non_finite_model_chunk(tmp_path, monkeypatch):
    _install_fake_torch(monkeypatch)
    monkeypatch.setattr(
        SpeakerEncoder, "read_reference",
        staticmethod(lambda *args, **kwargs: (np.zeros(48000, dtype=np.float32), 16000)),
    )
    wrapper, _ = _install_stream_model(
        monkeypatch, [np.array([np.nan], dtype=np.float32)]
    )
    engine = _engine(tmp_path)
    engine._load_tts = lambda: wrapper

    with pytest.raises(RuntimeError, match="non-finite"):
        list(engine.synthesize_stream("hello", "reference.wav"))


def test_stream_fails_closed_when_xtts_stream_api_is_unavailable(tmp_path, monkeypatch):
    monkeypatch.setattr(
        SpeakerEncoder, "read_reference",
        staticmethod(lambda *args, **kwargs: (np.zeros(48000, dtype=np.float32), 16000)),
    )
    engine = _engine(tmp_path)
    engine._load_tts = lambda: types.SimpleNamespace(synthesizer=types.SimpleNamespace(tts_model=object()))

    with pytest.raises(RuntimeError, match="does not expose"):
        list(engine.synthesize_stream("hello", "reference.wav"))
