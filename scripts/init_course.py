#!/usr/bin/env python3
"""Create a course-agnostic, immutable production revision scaffold."""

from __future__ import annotations

import argparse
import json
import re
import unicodedata
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


ENDPOINTS = {
    "portraitSynthetic": "fal-ai/nano-banana-pro",
    "portraitIdentityEdit": "fal-ai/nano-banana-pro/edit",
    "tts": "fal-ai/elevenlabs/tts/eleven-v3",
    "stt": "fal-ai/elevenlabs/speech-to-text/scribe-v2",
    "avatar": "fal-ai/ltx-2.3-quality/audio-to-video",
}

LTX_PROMPT = (
    "The instructor in the supplied canonical portrait looks into the lens and "
    "speaks the supplied audio with accurate natural lip movement. Preserve the "
    "instructor's identity, facial geometry, hair, clothing, posture, close "
    "framing, lighting, skin tone, and background. Keep the camera locked. Use "
    "natural blinking, breathing, tiny eyebrow emphasis, and restrained "
    "conversational head movement. One continuous realistic portrait take."
)

LTX_NEGATIVE_PROMPT = (
    "subtitles, readable text, graphic overlay, scene change, camera movement, "
    "reframing, color shift, exposure shift, identity drift, clothing change, "
    "duplicate face, distorted face, exaggerated motion, circular crop, black "
    "corners, vignette, border, mask"
)


def slugify(value: str) -> str:
    normalized = unicodedata.normalize("NFKD", value)
    ascii_value = normalized.encode("ascii", "ignore").decode("ascii")
    slug = re.sub(r"[^a-zA-Z0-9]+", "-", ascii_value).strip("-").lower()
    return slug or "course"


def atomic_json(path: Path, value: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(path.suffix + ".tmp")
    temporary.write_text(
        json.dumps(value, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    temporary.replace(path)


def write_new(path: Path, content: str) -> None:
    if path.exists():
        raise FileExistsError(f"Refusing to overwrite existing file: {path}")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Initialize one immutable AI course production revision."
    )
    parser.add_argument("root", type=Path, help="New or unused revision directory")
    parser.add_argument("--title", required=True, help="Course title")
    parser.add_argument("--topic", required=True, help="Exact topic and scope")
    parser.add_argument("--target-seconds", required=True, type=float)
    parser.add_argument("--chapters", type=int, default=None)
    parser.add_argument("--language-name", default="English")
    parser.add_argument("--language-code", default="eng")
    parser.add_argument("--seed", type=int, default=4205)
    parser.add_argument(
        "--no-avatar",
        action="store_true",
        help="Initialize an audio-led course without an instructor avatar",
    )
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    if args.target_seconds <= 0:
        raise SystemExit("--target-seconds must be positive")

    chapter_count = (
        args.chapters
        if args.chapters is not None
        else max(3, min(14, round(args.target_seconds / 60)))
    )
    if chapter_count < 1:
        raise SystemExit("--chapters must be at least 1")

    root = args.root.expanduser().resolve()
    reserved = [root / "course.json", root / "SCRIPT.md", root / "state"]
    existing = [str(path) for path in reserved if path.exists()]
    if existing:
        raise SystemExit(
            "Refusing to mutate an existing revision; choose a new directory. "
            f"Found: {', '.join(existing)}"
        )

    directories = [
        "assets/audio/chapters",
        "assets/instructor",
        "assets/avatar/audio",
        "assets/avatar/raw",
        "assets/avatar/qa",
        "compositions",
        "state",
        "review",
        "renders",
    ]
    for relative in directories:
        (root / relative).mkdir(parents=True, exist_ok=True)

    slug = slugify(args.title)
    created = datetime.now(timezone.utc).replace(microsecond=0).isoformat()
    revision_id = f"{slug}-{created.replace(':', '').replace('+00:00', 'z')}"

    course = {
        "schemaVersion": 1,
        "project": {
            "slug": slug,
            "title": args.title,
            "topic": args.topic,
            "targetSeconds": args.target_seconds,
            "revisionId": revision_id,
        },
        "audience": {
            "description": "",
            "prerequisites": [],
            "learningOutcomes": [],
        },
        "language": {"code": args.language_code, "name": args.language_name},
        "instructor": {
            "avatarEnabled": not args.no_avatar,
            "mode": "provided",
            "displayName": "",
            "identityReference": "",
            "canonicalPortrait": "assets/instructor/canonical.png",
            "appearanceLock": "",
            "voiceId": "",
            "seed": args.seed,
        },
        "content": {
            "chapterCount": chapter_count,
            "keyterms": [],
            "sourcePolicy": "primary",
        },
        "visual": {
            "width": 1280,
            "height": 720,
            "fps": 30,
            "styleBrief": "",
            "avatarDock": not args.no_avatar,
        },
    }

    pipeline_lock = {
        "schemaVersion": 1,
        "revisionId": revision_id,
        "createdAt": created,
        "schemaCheckedAt": None,
        "reasoningModel": "gpt-5.6-sol",
        "endpoints": ENDPOINTS,
        "fixed": {
            "tts": {
                "stability": 0.5,
                "apply_text_normalization": "auto",
                "maxConcurrency": 3,
            },
            "stt": {"tag_audio_events": False, "diarize": False},
            "avatar": {
                "prompt": LTX_PROMPT,
                "negative_prompt": LTX_NEGATIVE_PROMPT,
                "match_audio_length": True,
                "resolution": "square",
                "frames_per_second": 24,
                "num_inference_steps": 30,
                "guidance_scale": 1,
                "image_strength": 1,
                "generate_audio": True,
                "enable_prompt_expansion": False,
                "seed": args.seed,
                "video_quality": "maximum",
                "video_write_mode": "fast",
                "enable_safety_checker": False,
                "maxConcurrency": 3,
                "automaticRetries": 0,
            },
        },
    }

    chapter_lines = []
    for number in range(1, chapter_count + 1):
        chapter_lines.extend(
            [
                f"## {number:02d} — [Learner question]",
                "",
                "[Write speech-first narration here.]",
                "",
            ]
        )

    script = "\n".join(
        [
            f"# {args.title}",
            "",
            f"Target: {args.target_seconds:g} seconds at 115–135 spoken words/minute.",
            "",
            *chapter_lines,
        ]
    )
    sources = "\n".join(
        [
            "# Sources",
            "",
            "Use current primary sources. For every entry, state the exact claims supported.",
            "",
            "## Source 01",
            "",
            "- URL:",
            "- Publisher:",
            "- Accessed:",
            "- Claims supported:",
            "",
        ]
    )
    manual_qa = {
        "schemaVersion": 1,
        "status": "pending",
        "reviewer": "",
        "checkedAt": None,
        "checks": {
            "opening": False,
            "chapterTransitions": False,
            "codeScenes": False,
            "densestDiagram": False,
            "avatarBoundaryAtlas": args.no_avatar,
            "layoutAndCentering": False,
            "connectorAnchors": False,
            "finalFrame": False,
            "fullPlayback": False,
        },
        "notes": [],
    }

    atomic_json(root / "course.json", course)
    atomic_json(root / "state/pipeline-lock.json", pipeline_lock)
    atomic_json(root / "state/manual-qa.json", manual_qa)
    write_new(root / "SCRIPT.md", script)
    write_new(root / "SOURCES.md", sources)

    print(
        json.dumps(
            {
                "status": "created",
                "root": str(root),
                "revisionId": revision_id,
                "chapterCount": chapter_count,
                "avatarEnabled": not args.no_avatar,
            },
            indent=2,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
