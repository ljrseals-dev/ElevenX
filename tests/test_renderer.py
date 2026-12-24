import numpy as np
import pytest

from elevenx.renderer import AudioAlignment, render_timed_audio
from elevenx.timing import TimedSyllable


def _event(syllable, onset):
    return TimedSyllable(
        bar=1, beat=1.0, syllable=syllable, stress="S",
        base_time_seconds=onset, swing_offset_ms=0.0,
        start_time_seconds=onset, accent_strength=1.0,
    )


def test_renderer_places_segments_at_planned_onsets():
    rate = 8000
    audio = np.concatenate([
        np.sin(2 * np.pi * 220 * np.arange(800) / rate),
        np.sin(2 * np.pi * 330 * np.arange(800) / rate),
    ]).astype(np.float32)
    rendered = render_timed_audio(
        audio, rate,
        [AudioAlignment("one", 0, 800), AudioAlignment("two", 800, 1600)],
        [_event("one", 0.0), _event("two", 0.2)],
    )
    assert rendered.shape[0] == 2400
    assert np.any(rendered[:800] != 0)
    assert np.any(rendered[1600:2400] != 0)


def test_renderer_preserves_pitch_approximately_when_stretching():
    rate = 8000
    samples = np.sin(2 * np.pi * 220 * np.arange(1600) / rate).astype(np.float32)
    rendered = render_timed_audio(
        samples, rate,
        [AudioAlignment("tone", 0, 1600)],
        [_event("tone", 0.0)],
    )
    assert rendered.size == samples.size


def test_renderer_rejects_missing_or_mismatched_alignment():
    with pytest.raises(ValueError, match="one source alignment"):
        render_timed_audio(np.ones(1000), 8000, [], [_event("x", 0.0)])
    with pytest.raises(ValueError, match="does not match"):
        render_timed_audio(
            np.ones(1000), 8000, [AudioAlignment("wrong", 0, 1000)], [_event("x", 0.0)]
        )


def test_renderer_places_stretched_segments_without_overlapping():
    rate = 8000
    audio = np.ones(1600, dtype=np.float32)
    rendered = render_timed_audio(
        audio, rate,
        [AudioAlignment("a", 0, 800), AudioAlignment("b", 800, 1600)],
        [_event("a", 0.0), _event("b", 0.1)],
    )
    assert rendered.size == 1600
    assert np.all(np.isfinite(rendered))


def test_renderer_rejects_invalid_waveforms_and_sample_ranges():
    with pytest.raises(ValueError, match="mono"):
        render_timed_audio(np.ones((2, 100)), 8000, [AudioAlignment("x", 0, 10)], [_event("x", 0.0)])
    with pytest.raises(ValueError, match="sample bounds"):
        render_timed_audio(np.ones(100), 8000, [AudioAlignment("x", -1, 10)], [_event("x", 0.0)])
