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
