# Timing-aware vocal renderer

The optional `elevenx.renderer.render_timed_audio` function consumes the
BiggieFlow timing planner output and a caller-supplied source alignment for
each syllable. It creates a new mono waveform by placing each syllable at its
planned onset and applying bounded, phase-vocoder duration adjustment.

## Alignment input

Each `AudioAlignment` identifies one syllable token and its half-open source
sample range `[start_sample, end_sample)`. The token sequence must exactly
match the timing plan. Ranges must be ordered and non-overlapping.

The renderer deliberately does not guess syllable boundaries. A forced
aligner or reviewed manual annotation must provide those boundaries. No
forced-aligner dependency or automatic alignment claim is included.

## Rendering behavior

- Target onset is `TimedSyllable.start_time_seconds`.
- Each segment's target duration is the interval to the next syllable onset.
- The final syllable retains its original duration.
- Gaps between target onsets remain silent.
- Phase-vocoder processing changes segment duration while approximately
  preserving pitch; per-segment stretch ratios are limited to 0.5x–2.0x.
- Output is mono float32. Existing XTTS synthesis behavior is unchanged.

## Important limitations

This is a low-level renderer, not a validated rap-vocal engine. Syllable
segmentation errors, consonant transients, breaths, reverberation tails, and
coarticulation can produce artifacts when segments are stretched separately.
Use dry vocals and manually/automatically reviewed alignments. Evaluate
waveform continuity, intelligibility, pitch stability, and listener preference
before using it in a production chain. It does not synthesize new expressive
articulation or guarantee that cadence will sound natural.
