#!/usr/bin/env python3
"""Dependency-free repository checks for AI Course Creator."""

from __future__ import annotations

import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
PYTHON = sys.executable


def run(*arguments: str, expect: int = 0) -> subprocess.CompletedProcess[str]:
    completed = subprocess.run(
        [PYTHON, *arguments],
        text=True,
        capture_output=True,
    )
    if completed.returncode != expect:
        raise AssertionError(
            f"Expected exit {expect}, got {completed.returncode}\n"
            f"stdout:\n{completed.stdout}\nstderr:\n{completed.stderr}"
        )
    return completed


def assert_endpoint_lock(project: Path) -> None:
    lock = json.loads((project / "state/pipeline-lock.json").read_text())
    assert lock["endpoints"] == {
        "portraitSynthetic": "fal-ai/nano-banana-pro",
        "portraitIdentityEdit": "fal-ai/nano-banana-pro/edit",
        "tts": "fal-ai/elevenlabs/tts/eleven-v3",
        "stt": "fal-ai/elevenlabs/speech-to-text/scribe-v2",
        "avatar": "fal-ai/ltx-2.3-quality/audio-to-video",
    }
    avatar = lock["fixed"]["avatar"]
    assert avatar["resolution"] == "square"
    assert avatar["frames_per_second"] == 24
    assert avatar["num_inference_steps"] == 30
    assert avatar["automaticRetries"] == 0


def make_audio(path: Path, duration: float) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run(
        [
            "ffmpeg",
            "-v",
            "error",
            "-y",
            "-f",
            "lavfi",
            "-i",
            f"sine=frequency=440:duration={duration}",
            "-ac",
            "1",
            "-ar",
            "48000",
            str(path),
        ],
        check=True,
    )


def make_scribe(duration: float) -> dict:
    words = []
    index = 0
    time = 0.1
    while time < duration - 0.3:
        end = min(time + 0.28, duration - 0.1)
        text = f"word{index}"
        if abs(time - 7.6) < 0.3 or abs(time - 15.6) < 0.3:
            text += "."
        words.append({"type": "word", "text": text, "start": time, "end": end})
        time += 0.5
        index += 1
    return {"language_code": "eng", "words": words}


def main() -> int:
    skill = (ROOT / "SKILL.md").read_text(encoding="utf-8")
    assert skill.startswith("---\n")
    assert "name: ai-course-creator" in skill[:1200]
    for relative in (
        "references/contract.md",
        "references/endpoints.md",
        "references/qa-gates.md",
        "references/platforms.md",
        "scripts/init_course.py",
        "scripts/build_avatar_plan.py",
        "scripts/validate_delivery.py",
        "scripts/install_skill.py",
    ):
        assert (ROOT / relative).is_file(), relative

    with tempfile.TemporaryDirectory() as temporary:
        base = Path(temporary)
        project = base / "course"
        run(
            str(ROOT / "scripts/init_course.py"),
            str(project),
            "--title",
            "Portable Systems Course",
            "--topic",
            "A topic-independent test fixture",
            "--target-seconds",
            "180",
            "--no-avatar",
        )
        course = json.loads((project / "course.json").read_text())
        assert course["content"]["chapterCount"] == 3
        assert course["instructor"]["avatarEnabled"] is False
        assert_endpoint_lock(project)

        duplicate = run(
            str(ROOT / "scripts/init_course.py"),
            str(project),
            "--title",
            "Must Fail",
            "--topic",
            "Immutable revision check",
            "--target-seconds",
            "180",
            expect=1,
        )
        assert "Refusing to mutate" in duplicate.stderr

        if shutil.which("ffmpeg") and shutil.which("ffprobe"):
            master = project / "assets/audio/narration-master.mp3"
            make_audio(master, 12.0)
            (project / "state/scribe-v2-result.json").write_text(
                json.dumps(make_scribe(12.0))
            )
            (project / "state/timed-course-plan.json").write_text(
                json.dumps(
                    {
                        "duration": 12.0,
                        "chapters": [
                            {"id": "01", "title": "One", "start": 0.0},
                            {"id": "02", "title": "Two", "start": 4.0},
                            {"id": "03", "title": "Three", "start": 8.0},
                        ],
                    }
                )
            )
            (project / "SOURCES.md").write_text(
                "# Sources\n\n- https://example.com — fixture\n"
            )
            manual_path = project / "state/manual-qa.json"
            manual = json.loads(manual_path.read_text())
            manual["status"] = "pass"
            manual["checks"] = {name: True for name in manual["checks"]}
            manual_path.write_text(json.dumps(manual))
            (project / "state/hyperframes-check.json").write_text(
                json.dumps({"status": "pass", "errorCount": 0})
            )
            run(
                str(ROOT / "scripts/validate_delivery.py"),
                "--root",
                str(project),
                "--stage",
                "preflight",
            )

            avatar_project = base / "avatar-course"
            run(
                str(ROOT / "scripts/init_course.py"),
                str(avatar_project),
                "--title",
                "Avatar Timing Fixture",
                "--topic",
                "Pause-aligned generic segmentation",
                "--target-seconds",
                "24",
                "--chapters",
                "1",
            )
            make_audio(
                avatar_project / "assets/audio/narration-master.mp3",
                24.0,
            )
            (avatar_project / "state/scribe-v2-result.json").write_text(
                json.dumps(make_scribe(24.0))
            )
            (avatar_project / "state/timed-course-plan.json").write_text(
                json.dumps(
                    {
                        "duration": 24.0,
                        "chapters": [
                            {"id": "01", "title": "Generic question", "start": 0.0}
                        ],
                    }
                )
            )
            run(
                str(ROOT / "scripts/build_avatar_plan.py"),
                "--root",
                str(avatar_project),
            )
            plan = json.loads(
                (avatar_project / "state/avatar-plan.json").read_text()
            )
            assert plan["opening"]["avatarVisible"] is False
            assert 6.3 <= plan["opening"]["revealAt"] <= 8.2
            assert len(plan["segments"]) >= 2
            for segment in plan["segments"]:
                assert 5.25 <= segment["duration"] <= 8.75
                assert (avatar_project / segment["audioSlice"]).is_file()

        install_root = base / "workspace"
        dry = run(
            str(ROOT / "scripts/install_skill.py"),
            "--platform",
            "codex",
            "claude",
            "antigravity",
            "--scope",
            "project",
            "--project-root",
            str(install_root),
            "--dry-run",
        )
        assert ".codex/skills/ai-course-creator" in dry.stdout
        assert ".claude/skills/ai-course-creator" in dry.stdout
        assert ".agents/skills/ai-course-creator" in dry.stdout

    print("all repository checks passed")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
