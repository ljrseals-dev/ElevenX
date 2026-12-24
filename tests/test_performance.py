import pytest

from elevenx.performance import CadenceVector, PerformanceDirective, PerformanceStyle


def test_biggieflow_cadence_vector_uses_six_field_contract():
    vector = CadenceVector.from_mapping({
        "swing_8th": 0.24,
        "swing_16th": 0.12,
        "anacrusis_prob": 0.7,
        "cross_bar_span": 3,
        "rhyme_pair_beat": 2.5,
        "unstressed_accent": 0.35,
    })
    assert vector.to_dict() == {
        "swing_8th": 0.24,
        "swing_16th": 0.12,
        "anacrusis_prob": 0.7,
        "cross_bar_span": 3,
        "rhyme_pair_beat": 2.5,
        "unstressed_accent": 0.35,
    }


@pytest.mark.parametrize(
    "payload",
    [
        {"swing_8th": 0.61},
        {"swing_16th": 0.51},
        {"anacrusis_prob": -0.1},
        {"cross_bar_span": 4},
        {"rhyme_pair_beat": 3.0},
        {"unstressed_accent": 1.1},
        {"unknown_field": 1},
    ],
)
def test_invalid_cadence_metadata_is_rejected(payload):
    with pytest.raises(ValueError):
        CadenceVector.from_mapping(payload)


def test_performance_styles_select_existing_sampling_presets():
    assert PerformanceDirective(style=PerformanceStyle.REFLECTIVE).suggested_emotion.value == "empathetic"
    assert PerformanceDirective(style=PerformanceStyle.FORCEFUL).suggested_emotion.value == "aggressive"
    assert PerformanceDirective(style=PerformanceStyle.INSPIRATIONAL).suggested_emotion.value == "confident"


def test_directive_validates_profile_and_tempo():
    with pytest.raises(ValueError, match="Unknown character voice profile"):
        PerformanceDirective(profile_id="not-a-real-profile")
    with pytest.raises(ValueError, match="bpm"):
        PerformanceDirective(bpm=300)


def test_response_metadata_marks_cadence_as_metadata_only():
    directive = PerformanceDirective(
        style=PerformanceStyle.FORCEFUL,
        profile_id="memphis-middle_adult-masculine-everyday",
        cadence=CadenceVector(),
        bpm=92,
    )
    headers = directive.response_headers()
    assert headers["X-ElevenX-Performance-Style"] == "forceful"
    assert headers["X-ElevenX-Cadence-Status"] == "metadata_only"
    assert headers["X-ElevenX-Tempo-BPM"] == "92"
    assert "swing_8th" in headers["X-ElevenX-Cadence-Vector"]


def test_api_accepts_and_returns_biggieflow_performance_metadata(monkeypatch):
    from fastapi.testclient import TestClient
    from elevenx import api

    captured = {}

    class FakeEngine:
        def synthesize(self, text, reference_audio, language, emotion):
            captured["emotion"] = emotion
            return object()

        def save_wav(self, result, output_path):
            from pathlib import Path
            path = Path(output_path)
            path.write_bytes(b"RIFF-test-wav")
            return path

    monkeypatch.setattr(api, "get_engine", lambda: FakeEngine())
    response = TestClient(api.app).post(
        "/v1/synthesize",
        data={
            "text": "GENIUS",
            "language": "en",
            "performance_style": "forceful",
            "profile_id": "memphis-middle_adult-masculine-everyday",
            "cadence_vector": (
                '{"swing_8th":0.2,"swing_16th":0.1,"anacrusis_prob":0.6,'
                '"cross_bar_span":2,"rhyme_pair_beat":4.5,"unstressed_accent":0.4}'
            ),
            "bpm": "92",
            "consent": "true",
        },
        files={"reference_audio": ("reference.wav", b"fake reference", "audio/wav")},
    )
    assert response.status_code == 200
    assert captured["emotion"] == "aggressive"
    assert response.headers["x-elevenx-performance-style"] == "forceful"
    assert response.headers["x-elevenx-cadence-status"] == "metadata_only"
    assert response.headers["x-elevenx-tempo-bpm"] == "92"
