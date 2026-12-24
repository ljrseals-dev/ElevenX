# BiggieFlow syllable timing planner

This milestone adds `elevenx.timing.plan_syllable_timing`, a deterministic
planner for **explicitly supplied** BiggieFlow syllable annotations.

## Input contract

Pass an ordered iterable of `SyllableEvent` values:

- `bar`: positive, 1-based bar number.
- `beat`: 1-based position within a 4/4 bar, in the half-open interval
  `[1.0, 5.0)`. Examples: `2.0` is beat two, `2.5` is its eighth-note
  offbeat, and `2.25` / `2.75` are sixteenth subdivisions.
- `syllable`: one already-segmented syllable token.
- `stress`: `S` (stressed), `U` (unstressed), or `U*` (deliberately
  counter-stressed), matching the BiggieFlow prompt.

The planner rejects empty input, invalid fields, non-finite/out-of-range BPM,
and events that are not in nondecreasing musical order.

## Timing rules

- Base time is calculated from 4/4 bar position and BPM.
- An eighth-note offbeat at a fractional beat of `.5` receives
  `swing_8th * (half-beat duration)` milliseconds of delay.
- Sixteenth subdivisions at `.25` or `.75` receive
  `swing_16th * (quarter-beat duration)` milliseconds of delay.
- `S` receives accent strength 1.0; `U` receives 0.0; `U*` receives
  the configured `unstressed_accent` value.
- Output includes base time, swing offset, final planned start time, and
  accent metadata for each syllable.

The eighth-note swing calculation matches BiggieFlow's
`swing_offset_ms(bpm, swing_ratio)` formula. Sixteenth-note swing uses the
corresponding quarter-beat subdivision.

## Deliberate limitations

This is a timing-plan generator, not a TTS aligner or waveform time-stretcher.
It does not infer syllables or stress, sample `anacrusis_prob`, relocate rhyme
anchors using `rhyme_pair_beat`, or synthesize cross-bar phrasing from
`cross_bar_span`. Those values remain available in the validated
`CadenceVector`; callers must provide pickup and rhyme positions explicitly
in the event list. No audio cadence realization is claimed until a downstream
renderer consumes the plan and passes acoustic/listening evaluation.

## Example

```python
from elevenx.timing import SyllableEvent, plan_syllable_timing

plan = plan_syllable_timing(
    [
        SyllableEvent(bar=1, beat=1.0, syllable="GEN", stress="S"),
        SyllableEvent(bar=1, beat=1.5, syllable="ius", stress="U*"),
    ],
    bpm=92,
)
for syllable in plan:
    print(syllable.to_dict())
```
