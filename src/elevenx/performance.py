"""Validated performance metadata shared by BiggieFlow and ElevenX.

The cadence vector is preserved as metadata for downstream renderers. XTTS-v2
does not currently expose syllable-level timing or dialect conditioning, so
this module does not claim to apply swing or stress changes to generated audio.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass
from enum import Enum
from typing import Any, Mapping

from .emotions import Emotion
from .voice_profiles import get_character_voice_profile


class PerformanceStyle(str, Enum):
    REFLECTIVE = "reflective"
    FORCEFUL = "forceful"
    INSPIRATIONAL = "inspirational"


_STYLE_EMOTION = {
    PerformanceStyle.REFLECTIVE: Emotion.EMPATHETIC,
    PerformanceStyle.FORCEFUL: Emotion.AGGRESSIVE,
    PerformanceStyle.INSPIRATIONAL: Emotion.CONFIDENT,
}


@dataclass(frozen=True)
class CadenceVector:
    """BiggieFlow's six-field cadence vector, with matching validation."""

    swing_8th: float = 0.20
    swing_16th: float = 0.10
    anacrusis_prob: float = 0.6
    cross_bar_span: int = 2
    rhyme_pair_beat: float = 4.5
    unstressed_accent: float = 0.4

    def __post_init__(self) -> None:
        if not 0.0 <= self.swing_8th <= 0.6:
            raise ValueError("swing_8th must be in [0.0, 0.6]")
        if not 0.0 <= self.swing_16th <= 0.5:
            raise ValueError("swing_16th must be in [0.0, 0.5]")
        if not 0.0 <= self.anacrusis_prob <= 1.0:
            raise ValueError("anacrusis_prob must be in [0.0, 1.0]")
        if self.cross_bar_span not in (1, 2, 3):
            raise ValueError("cross_bar_span must be 1, 2 or 3")
        if float(self.rhyme_pair_beat) not in (2.0, 4.0, 2.5, 4.5):
            raise ValueError("rhyme_pair_beat must be one of (2.0, 4.0, 2.5, 4.5)")
        if not 0.0 <= self.unstressed_accent <= 1.0:
            raise ValueError("unstressed_accent must be in [0.0, 1.0]")

    @classmethod
    def from_mapping(cls, value: Mapping[str, Any]) -> "CadenceVector":
        if not isinstance(value, Mapping):
            raise ValueError("cadence_vector must be a JSON object")
        allowed = set(cls.__dataclass_fields__)
        unknown = set(value) - allowed
        if unknown:
            raise ValueError(f"Unknown cadence_vector fields: {', '.join(sorted(unknown))}")
        try:
            return cls(**dict(value))
        except (TypeError, ValueError) as exc:
            raise ValueError(f"Invalid cadence_vector: {exc}") from exc

    def to_dict(self) -> dict[str, float | int]:
        return asdict(self)


@dataclass(frozen=True)
class PerformanceDirective:
    """A validated character/performance selection for synthesis requests."""

    style: PerformanceStyle | None = None
    profile_id: str | None = None
    cadence: CadenceVector | None = None
    bpm: float | None = None

    def __post_init__(self) -> None:
        if self.profile_id is not None:
            get_character_voice_profile(self.profile_id)
        if self.bpm is not None and not 20.0 <= self.bpm <= 240.0:
            raise ValueError("bpm must be between 20 and 240")

    @property
    def suggested_emotion(self) -> Emotion | None:
        if self.style is None:
            return None
        return _STYLE_EMOTION[self.style]

    def response_headers(self) -> dict[str, str]:
        """Expose provenance/status without implying acoustic cadence control."""
        import json

        headers = {"X-ElevenX-Cadence-Status": "metadata_only"}
        if self.style is not None:
            headers["X-ElevenX-Performance-Style"] = self.style.value
        if self.profile_id is not None:
            headers["X-ElevenX-Profile-ID"] = self.profile_id
        if self.bpm is not None:
            headers["X-ElevenX-Tempo-BPM"] = str(int(self.bpm)) if float(self.bpm).is_integer() else str(self.bpm)
        if self.cadence is not None:
            headers["X-ElevenX-Cadence-Vector"] = json.dumps(
                self.cadence.to_dict(), separators=(",", ":"), sort_keys=True
            )
        return headers
