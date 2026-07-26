# Course production contract

## Variable inputs

Allow these to vary:

- subject, scope, audience, and prerequisites;
- source set and factual claims;
- target duration and chapter count;
- language;
- instructor identity, appearance, pronouns, and voice ID;
- art direction, palette, typography, and illustration style;
- code language and examples;
- avatar enabled or disabled.

Never encode a course title, technology, instructor gender, wardrobe, room, duration, or chapter count in reusable code or prompts.

## Fixed artifact tree

```text
course-revision/
├── course.json
├── SCRIPT.md
├── SOURCES.md
├── index.html
├── index.motion.json
├── compositions/
├── assets/
│   ├── audio/
│   │   ├── chapters/
│   │   └── narration-master.mp3
│   ├── instructor/
│   │   └── canonical.png
│   └── avatar/
│       ├── audio/
│       ├── raw/
│       └── qa/
├── state/
│   ├── pipeline-lock.json
│   ├── tts-manifest.json
│   ├── scribe-v2-manifest.json
│   ├── scribe-v2-result.json
│   ├── timed-course-plan.json
│   ├── avatar-plan.json
│   ├── avatar-request-manifest.json
│   ├── avatar-final-manifest.json
│   ├── manual-qa.json
│   ├── hyperframes-check.json
│   └── delivery-validation.json
├── review/
└── renders/
```

Keep final media local and immutable. Never render from expiring URLs.

## Course specification

`course.json` owns all course-specific values:

```json
{
  "schemaVersion": 1,
  "project": {
    "slug": "course-slug",
    "title": "Course title",
    "topic": "Exact course scope",
    "targetSeconds": 600
  },
  "audience": {
    "description": "",
    "prerequisites": [],
    "learningOutcomes": []
  },
  "language": {
    "code": "eng",
    "name": "English"
  },
  "instructor": {
    "avatarEnabled": true,
    "mode": "provided",
    "displayName": "",
    "identityReference": "",
    "canonicalPortrait": "assets/instructor/canonical.png",
    "appearanceLock": "",
    "voiceId": "",
    "seed": 4205
  },
  "content": {
    "chapterCount": 10,
    "keyterms": [],
    "sourcePolicy": "primary"
  },
  "visual": {
    "width": 1280,
    "height": 720,
    "fps": 30,
    "styleBrief": "",
    "avatarDock": true
  }
}
```

Use an ISO 639-3 language code accepted by Scribe. Require a voice ID before TTS. Require a supplied identity reference or explicit approval for a synthetic identity.

Endpoint IDs are not user-editable course variables. `state/pipeline-lock.json` records the exact production lock.

## Immutable revision boundary

After the first paid request, treat these as immutable:

- `SCRIPT.md`;
- voice ID;
- instructor canonical portrait and checksum;
- `state/pipeline-lock.json`;
- narration master and checksum;
- Scribe result and checksum;
- avatar segment plan.

Changing one creates a new sibling revision. Never quietly mutate or overwrite a paid production record.

## One timing model

- Narration master begins at `0`.
- Composition duration equals narration duration.
- Chapter starts land on Scribe pause boundaries.
- Visual cues bind to Scribe words or phrases.
- Avatar boundaries land on Scribe pauses.
- Render duration is narration duration rounded to the render frame grid.

Defaults:

- speech: 115–135 words/minute;
- visual cues: 16–22/minute;
- avatar segments: 5.25–8.75 seconds;
- avatar target: 7.8 seconds;
- opening avatar reveal: strongest pause from 6.3–8.2 seconds;
- LTX: 24 fps;
- HyperFrames: 30 fps;
- reset cover: reset −0.20 through reset +0.25 seconds.

Never maintain separate clocks for slides, narration, and avatar.

## Layout geometry

For 1280×720:

- safe margin: 56 px;
- full-frame center while avatar is hidden: `(640, 360)`;
- dock shell: 196×196 px;
- dock offset: right 56 px, bottom 104 px;
- avatar pixels: 201×201 px, optically aligned inside the shell;
- avatar exclusion zone: `x = 980–1280`, `y = 380–660`;
- primary teaching region: `x = 56–948`, `y = 64–656`;
- minimum teaching-to-exclusion gap: 32 px.

Scale proportionally for another 16:9 resolution.

Center avatar-hidden openings and interstitials on the full frame. Center normal teaching content inside the primary teaching region. Optical centering may compensate for irregular shapes by a few pixels; record the reason.

Never put code, labels, legends, progress UI, connector endpoints, captions, or critical illustration detail in the avatar exclusion zone.

Give connectors named source and target anchors. Calculate the path from live anchor coordinates. Reject any connector endpoint that does not touch its declared target.

## Manifest record

Every paid request record must contain:

```json
{
  "pipelineRevision": "immutable revision identifier",
  "endpoint": "exact endpoint ID",
  "requestId": "provider request ID",
  "arguments": {},
  "inputs": [
    {"path": "local path", "sha256": "hex", "url": "uploaded URL"}
  ],
  "submittedAt": "ISO-8601",
  "completedAt": "ISO-8601 or null",
  "result": {},
  "output": {
    "path": "local path",
    "sha256": "hex",
    "probe": {}
  },
  "qa": {"status": "pending|pass|fail", "notes": []},
  "replacesRequestId": null
}
```

Write manifests atomically through a temporary sibling file and rename. Resume from request IDs. Logs that stop changing do not prove failure.
