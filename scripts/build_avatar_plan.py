#!/usr/bin/env python3
"""Build pause-aligned avatar segments and exact WAV slices from Scribe v2."""

from __future__ import annotations

import argparse
import json
import math
import shutil
import subprocess
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Iterable


MIN_SECONDS = 5.25
TARGET_SECONDS = 7.8
MAX_SECONDS = 8.75
OPENING_MIN = 6.3
OPENING_MAX = 8.2
LTX_FPS = 24


@dataclass(frozen=True)
class Word:
    text: str
    start: float
    end: float


@dataclass(frozen=True)
class Boundary:
    time: float
    gap: float
    sentence_end: bool


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Create a Scribe-aligned avatar plan and WAV slices."
    )
    parser.add_argument("--root", type=Path, required=True)
    parser.add_argument(
        "--plan-only",
        action="store_true",
        help="Write the plan without invoking ffmpeg",
    )
    parser.add_argument(
        "--force",
        action="store_true",
        help="Replace an unsubmitted plan and its WAV slices",
    )
    return parser.parse_args()


def load_json(path: Path) -> Any:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError as error:
        raise SystemExit(f"Missing required file: {path}") from error
    except json.JSONDecodeError as error:
        raise SystemExit(f"Invalid JSON in {path}: {error}") from error


def atomic_json(path: Path, value: Any) -> None:
    temporary = path.with_suffix(path.suffix + ".tmp")
    temporary.write_text(
        json.dumps(value, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    temporary.replace(path)


def ffprobe_duration(path: Path) -> float:
    if not shutil.which("ffprobe"):
        raise SystemExit("ffprobe is required but was not found on PATH")
    completed = subprocess.run(
        [
            "ffprobe",
            "-v",
            "error",
            "-show_entries",
            "format=duration",
            "-of",
            "default=noprint_wrappers=1:nokey=1",
            str(path),
        ],
        check=True,
        capture_output=True,
        text=True,
    )
    return float(completed.stdout.strip())


def candidate_word_lists(value: Any) -> Iterable[list[dict[str, Any]]]:
    if isinstance(value, dict):
        for child in value.values():
            yield from candidate_word_lists(child)
    elif isinstance(value, list):
        if value and all(isinstance(item, dict) for item in value):
            timed = [
                item
                for item in value
                if isinstance(item.get("start"), (int, float))
                and isinstance(item.get("end"), (int, float))
            ]
            if timed:
                yield timed
        for child in value:
            yield from candidate_word_lists(child)


def extract_words(scribe: Any) -> list[Word]:
    candidates = list(candidate_word_lists(scribe))
    if not candidates:
        raise SystemExit("No timestamped entries found in Scribe result")
    entries = max(candidates, key=len)
    words = []
    for entry in entries:
        entry_type = str(entry.get("type", "word")).lower()
        if entry_type != "word":
            continue
        text = str(entry.get("text") or entry.get("word") or "").strip()
        if not text:
            continue
        start = float(entry["start"])
        end = float(entry["end"])
        if start < 0 or end < start:
            raise SystemExit(f"Invalid word timestamp: {entry}")
        words.append(Word(text=text, start=start, end=end))
    if not words:
        raise SystemExit("Scribe result contains no entries with type == 'word'")
    for previous, current in zip(words, words[1:]):
        if current.start + 0.001 < previous.start:
            raise SystemExit("Scribe word timestamps are not monotonic")
    return words


def snap(value: float) -> float:
    return round(round(value * LTX_FPS) / LTX_FPS, 6)


def make_boundaries(words: list[Word], start: float, end: float) -> list[Boundary]:
    boundaries: dict[float, Boundary] = {}
    for current, following in zip(words, words[1:]):
        gap = max(0.0, following.start - current.end)
        sentence_end = current.text.rstrip().endswith((".", "?", "!", ":", ";"))
        if gap < 0.06 and not sentence_end:
            continue
        time = snap((current.end + following.start) / 2)
        if start + 0.25 < time < end - 0.25:
            candidate = Boundary(time=time, gap=gap, sentence_end=sentence_end)
            existing = boundaries.get(time)
            if existing is None or (candidate.gap, candidate.sentence_end) > (
                existing.gap,
                existing.sentence_end,
            ):
                boundaries[time] = candidate
    return sorted(boundaries.values(), key=lambda item: item.time)


def select_opening_reveal(words: list[Word], duration: float) -> float:
    low = min(OPENING_MIN, duration)
    high = min(OPENING_MAX, duration)
    if high <= 0:
        return 0.0
    candidates = make_boundaries(words, max(0.0, low - 0.5), high + 0.5)
    in_window = [item for item in candidates if low <= item.time <= high]
    if in_window:
        best = max(
            in_window,
            key=lambda item: (
                item.gap + (0.35 if item.sentence_end else 0.0),
                -abs(item.time - 7.2),
            ),
        )
        return best.time
    return snap(min(max(7.2, low), high))


def partition_interval(
    start: float, end: float, boundaries: list[Boundary]
) -> list[tuple[float, float]]:
    start = snap(start)
    end = snap(end)
    if end - start < MIN_SECONDS:
        raise SystemExit(
            f"Avatar interval {start:.3f}–{end:.3f}s is shorter than "
            f"{MIN_SECONDS:.2f}s; move the chapter boundary to a stronger pause"
        )

    boundary_map = {item.time: item for item in boundaries}
    nodes = [start]
    nodes.extend(item.time for item in boundaries if start < item.time < end)
    nodes.append(end)
    nodes = sorted(set(nodes))

    costs = [math.inf] * len(nodes)
    previous: list[int | None] = [None] * len(nodes)
    costs[0] = 0.0

    for target_index in range(1, len(nodes)):
        for source_index in range(target_index):
            segment_duration = nodes[target_index] - nodes[source_index]
            if segment_duration < MIN_SECONDS - 1e-6:
                continue
            if segment_duration > MAX_SECONDS + 1e-6:
                continue
            boundary = boundary_map.get(nodes[target_index])
            boundary_penalty = 0.0
            if boundary is not None:
                boundary_penalty += max(0.0, 0.22 - boundary.gap) * 0.8
                if boundary.sentence_end:
                    boundary_penalty -= 0.12
            duration_penalty = ((segment_duration - TARGET_SECONDS) / 2.0) ** 2
            candidate_cost = costs[source_index] + duration_penalty + boundary_penalty
            if candidate_cost < costs[target_index]:
                costs[target_index] = candidate_cost
                previous[target_index] = source_index

    if not math.isfinite(costs[-1]):
        raise SystemExit(
            f"Could not partition {start:.3f}–{end:.3f}s into "
            f"{MIN_SECONDS:.2f}–{MAX_SECONDS:.2f}s pause-aligned segments. "
            "Adjust the script pauses or chapter boundary; do not force unsafe cuts."
        )

    indices = []
    cursor: int | None = len(nodes) - 1
    while cursor is not None:
        indices.append(cursor)
        cursor = previous[cursor]
    indices.reverse()
    return [(nodes[a], nodes[b]) for a, b in zip(indices, indices[1:])]


def slice_audio(master: Path, output: Path, start: float, duration: float) -> None:
    if not shutil.which("ffmpeg"):
        raise SystemExit("ffmpeg is required but was not found on PATH")
    output.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run(
        [
            "ffmpeg",
            "-v",
            "error",
            "-y",
            "-i",
            str(master),
            "-ss",
            f"{start:.6f}",
            "-t",
            f"{duration:.6f}",
            "-map",
            "0:a:0",
            "-ac",
            "1",
            "-ar",
            "48000",
            "-c:a",
            "pcm_s16le",
            str(output),
        ],
        check=True,
    )


def main() -> int:
    args = parse_args()
    root = args.root.expanduser().resolve()
    course = load_json(root / "course.json")
    scribe = load_json(root / "state/scribe-v2-result.json")
    timed = load_json(root / "state/timed-course-plan.json")
    master = root / "assets/audio/narration-master.mp3"
    if not master.is_file():
        raise SystemExit(f"Missing narration master: {master}")

    output_plan = root / "state/avatar-plan.json"
    if output_plan.exists() and not args.force:
        raise SystemExit(
            f"Refusing to replace immutable plan: {output_plan}. "
            "Use a new revision, or --force only before any avatar request."
        )

    avatar_enabled = bool(course.get("instructor", {}).get("avatarEnabled", True))
    duration = ffprobe_duration(master)
    planned_duration = float(timed.get("duration", duration))
    if abs(duration - planned_duration) > 0.5:
        raise SystemExit(
            f"Timed plan duration {planned_duration:.3f}s differs from narration "
            f"{duration:.3f}s by more than 0.5s"
        )

    if not avatar_enabled:
        plan = {
            "schemaVersion": 1,
            "enabled": False,
            "duration": duration,
            "opening": {"start": 0.0, "end": duration, "avatarVisible": False},
            "segments": [],
        }
        atomic_json(output_plan, plan)
        print(json.dumps({"status": "created", "segments": 0, "avatarEnabled": False}))
        return 0

    words = extract_words(scribe)
    chapters = timed.get("chapters")
    if not isinstance(chapters, list) or not chapters:
        raise SystemExit("timed-course-plan.json must contain a non-empty chapters list")

    normalized_chapters = []
    for index, chapter in enumerate(chapters):
        if not isinstance(chapter, dict) or "start" not in chapter:
            raise SystemExit(f"Invalid chapter at index {index}")
        normalized_chapters.append(
            {
                "id": str(chapter.get("id", index + 1)).zfill(2),
                "title": str(chapter.get("title", f"Chapter {index + 1}")),
                "start": float(chapter["start"]),
            }
        )
    normalized_chapters.sort(key=lambda item: item["start"])
    if abs(normalized_chapters[0]["start"]) > 0.1:
        raise SystemExit("The first chapter must start at 0")
    for previous, current in zip(normalized_chapters, normalized_chapters[1:]):
        if current["start"] <= previous["start"]:
            raise SystemExit("Chapter starts must be strictly increasing")

    opening_reveal = select_opening_reveal(words, duration)
    segments = []
    global_index = 0
    canonical = str(
        course.get("instructor", {}).get(
            "canonicalPortrait", "assets/instructor/canonical.png"
        )
    )

    for chapter_index, chapter in enumerate(normalized_chapters):
        chapter_start = float(chapter["start"])
        chapter_end = (
            float(normalized_chapters[chapter_index + 1]["start"])
            if chapter_index + 1 < len(normalized_chapters)
            else duration
        )
        segment_start = max(chapter_start, opening_reveal if chapter_index == 0 else 0)
        segment_end = min(chapter_end, duration)
        if segment_end - segment_start < MIN_SECONDS:
            raise SystemExit(
                f"Chapter {chapter['id']} has only "
                f"{segment_end - segment_start:.3f}s available for avatar generation"
            )
        boundaries = make_boundaries(words, segment_start, segment_end)
        intervals = partition_interval(segment_start, segment_end, boundaries)

        previous_segment_id = None
        for chapter_segment_index, (start, end) in enumerate(intervals):
            global_index += 1
            segment_id = f"ch{chapter['id']}-s{chapter_segment_index + 1:03d}"
            relative_audio = f"assets/avatar/audio/{segment_id}.wav"
            relative_video = f"assets/avatar/raw/{segment_id}.mp4"
            relative_final = f"assets/avatar/qa/{segment_id}-final.png"
            reset = chapter_segment_index == 0
            input_image = (
                canonical
                if reset
                else f"assets/avatar/qa/{previous_segment_id}-final.png"
            )
            segment_duration = round(end - start, 6)
            segment = {
                "id": segment_id,
                "globalIndex": global_index,
                "chapterId": chapter["id"],
                "chapterTitle": chapter["title"],
                "chapterSegmentIndex": chapter_segment_index,
                "chainId": f"chapter-{chapter['id']}",
                "start": start,
                "end": end,
                "duration": segment_duration,
                "expectedFrames": round(segment_duration * LTX_FPS),
                "fps": LTX_FPS,
                "resetAnchor": reset,
                "inputImage": input_image,
                "audioSlice": relative_audio,
                "rawVideo": relative_video,
                "finalFrame": relative_final,
                "previousSegmentId": previous_segment_id,
            }
            segments.append(segment)
            previous_segment_id = segment_id

            output_audio = root / relative_audio
            if output_audio.exists() and not args.force:
                raise SystemExit(f"Refusing to replace existing slice: {output_audio}")
            if not args.plan_only:
                slice_audio(master, output_audio, start, segment_duration)

    plan = {
        "schemaVersion": 1,
        "enabled": True,
        "duration": duration,
        "narrationMaster": "assets/audio/narration-master.mp3",
        "ltxFps": LTX_FPS,
        "segmentPolicy": {
            "minimumSeconds": MIN_SECONDS,
            "targetSeconds": TARGET_SECONDS,
            "maximumSeconds": MAX_SECONDS,
            "automaticRetries": 0,
            "maxIndependentChains": 3,
        },
        "opening": {
            "start": 0.0,
            "end": opening_reveal,
            "avatarVisible": False,
            "revealAt": opening_reveal,
        },
        "segments": segments,
    }
    output_plan.parent.mkdir(parents=True, exist_ok=True)
    atomic_json(output_plan, plan)
    print(
        json.dumps(
            {
                "status": "created",
                "plan": str(output_plan),
                "segments": len(segments),
                "chapters": len(normalized_chapters),
                "openingReveal": opening_reveal,
                "audioSliced": not args.plan_only,
            },
            indent=2,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
