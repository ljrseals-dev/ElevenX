import pytest

from elevenx.voice_profiles import (
    get_character_voice_profile,
    list_character_voice_profiles,
)


def test_catalog_covers_generation_presentation_and_delivery_combinations():
    profiles = list_character_voice_profiles()
    assert len(profiles) == 27
    assert {item["generation"] for item in profiles} == {
        "younger_adult", "middle_adult", "older_adult"
    }
    assert {item["voice_presentation"] for item in profiles} == {
        "masculine", "feminine", "androgynous"
    }
    assert {item["delivery_style"] for item in profiles} == {
        "everyday", "conversational", "professional"
    }


def test_profile_is_explicitly_metadata_only():
    profile = get_character_voice_profile(
        "memphis-younger_adult-masculine-conversational"
    )
    assert profile.acoustic_status == "metadata_only"
    assert "Do not infer" in profile.description


def test_unknown_profile_is_rejected():
    with pytest.raises(ValueError, match="Unknown character voice profile"):
        get_character_voice_profile("not-a-profile")


def test_api_exposes_profiles_as_metadata_only():
    from fastapi.testclient import TestClient
    from elevenx.api import app

    response = TestClient(app).get("/v1/voice-profiles")
    assert response.status_code == 200
    payload = response.json()
    assert len(payload["profiles"]) == 27
    assert payload["acoustic_status"] == "metadata_only"
