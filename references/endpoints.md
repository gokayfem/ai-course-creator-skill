# Locked endpoint contract

## Fail-closed policy

Use the endpoint IDs and payload fields in this file exactly. Never silently substitute another provider, fast tier, sync service, image model, or LTX route.

Immediately before the first paid request:

1. verify the endpoint is public;
2. verify its live schema accepts every locked field;
3. save the checked schema date in `state/pipeline-lock.json`;
4. stop on incompatibility and update the skill deliberately.

Keep `FAL_KEY` only in the process environment. Never print, serialize, place in a URL, expose to browser code, or commit it.

## Reasoning model

When the platform permits explicit OpenAI model selection, use:

`gpt-5.6-sol`

Use it for research synthesis, script and storyboard reasoning, HyperFrames authoring, and QA reasoning. On a non-OpenAI agent platform, use that platform's strongest available reasoning/coding model while keeping every media endpoint and acceptance gate unchanged.

The reasoning model is not a factual source. Put primary-source citations in `SOURCES.md`.

## Canonical portrait

Synthetic identity endpoint:

`fal-ai/nano-banana-pro`

Supplied identity preservation endpoint:

`fal-ai/nano-banana-pro/edit`

Locked generation fields:

```json
{
  "prompt": "<canonical portrait prompt derived from course.json>",
  "num_images": 1,
  "aspect_ratio": "1:1",
  "output_format": "png",
  "resolution": "1K",
  "safety_tolerance": "4",
  "sync_mode": false,
  "limit_generations": false,
  "enable_web_search": false
}
```

For edit, add only the endpoint-required identity image input. Preserve the locked output fields.

Portrait requirements:

- one person;
- square, front-facing, chest-up;
- eyes close to the horizontal center;
- head center within 3% of frame width from intended center;
- neutral shoulders and expression;
- stable white balance, exposure, wardrobe, and background;
- no text, mask, circular crop, border, or vignette.

Do not generate chapter-specific angle changes by default.

## ElevenLabs text to speech

Endpoint:

`fal-ai/elevenlabs/tts/eleven-v3`

Locked payload:

```json
{
  "text": "<one frozen chapter>",
  "voice": "<course.json instructor.voiceId>",
  "stability": 0.5,
  "apply_text_normalization": "auto"
}
```

Submit one chapter per request with at most three active requests. Record the chapter text hash before submission. Do not use TTS timestamps; Scribe is the timestamp authority.

## ElevenLabs Scribe

Endpoint:

`fal-ai/elevenlabs/speech-to-text/scribe-v2`

Locked single-instructor payload:

```json
{
  "audio_url": "<accepted narration master>",
  "language_code": "<course.json language.code>",
  "tag_audio_events": false,
  "diarize": false,
  "keyterms": ["<course-specific terms>"]
}
```

Run exactly once for an accepted narration master. Persist the entire response. Use entries whose `type` is `word` as the semantic timing source.

## LTX 2.3 Quality avatar

Endpoint:

`fal-ai/ltx-2.3-quality/audio-to-video`

Locked payload:

```json
{
  "prompt": "The instructor in the supplied canonical portrait looks into the lens and speaks the supplied audio with accurate natural lip movement. Preserve the instructor's identity, facial geometry, hair, clothing, posture, close framing, lighting, skin tone, and background. Keep the camera locked. Use natural blinking, breathing, tiny eyebrow emphasis, and restrained conversational head movement. One continuous realistic portrait take.",
  "negative_prompt": "subtitles, readable text, graphic overlay, scene change, camera movement, reframing, color shift, exposure shift, identity drift, clothing change, duplicate face, distorted face, exaggerated motion, circular crop, black corners, vignette, border, mask",
  "image_url": "<canonical portrait or previous approved final-frame PNG>",
  "audio_url": "<exact Scribe-aligned WAV slice>",
  "match_audio_length": true,
  "resolution": "square",
  "frames_per_second": 24,
  "num_inference_steps": 30,
  "guidance_scale": 1,
  "image_strength": 1,
  "generate_audio": true,
  "enable_prompt_expansion": false,
  "seed": 4205,
  "video_quality": "maximum",
  "video_write_mode": "fast",
  "enable_safety_checker": false
}
```

Substitute only:

- `image_url`;
- `audio_url`;
- neutral visible-attribute wording needed for identity preservation;
- `seed` when the immutable course revision locks a different seed.

Do not expose LTX's generated audio in the course. Its audio drives lip sync only. Mute every avatar video and use the original narration master.

## Concurrency and retries

- Nano Banana Pro: one request.
- TTS: no more than three active chapter requests.
- Scribe: one request.
- LTX: no more than three active requests, each from a different chapter chain.
- Adjacent LTX segments: strictly sequential.
- Automatic retries: zero.

On interruption:

1. read the saved endpoint and request ID;
2. query that request;
3. fetch it if complete;
4. keep polling it if queued or running;
5. record a terminal failure;
6. correct the root cause;
7. link any deliberate replacement to the failed request.

Never duplicate a paid request merely because progress logs paused.
