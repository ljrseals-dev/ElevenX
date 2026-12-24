"""Pitch-preserving, alignment-driven timing renderer.

The renderer requires explicit source sample boundaries for each syllable.
It does not perform speech recognition or forced alignment. Timing plans are
consumed as target onset times; audio is stretched per syllable with a
phase-vocoder implementation based on scipy.signal.
"""
from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Sequence

import numpy as np
from scipy.signal import istft, stft

from .timing import TimedSyllable


@dataclass(frozen=True)
class AudioAlignment:
    """Source waveform boundaries for one already-aligned syllable."""

    syllable: str
    start_sample: int
    end_sample: int


def _validate_alignment(
    audio: np.ndarray,
    sample_rate: int,
    alignments: Sequence[AudioAlignment],
    plan: Sequence[TimedSyllable],
) -> np.ndarray:
    waveform = np.asarray(audio, dtype=np.float32)
    if waveform.ndim != 1:
        raise ValueError("audio must be a mono, one-dimensional waveform")
    if waveform.size == 0 or not np.isfinite(waveform).all():
        raise ValueError("audio must be non-empty and finite")
    if isinstance(sample_rate, bool) or not isinstance(sample_rate, int) or sample_rate <= 0:
        raise ValueError("sample_rate must be a positive integer")
    if not alignments or len(alignments) != len(plan):
        raise ValueError("one source alignment is required for every planned syllable")

    previous_end = 0
    for index, (alignment, event) in enumerate(zip(alignments, plan)):
        if not isinstance(alignment, AudioAlignment):
            raise ValueError(f"alignments[{index}] must be an AudioAlignment")
        if alignment.syllable != event.syllable:
            raise ValueError(f"alignments[{index}] syllable does not match timing plan")
        if (
            isinstance(alignment.start_sample, bool)
            or isinstance(alignment.end_sample, bool)
            or not isinstance(alignment.start_sample, int)
            or not isinstance(alignment.end_sample, int)
        ):
            raise ValueError(f"alignments[{index}] sample bounds must be integers")
        if not 0 <= alignment.start_sample < alignment.end_sample <= waveform.size:
            raise ValueError(f"alignments[{index}] has invalid sample bounds")
        if alignment.start_sample < previous_end:
            raise ValueError("source alignments must be ordered and non-overlapping")
        previous_end = alignment.end_sample
    for index, event in enumerate(plan):
        if not math.isfinite(event.start_time_seconds) or event.start_time_seconds < 0:
            raise ValueError(f"plan[{index}] has an invalid target onset")
        if index and event.start_time_seconds <= plan[index - 1].start_time_seconds:
            raise ValueError("target syllable onsets must be strictly increasing")
    return waveform


def _phase_vocoder_stretch(
    samples: np.ndarray,
    rate: float,
    *,
    n_fft: int = 1024,
    hop_length: int = 256,
) -> np.ndarray:
    """Change duration by rate while approximately preserving spectral pitch."""
    if not 0.5 <= rate <= 2.0:
        raise ValueError("per-syllable stretch ratio must be between 0.5 and 2.0")
    if samples.size < 64 or math.isclose(rate, 1.0, abs_tol=1e-6):
        if math.isclose(rate, 1.0, abs_tol=1e-6):
            return samples.astype(np.float32, copy=True)
        raise ValueError("syllable segment is too short for phase-vocoder processing")

    n_fft = min(n_fft, 2 ** int(math.floor(math.log2(samples.size))))
    n_fft = max(64, n_fft)
    hop_length = min(hop_length, n_fft // 4)
    _, _, spectrum = stft(
        samples.astype(np.float64),
        nperseg=n_fft,
        noverlap=n_fft - hop_length,
        boundary="zeros",
        padded=True,
    )
    time_steps = np.arange(0, spectrum.shape[1] - 1, rate, dtype=np.float64)
    phase_advance = 2.0 * np.pi * hop_length * np.arange(spectrum.shape[0]) / n_fft
    phase_accumulator = np.angle(spectrum[:, 0])
    output = np.empty((spectrum.shape[0], len(time_steps)), dtype=np.complex128)

    for column, step in enumerate(time_steps):
        left = int(math.floor(step))
        alpha = step - left
        first = spectrum[:, left]
        second = spectrum[:, left + 1]
        magnitude = (1.0 - alpha) * np.abs(first) + alpha * np.abs(second)
        output[:, column] = magnitude * np.exp(1j * phase_accumulator)

        delta = np.angle(second) - np.angle(first) - phase_advance
        delta -= 2.0 * np.pi * np.round(delta / (2.0 * np.pi))
        phase_accumulator += phase_advance + delta

    _, stretched = istft(
        output,
        nperseg=n_fft,
        noverlap=n_fft - hop_length,
        input_onesided=True,
        boundary=True,
    )
    target_length = max(1, int(round(samples.size / rate)))
    stretched = np.asarray(stretched, dtype=np.float32)
    if stretched.size < target_length:
        stretched = np.pad(stretched, (0, target_length - stretched.size))
    return stretched[:target_length]


def render_timed_audio(
    audio: np.ndarray,
    sample_rate: int,
    alignments: Sequence[AudioAlignment],
    timing_plan: Sequence[TimedSyllable],
    *,
    max_duration_seconds: float = 120.0,
) -> np.ndarray:
    """Render aligned syllables at planned onsets using bounded phase-vocoder stretch.

    The duration of each syllable is the interval to the next planned onset.
    The final syllable retains its source duration. Any onset gap remains silent.
    This is an opt-in renderer; the XTTS synthesis path is unchanged.
    """
    waveform = _validate_alignment(audio, sample_rate, alignments, timing_plan)
    if not math.isfinite(max_duration_seconds) or max_duration_seconds <= 0:
        raise ValueError("max_duration_seconds must be positive and finite")

    placements: list[tuple[int, np.ndarray]] = []
    final_end = 0
    for index, (alignment, event) in enumerate(zip(alignments, timing_plan)):
        source = waveform[alignment.start_sample:alignment.end_sample]
        target_start = int(round(event.start_time_seconds * sample_rate))
        if index + 1 < len(timing_plan):
            next_start = int(round(timing_plan[index + 1].start_time_seconds * sample_rate))
            target_length = next_start - target_start
            if target_length <= 0:
                raise ValueError("target syllable intervals must have positive duration")
        else:
            target_length = source.size

        rate = source.size / target_length
        rendered = _phase_vocoder_stretch(source, rate)
        placements.append((target_start, rendered))
        final_end = max(final_end, target_start + rendered.size)

    if final_end > int(max_duration_seconds * sample_rate):
        raise ValueError("rendered audio exceeds max_duration_seconds")

    output = np.zeros(final_end, dtype=np.float32)
    occupied_until = 0
    for start, segment in placements:
        if start < occupied_until:
            raise ValueError("rendered syllable segments overlap; adjust target onsets")
        end = start + segment.size
        output[start:end] = segment
        occupied_until = end

    peak = float(np.max(np.abs(output))) if output.size else 0.0
    if peak > 1.0:
        output /= peak
    return output
