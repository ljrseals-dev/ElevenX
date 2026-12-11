"""Deterministic syllable timing planner for BiggieFlow annotations.

This produces a timing plan, not audio. It does not infer syllables, stress,
rhyme placement, or phrase pickups; callers must supply annotated syllables.
"""
from __future__ import annotations

import math
from dataclasses import asdict, dataclass
from typing import Iterable

from .performance import CadenceVector


@dataclass(frozen=True)
class SyllableEvent:
    """One explicitly annotated syllable in 4/4, using 1-based beat positions."""

    bar: int
    beat: float
    syllable: str
    stress: str = "U"


@dataclass(frozen=True)
class TimedSyllable:
    """A syllable event with deterministic timing and accent metadata."""

    bar: int
    beat: float
    syllable: str
    stress: str
    base_time_seconds: float
    swing_offset_ms: float
    start_time_seconds: float
    accent_strength: float

    def to_dict(self) -> dict[str, int | float | str]:
        return asdict(self)


def _validate_event(event: SyllableEvent, index: int) -> None:
    if isinstance(event.bar, bool) or not isinstance(event.bar, int) or event.bar < 1:
        raise ValueError(f"events[{index}].bar must be a positive integer")
    if isinstance(event.beat, bool) or not isinstance(event.beat, (int, float)):
        raise ValueError(f"events[{index}].beat must be numeric")
    if not math.isfinite(float(event.beat)) or not 1.0 <= float(event.beat) < 5.0:
        raise ValueError(f"events[{index}].beat must be in [1.0, 5.0)")
    if not isinstance(event.syllable, str) or not event.syllable.strip():
        raise ValueError(f"events[{index}].syllable must be a non-empty string")
    if not isinstance(event.stress, str) or event.stress not in {"S", "U", "U*"}:
        raise ValueError(f"events[{index}].stress must be S, U, or U*")


def plan_syllable_timing(
    events: Iterable[SyllableEvent],
    bpm: float,
    cadence: CadenceVector | None = None,
) -> list[TimedSyllable]:
    """Convert explicitly annotated 4/4 syllables into a stable timing plan.

    Beat positions are 1-based within each bar; e.g. 2.5 is the eighth-note
    offbeat after beat 2, while 2.25 and 2.75 are sixteenth subdivisions.
    Eighth-note swing delays .5 subdivisions by swing_8th * half a beat.
    Sixteenth swing delays .25/.75 subdivisions by swing_16th * a quarter beat.
    """
    if isinstance(bpm, bool) or not isinstance(bpm, (int, float)):
        raise ValueError("bpm must be numeric")
    if not math.isfinite(float(bpm)) or not 20.0 <= float(bpm) <= 240.0:
        raise ValueError("bpm must be finite and between 20 and 240")

    if cadence is not None and not isinstance(cadence, CadenceVector):
        raise ValueError("cadence must be a CadenceVector")
    selected = cadence or CadenceVector()
    source = list(events)
    if not source:
        raise ValueError("at least one syllable event is required")

    for index, event in enumerate(source):
        if not isinstance(event, SyllableEvent):
            raise ValueError(f"events[{index}] must be a SyllableEvent")
        _validate_event(event, index)

    beat_ms = 60_000.0 / float(bpm)
    beat_seconds = beat_ms / 1000.0
    result: list[TimedSyllable] = []
    previous_position = -math.inf

    for event in source:
        position = (event.bar - 1) * 4.0 + (float(event.beat) - 1.0)
        if position < previous_position:
            raise ValueError("events must be ordered by nondecreasing musical position")
        previous_position = position

        fraction = round(float(event.beat) % 1.0, 8)
        swing_offset_ms = 0.0
        if math.isclose(fraction, 0.5, abs_tol=1e-8):
            swing_offset_ms = selected.swing_8th * (beat_ms / 2.0)
        elif math.isclose(fraction, 0.25, abs_tol=1e-8) or math.isclose(
            fraction, 0.75, abs_tol=1e-8
        ):
            swing_offset_ms = selected.swing_16th * (beat_ms / 4.0)

        base_time_seconds = position * beat_seconds
        start_time_seconds = base_time_seconds + (swing_offset_ms / 1000.0)
        accent_strength = (
            1.0 if event.stress == "S"
            else selected.unstressed_accent if event.stress == "U*"
            else 0.0
        )
        result.append(
            TimedSyllable(
                bar=event.bar,
                beat=float(event.beat),
                syllable=event.syllable,
                stress=event.stress,
                base_time_seconds=base_time_seconds,
                swing_offset_ms=swing_offset_ms,
                start_time_seconds=start_time_seconds,
                accent_strength=accent_strength,
            )
        )
    return result
