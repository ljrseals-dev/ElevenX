"""Descriptive character profiles for Memphis Black voice work.

These profiles organize creative direction only. They do not encode race, create a
dialect, or guarantee an accent. The reference speaker and future consented,
community-reviewed training data determine audible identity and pronunciation.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass


@dataclass(frozen=True)
class CharacterVoiceProfile:
    profile_id: str
    generation: str
    voice_presentation: str
    delivery_style: str
    description: str
    acoustic_status: str = "metadata_only"

    def to_dict(self) -> dict[str, str]:
        return asdict(self)


_GENERATIONS = {
    "younger_adult": "Younger adult (18–29)",
    "middle_adult": "Middle adult (30–54)",
    "older_adult": "Older adult (55+)",
}
_PRESENTATIONS = {
    "masculine": "Masculine voice presentation",
    "feminine": "Feminine voice presentation",
    "androgynous": "Androgynous voice presentation",
}
_STYLES = {
    "everyday": "Natural everyday conversation; relaxed, clear, and unforced.",
    "conversational": "Informal conversational delivery; lively but never exaggerated or caricatured.",
    "professional": "Professional delivery; composed, articulate, and appropriately measured.",
}


def _build_profiles() -> dict[str, CharacterVoiceProfile]:
    profiles: dict[str, CharacterVoiceProfile] = {}
    for generation, generation_label in _GENERATIONS.items():
        for presentation, presentation_label in _PRESENTATIONS.items():
            for style, direction in _STYLES.items():
                profile_id = f"memphis-{generation}-{presentation}-{style}"
                profiles[profile_id] = CharacterVoiceProfile(
                    profile_id=profile_id,
                    generation=generation,
                    voice_presentation=presentation,
                    delivery_style=style,
                    description=(
                        f"{generation_label}; {presentation_label}; {direction} "
                        "Use speaker-approved Memphis speech patterns where present. "
                        "Do not infer vocabulary, grammar, pitch, or personality from "
                        "race, age, or voice presentation."
                    ),
                )
    return profiles


_PROFILES = _build_profiles()


def list_character_voice_profiles() -> list[dict[str, str]]:
    """Return the stable, descriptive profile catalog."""
    return [profile.to_dict() for profile in _PROFILES.values()]


def get_character_voice_profile(profile_id: str) -> CharacterVoiceProfile:
    """Resolve a profile ID or raise ValueError for unknown IDs."""
    try:
        return _PROFILES[profile_id]
    except (KeyError, TypeError) as exc:
        raise ValueError(f"Unknown character voice profile: {profile_id}") from exc
