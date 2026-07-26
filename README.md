# AI Course Creator Skill

A course-agnostic, instructor-agnostic, duration-agnostic Agent Skill for producing polished, timestamp-reactive courses with one immutable audio clock and continuity-safe instructor video.

It packages the production method proven on long-form technical courses without encoding their topic, teacher, duration, or visual identity.

## What stays fixed

- Reasoning model when selectable: `gpt-5.6-sol`
- Portrait: `fal-ai/nano-banana-pro` or `fal-ai/nano-banana-pro/edit`
- TTS: `fal-ai/elevenlabs/tts/eleven-v3`
- Word timing: `fal-ai/elevenlabs/speech-to-text/scribe-v2`
- Avatar: `fal-ai/ltx-2.3-quality/audio-to-video`
- Composition: HyperFrames
- Delivery default: 1280×720 with one narration authority

The exact request payloads live in [`references/endpoints.md`](references/endpoints.md). The skill fails closed instead of substituting another provider or endpoint.

## What stays variable

Topic, sources, audience, instructor, voice, language, duration, chapters, code examples, visual thesis, and whether the course uses an avatar.

## Pipeline

```text
Primary research
    ↓
Speech-first SCRIPT.md
    ↓
Chapter TTS (≤3 concurrent)
    ↓
One narration master
    ↓
One Scribe v2 word timeline
    ├── timestamp-reactive HyperFrames cues
    └── 5.25–8.75s pause-safe WAV slices
             ↓
      canonical portrait
             ↓
      LTX chapter chains (≤3)
      previous final PNG → next image
             ↓
Muted avatar pixels + untouched master narration
    ↓
Layout, continuity, lip-sync, and audio-drift gates
    ↓
Verified 720p master
```

## Install

Clone the repository, then install one identical payload:

```bash
python3 scripts/install_skill.py --platform all --scope user
```

Install selected platforms:

```bash
python3 scripts/install_skill.py \
  --platform codex claude antigravity \
  --scope user
```

Project-scoped Antigravity install:

```bash
python3 scripts/install_skill.py \
  --platform antigravity \
  --scope project \
  --project-root /absolute/path/to/workspace
```

The installer never overwrites an installation by default. `--force` moves the previous version to a timestamped backup first. Use `--dry-run` to inspect paths.

Agent Skills package managers can also install the repository directly:

```bash
npx skills add https://github.com/gokayfem/ai-course-creator-skill
```

See [`references/platforms.md`](references/platforms.md) for exact platform paths and runtime constraints.

## Use

Ask the agent:

```text
Use $ai-course-creator to build a 10-minute course about [topic] for [audience].
Use instructor reference [path], voice ID [id], and [language].
```

The agent initializes a new revision with:

```bash
python3 /path/to/ai-course-creator/scripts/init_course.py \
  /absolute/path/to/course-revision \
  --title "Course title" \
  --topic "Exact scope" \
  --target-seconds 600
```

Then it follows [`SKILL.md`](SKILL.md) stage by stage.

## Requirements

- Python 3.10+
- `ffmpeg` and `ffprobe`
- Node.js and HyperFrames
- `FAL_KEY` in the environment
- a network-enabled local agent for fal generation

No API key is accepted as a command-line argument or configuration value.

## Reliability choices

- paid request manifests are immutable;
- interruption resumes by request ID;
- automatic retries are zero;
- adjacent LTX clips are sequential;
- chapters are the only parallel avatar chains;
- generated MP4 files never become future model inputs;
- master narration is the only course audio;
- a three-segment avatar pilot gates the full batch;
- failed visual units are regenerated only through the next reset anchor;
- current prices are looked up when a cost report is requested.

## Validate the skill

```bash
python3 tests/test_skill.py
python3 /path/to/skill-creator/scripts/quick_validate.py .
```

The first command is repository-local and dependency-free. The second is available in Codex installations that include the system skill creator.

## Documentation used for compatibility

- [Claude Agent Skills](https://platform.claude.com/docs/en/agents-and-tools/agent-skills/overview)
- [Hermes: Working with Skills](https://github.com/NousResearch/hermes-agent/blob/main/website/docs/guides/work-with-skills.md)
- [Google Antigravity Skills](https://antigravity.google/docs/skills?app=antigravity-ide)
- [Agent Skills specification](https://agentskills.io/)

## License

MIT
