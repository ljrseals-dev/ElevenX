import math

import pytest

from elevenx.performance import CadenceVector
from elevenx.timing import SyllableEvent, plan_syllable_timing


def test_straight_grid_has_no_swing_offset():
    events = [
        SyllableEvent(1, 1.0, "GEN", "S"),
        SyllableEvent(1, 2.0, "ius", "U"),
    ]
    plan = plan_syllable_timing(events, bpm=92, cadence=CadenceVector(swing_8th=0))
    assert [item.start_time_seconds for item in plan] == pytest.approx(
        [0.0, 60.0 / 92.0]
    )


def test_eighth_and_sixteenth_swing_offsets_match_biggieflow_formula():
    vector = CadenceVector(swing_8th=0.2, swing_16th=0.1)
    plan = plan_syllable_timing(
        [
            SyllableEvent(1, 1.5, "offbeat", "U"),
            SyllableEvent(1, 2.25, "sixteenth-a", "U"),
            SyllableEvent(1, 2.75, "sixteenth-b", "U"),
        ],
        bpm=120,
        cadence=vector,
    )
    assert [item.swing_offset_ms for item in plan] == pytest.approx([50.0, 12.5, 12.5])


def test_stress_and_counter_stress_accent_strength():
    vector = CadenceVector(unstressed_accent=0.37)
    plan = plan_syllable_timing(
        [
            SyllableEvent(1, 1, "STRONG", "S"),
            SyllableEvent(1, 2, "weak", "U"),
            SyllableEvent(1, 3, "pushed", "U*"),
        ],
        bpm=92,
        cadence=vector,
    )
    assert [item.accent_strength for item in plan] == [1.0, 0.0, 0.37]


def test_bar_rollover_is_contiguous_at_downbeat():
    plan = plan_syllable_timing(
        [SyllableEvent(1, 4.0, "last"), SyllableEvent(2, 1.0, "next")],
        bpm=120,
        cadence=CadenceVector(swing_8th=0, swing_16th=0),
    )
    assert plan[0].start_time_seconds == pytest.approx(1.5)
    assert plan[1].start_time_seconds == pytest.approx(2.0)


@pytest.mark.parametrize(
    "event",
    [
        SyllableEvent(0, 1.0, "bad", "S"),
        SyllableEvent(1, 5.0, "bad", "S"),
        SyllableEvent(1, 1.0, "", "S"),
        SyllableEvent(1, 1.0, "bad", "X"),
    ],
)
def test_invalid_syllable_events_are_rejected(event):
    with pytest.raises(ValueError):
        plan_syllable_timing([event], bpm=92)


def test_events_must_be_in_musical_order():
    with pytest.raises(ValueError, match="ordered"):
        plan_syllable_timing(
            [SyllableEvent(1, 2.0, "later"), SyllableEvent(1, 1.0, "earlier")],
            bpm=92,
        )


@pytest.mark.parametrize("bpm", [0, 19, 241, math.inf, math.nan, True])
def test_invalid_tempo_is_rejected(bpm):
    with pytest.raises(ValueError, match="bpm"):
        plan_syllable_timing([SyllableEvent(1, 1.0, "test")], bpm=bpm)


def test_output_serializes_for_downstream_renderer():
    item = plan_syllable_timing(
        [SyllableEvent(1, 2.5, "flow", "U*")], bpm=92
    )[0].to_dict()
    assert item["syllable"] == "flow"
    assert item["stress"] == "U*"
    assert item["start_time_seconds"] > item["base_time_seconds"]


def test_invalid_stress_type_is_rejected_cleanly():
    with pytest.raises(ValueError, match="stress"):
        plan_syllable_timing(
            [SyllableEvent(1, 1.0, "bad", [])], bpm=92
        )


def test_invalid_cadence_object_is_rejected_cleanly():
    with pytest.raises(ValueError, match="cadence"):
        plan_syllable_timing(
            [SyllableEvent(1, 1.0, "test")], bpm=92, cadence=object()
        )
