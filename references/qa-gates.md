# Acceptance gates

Every applicable required check must pass. Store evidence; do not substitute confidence language for inspection.

## Script and narration

- Every factual claim is traceable to `SOURCES.md`.
- Chapter headings parse as `## NN — Title`.
- No pronunciation notes remain unresolved.
- Accepted chapter text hashes exist before TTS.
- Every chapter audio file decodes.
- Narration master is local, mono, and 48 kHz.
- Duration is inside the accepted tolerance.
- No accidental duplicate chapter, clipping, or long unexplained silence exists.

## Scribe and temporal model

- Scribe result belongs to the exact narration checksum.
- Language is correct.
- First and last words exist.
- Last word ends within 1.5 seconds of narration duration.
- Required keyterms are correct.
- Word timestamps are monotonically nondecreasing.
- Chapter boundaries land on pauses.
- Visual cues average 16–22 per minute unless a documented pedagogical exception exists.

## Canonical portrait

- Approved identity and one face.
- Stable facial geometry.
- Head center within 3% of intended horizontal center.
- Both eyes are clear.
- Hair and chin are not cropped.
- Neutral shoulders.
- Stable clothing, white balance, exposure, and background.
- No text, mask, border, vignette, or black corners.
- Square local image and SHA-256 exist.

Do not launch LTX from a failed portrait.

## Individual LTX clips

Probe every clip:

- 512×512;
- 24 fps;
- frame count within ±2 of `round(segmentDuration × 24)`;
- first and final frames decode;
- one continuous face;
- no duplicate face, eye corruption, mouth tearing, wardrobe change, background jump, exposure shift, or camera motion;
- exact input image and narration slice are recorded;
- no automatic retry occurred.

Create a five-frame contact sheet at 0%, 25%, 50%, 75%, and 100%.

For each non-reset clip, compare its supplied input PNG with its first decoded frame:

- target full-frame SSIM: `>= 0.92`;
- target background SSIM: `>= 0.90`;
- hard reject either metric below `0.82`;
- visually review anything between hard reject and target.

For reset clips, compare against the canonical portrait and verify that the transition hides the reset.

## Join continuity

Build an atlas of every `previous final frame → next first frame`.

Require:

- every non-reset join visually continuous;
- mean non-reset full-frame SSIM `>= 0.93`;
- minimum non-reset full-frame SSIM `>= 0.90`;
- stable identity, framing, background, exposure, and wardrobe within each chapter;
- every reset labeled and hidden.

After render, sample the visible avatar dock on both sides of each non-reset cut:

- mean dock SSIM `>= 0.97`;
- minimum dock SSIM `>= 0.88`;
- visually inspect the ten lowest joins.

SSIM is a triage signal, never a substitute for visual review.

## Visual system and layout

- Opening is title-led with no silent instructor.
- No teaching element enters the avatar exclusion zone.
- No label, diagram, code block, or progress element overlaps another.
- Global titles use the full-frame center only while the avatar is hidden.
- Normal teaching content centers inside the primary teaching region.
- Every connector touches named source and target anchors.
- Body text is at least 28 px at 1280×720.
- Code is at least 24 px at 1280×720.
- Progress UI remains stable.
- No meaningless border, dot, pill, or micro-label remains.
- No state persists for less than 0.35 seconds unless it is a deliberate transition frame.
- Code highlights begin on the narrated phrase.
- Titles, diagrams, and code remain readable at snapshot scale.

Run:

```bash
npx hyperframes check --snapshots --samples 15 --timeout 10000 --json
```

Require zero runtime, layout, motion, and contrast errors. Review warnings individually.

## Final master

Default delivery:

- 1280×720;
- H.264;
- AAC;
- 30 fps;
- 48 kHz audio;
- one continuous narration track;
- avatar source audio muted;
- one render worker on a laptop.

Require:

- video and audio streams;
- duration within one render frame plus codec padding of narration;
- audio start within one frame of zero;
- narration correlation sampled near 10%, 50%, and 90%;
- sampled lag stable within 20 ms;
- absolute codec lag below 50 ms;
- no cumulative drift;
- reviewed opening, resets, densest diagram, code scenes, and ending;
- successful full playback.

## Failure classes

Classify before resubmitting:

- `transport`: upload, network, or download;
- `queue`: still queued or in progress;
- `endpoint`: authentication, schema, or availability;
- `model`: terminal generation failure;
- `technical-output`: codec, dimensions, fps, frame count, or duration;
- `content-output`: identity, lip sync, artifact, exposure, or continuity;
- `integration`: source path, timing, audio authority, or mute state;
- `layout`: overlap, centering, safe zone, connector, or readability;
- `render`: browser, memory, encoder, or mux.

For `queue`, poll the same request. For every other class, record evidence and fix the cause before creating a linked replacement.
