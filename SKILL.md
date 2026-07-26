---
name: ai-course-creator
description: Research, script, generate, synchronize, quality-check, and render polished instructor-led visual courses with a fixed GPT-5.6 Sol, fal Nano Banana Pro, ElevenLabs v3, Scribe v2, LTX 2.3 Quality, and HyperFrames production pipeline. Use for any topic, instructor identity, language, chapter count, or duration, including audio-first courses, timestamp-reactive teaching visuals, continuity-safe talking-head avatars, title sequences, 720p delivery, or production-only cost reports.
---

# AI Course Creator

Create a complete course from authoritative research through a verified 720p master. The subject, audience, instructor, language, duration, and art direction are variables. The endpoint IDs, speech-first order, timing authority, avatar continuity method, file contract, and quality gates are fixed.

## Load the production contract

Before acting, locate this `SKILL.md`, call its containing directory `SKILL_DIR`, and read:

1. `SKILL_DIR/references/contract.md`
2. `SKILL_DIR/references/endpoints.md`
3. `SKILL_DIR/references/qa-gates.md`
4. `SKILL_DIR/references/platforms.md` when installing or moving the skill

Read `references/endpoints.md` again immediately before any paid request. Do not rely on remembered endpoint names or defaults.

Use HyperFrames and its installed authoring skills when available. If its skills are not discoverable, follow this skill's composition contract and the installed HyperFrames CLI documentation. Do not silently replace HyperFrames with a slide generator.

## Establish the environment

Require:

- Python 3.10 or newer;
- `ffmpeg` and `ffprobe`;
- Node.js and HyperFrames for composition and render work;
- `FAL_KEY` in the process environment for fal requests;
- a platform-native browser or search tool for current research;
- local disk space for immutable audio, image, video, and review artifacts.

Never print, persist, transmit in arguments, or commit `FAL_KEY`.

Initialize a new immutable production revision:

```bash
python3 "$SKILL_DIR/scripts/init_course.py" \
  /absolute/path/to/course-revision \
  --title "Course title" \
  --topic "Exact subject and scope" \
  --target-seconds 600
```

Fill `course.json` before generation. Never overwrite a revision after its first paid request. Create a sibling revision when the script, voice, instructor identity, narration audio, or locked generation settings change.

## Follow the stage order

Do not skip ahead. A stage may start only after its input gate passes.

### Stage 1 — Research the teaching spine

- Use current primary sources: official documentation, specifications, repositories, standards, and papers.
- Record each source and the claims it supports in `SOURCES.md`.
- Define audience, prerequisites, learning outcomes, vocabulary, and one conceptual arc.
- Default to `clamp(round(target_minutes), 3, 14)` chapters.
- Make every chapter answer one learner question.
- Resolve conflicting sources before writing narration.

Do not design visuals before the teaching spine is stable.

### Stage 2 — Write speech, not slide copy

- Target 115–135 spoken words per minute.
- Use headings exactly matching `## NN — Chapter title`.
- Start narration immediately over a text-only title sequence.
- Place natural clause or sentence pauses every 5–9 seconds where possible.
- Establish a visual mental model before implementation detail.
- Introduce code only after the underlying system is spatially understandable.
- End chapters with a bridge into the next question.
- Trace every changing factual claim to `SOURCES.md`.

Freeze the accepted `SCRIPT.md` and record its SHA-256 before TTS.

### Stage 3 — Generate chapter narration

- Use only `fal-ai/elevenlabs/tts/eleven-v3`.
- Read the voice ID from `course.json`; never encode a person in the skill.
- Submit one frozen chapter per request.
- Keep at most three TTS requests active.
- Save request ID, exact arguments, text hash, output URL, local file, duration, and output hash.
- Concatenate accepted chapters locally into one mono 48 kHz narration master.
- Do not time-stretch or rewrite accepted audio after transcription.
- Require duration within `targetSeconds ± max(5%, 15 seconds)`, unless the user accepts the actual duration.

### Stage 4 — Transcribe the accepted master once

- Use only `fal-ai/elevenlabs/speech-to-text/scribe-v2`.
- Upload and transcribe the final narration master once.
- Pass course-specific product names, acronyms, code identifiers, and formulas as `keyterms`.
- Disable diarization and audio event tagging for one instructor.
- Store the complete result, including spacing entries and word timestamps.
- Require the final word to end within 1.5 seconds of narration duration.
- If required terminology is wrong, fix script or pronunciation, rebuild narration, then run Scribe again. Never hand-edit timestamps.

### Stage 5 — Build one shared timeline

Create `state/timed-course-plan.json` with exact chapter starts on Scribe pauses:

```json
{
  "duration": 600.0,
  "chapters": [
    {"id": "01", "title": "Question answered", "start": 0.0}
  ]
}
```

Then run:

```bash
python3 "$SKILL_DIR/scripts/build_avatar_plan.py" \
  --root /absolute/path/to/course-revision
```

The script creates exact WAV slices and a pause-safe avatar plan. Use 16–22 semantic visual cues per narration minute. Bind every cue to Scribe words or phrases. A cue is an atomic visual change, not necessarily a new scene.

### Stage 6 — Approve the visual system

- Derive one distinctive visual thesis from the topic and audience.
- Build the opening from bold typography and concept imagery; never begin on a silently moving instructor.
- Keep the avatar hidden until the strongest pause from 6.3–8.2 seconds.
- Build one conceptual hero per beat.
- Prefer spatial diagrams, transformations, code execution traces, and progressive disclosure over card grids.
- Avoid decorative borders, tiny pills, meaningless dots, floating connectors, and flash-frame chapter labels.
- Connect every line to declared source and target anchors.
- Center openings and avatar-hidden interstitials on the full canvas.
- When the avatar is visible, center teaching content inside the primary teaching region.
- Keep progress UI stable and outside teaching content.

Approve four style frames before full implementation: opening, dense diagram, code scene, and chapter reset.

### Stage 7 — Create one canonical instructor portrait

- Use `fal-ai/nano-banana-pro/edit` to preserve a supplied identity.
- Use `fal-ai/nano-banana-pro` only for an explicitly synthetic instructor.
- Generate one square, front-facing, chest-up, locked-camera portrait.
- Approve identity, facial geometry, head centering, wardrobe, exposure, white balance, and background.
- Keep this canonical portrait for every chapter reset.
- Do not create decorative angle variations. Continuity takes priority.

### Stage 8 — Prove and generate LTX continuity

Use only `fal-ai/ltx-2.3-quality/audio-to-video` with the exact payload in `references/endpoints.md`.

For every segment:

1. Supply that segment's exact Scribe-aligned WAV.
2. At a chapter reset, use the canonical portrait.
3. Otherwise, extract the previous approved clip's final frame as a PNG and use it as the next `image_url`.
4. Keep adjacent segments strictly sequential.
5. Run no more than three independent chapter chains concurrently.
6. Never feed a generated MP4 into another generation.
7. Never repeatedly apply video-to-video to extend the instructor.
8. Never retime an accepted avatar clip.
9. Use zero automatic retries.
10. On interruption, query the stored request ID before considering resubmission.

Generate a three-segment pilot. Approve the face, lip sync, exposure, framing, movement restraint, and both joins before launching the batch.

Cover every canonical chapter reset with a transition from 0.20 seconds before the reset through 0.25 seconds after it.

### Stage 9 — Author the timestamp-reactive course

- Put `assets/audio/narration-master.mp3` on one continuous audio track.
- Mute all avatar source videos.
- Use avatar clips for pixels only.
- Use Scribe as the clock for scenes, cues, code highlighting, progress, and avatar placement.
- Trim surplus generated frames; never stretch avatar video.
- Keep the avatar dock geometry fixed.
- Keep all critical teaching elements outside the avatar exclusion zone.
- Keep connectors attached after every responsive or layout change.

Do not maintain independent slide, narration, and avatar timelines.

### Stage 10 — Run acceptance gates

Read and execute every applicable gate in `references/qa-gates.md`.

Run:

```bash
npx hyperframes check --snapshots --samples 15 --timeout 10000 --json \
  > state/hyperframes-check.json

python3 "$SKILL_DIR/scripts/validate_delivery.py" \
  --root /absolute/path/to/course-revision \
  --stage preflight
```

Inspect the opening, all chapter transitions, all code scenes, the densest diagram, the final frame, and every avatar boundary. Do not render a failed preview.

### Stage 11 — Render and verify

Default to 1280×720, 30 fps, H.264, AAC, and one worker:

```bash
npx --yes hyperframes render . \
  --output renders/course-720p.mp4 \
  --quality standard \
  --workers 1 \
  --video-bitrate 6M \
  --strict \
  --skill general-video
```

Then validate the explicit render:

```bash
python3 "$SKILL_DIR/scripts/validate_delivery.py" \
  --root /absolute/path/to/course-revision \
  --stage delivery \
  --render /absolute/path/to/course-revision/renders/course-720p.mp4
```

Share the absolute verified file path.

## Revise surgically

- Diagnose and classify the failure before changing anything.
- Regenerate only the smallest failed unit.
- Preserve narration and Scribe timing for visual-only changes.
- Re-run Scribe whenever narration audio changes.
- If an avatar segment changes, rebuild forward only to the next canonical reset.
- Re-run layout checks after dock or teaching-region changes.
- Preserve every paid request record, including replaced and failed requests.

## Report production cost

Exclude experiments unless the user explicitly requests them. Count only requests referenced by the accepted production manifests. Read current provider pricing at report time; never store price assumptions as constants. Report quantity, billable unit, rate date, subtotal by endpoint, reasoning-model usage, and total. Mark estimates and missing usage explicitly.

## Definition of done

Finish only when:

- claims are sourced;
- script, narration, Scribe result, timed plan, cues, and render share one duration;
- every paid request has exact arguments, request ID, local artifact, and checksum;
- every non-reset avatar join passes;
- reset cuts are hidden;
- no teaching element enters the avatar exclusion zone;
- HyperFrames reports no runtime, layout, motion, or contrast errors;
- the final file has video and audio with no cumulative drift;
- the user receives the verified delivery path and a production-only cost summary.
