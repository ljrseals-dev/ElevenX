# Memphis Black Voices — Character Profile Catalog

## Purpose

This milestone adds a stable, machine-readable catalog for creative direction in
ElevenX. It covers three adult generation bands, three voice presentations, and
three delivery styles (27 combinations): everyday, conversational, and
professional.

The catalog is not a trained Memphis accent, an identity classifier, or a voice
model. XTTS-v2 still derives speaker identity from a reference recording. The
profile description is metadata only and does not currently change the generated
waveform. The API reports that status explicitly so clients cannot mistake a
selected label for acoustic conditioning.

## Representation and authenticity

- Memphis Black speakers are not a single voice or dialect template.
- Do not infer vocabulary, grammar, pitch, personality, or "hood" speech from
  race, age, gender presentation, or neighborhood.
- A speaker may use Memphis English, African American English features, both,
  neither, or different registers in different settings.
- Natural code-switching is speaker-specific and should be represented only
  when the speaker's consented recordings and self-description support it.
- Use recordings only with documented permission for synthesis and evaluation.
  Keep source audio local by default; do not commit reference recordings or
  speaker-identifying embeddings to the repository.
- Have Memphis-area Black speakers review pronunciation, phrasing, and
  representation before any dialect-conditioned model is described as valid.

## Current API

GET /v1/voice-profiles returns all 27 profiles. Each record includes
profile_id, generation, voice_presentation, delivery_style, description, and
acoustic_status.

acoustic_status is currently metadata_only. The /v1/synthesize route does not
yet accept this catalog as a conditioning signal. This is intentional:
XTTS-v2's current interface does not expose a validated Memphis dialect control.
A future milestone may add opt-in profile metadata to synthesis requests only
after there is a documented conditioning mechanism and listening-test evidence.

## Next gates

1. Collect consented, locally stored recordings across speakers and registers.
2. Document consent scope, revocation, provenance, and retention.
3. Build speaker-disjoint train/validation/test splits; never split utterances
   from the same speaker across those sets.
4. Evaluate intelligibility, naturalness, speaker consent, pronunciation,
   register fidelity, and listener preference with Memphis-area reviewers.
5. Keep HarmoniaCodec-Music disabled in the speech path until trained weights
   and reconstruction/listening gates pass.


## Performance-control interface (Milestone 1.1)

The `/v1/synthesize` multipart request now accepts these optional fields:

- `performance_style`: `reflective`, `forceful`, or `inspirational`.
- `profile_id`: one of the stable profile IDs returned by `GET /v1/voice-profiles`.
- `bpm`: tempo metadata in the range 20–240.
- `cadence_vector`: JSON object using the exact six-field BiggieFlow contract:
  `swing_8th`, `swing_16th`, `anacrusis_prob`, `cross_bar_span`,
  `rhyme_pair_beat`, and `unstressed_accent`.

The vector ranges and allowed rhyme beats match
`ljrseals-dev/BiggieFlow/src/biggieflow/cadence.py`. Unknown keys and out-of-range
values are rejected with HTTP 422. The response includes
`X-ElevenX-Cadence-Status: metadata_only` and, when supplied, the selected
style, profile, tempo, and serialized cadence vector in response headers.

### What is and is not applied

- A selected performance style chooses an existing XTTS sampling preset:
  reflective → empathetic, forceful → aggressive, inspirational → confident.
- These are sampling-preset selections, not calibrated emotion controls or
  guaranteed acting instructions.
- The profile remains descriptive metadata. It does not alter the speaker
  embedding or synthesize a racial, regional, or dialect identity.
- BiggieFlow cadence values are validated and carried through the API response.
  They are **not yet applied to syllable timing, swing, stress, or waveform
  alignment**. XTTS-v2's current integration does not expose those controls.
- A downstream cadence-aware renderer can consume the returned metadata in a
  later milestone. No claim of BiggieFlow-to-audio cadence realization is made.

The web studio exposes the three performance styles, the profile catalog, BPM,
and all six cadence fields. The reference-audio consent requirement and local
API security behavior remain unchanged.

### Verification boundary

The adapter and API contract have automated tests. Model-backed audio generation,
acoustic dialect fidelity, syllable-level cadence adherence, and Memphis-area
listener evaluation remain separate acceptance gates.
