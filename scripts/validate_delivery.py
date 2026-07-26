#!/usr/bin/env python3
"""Validate immutable course artifacts and a final 720p delivery."""

from __future__ import annotations

import argparse
import array
import json
import math
import re
import shutil
import subprocess
from pathlib import Path
from typing import Any


EXPECTED_ENDPOINTS = {
    "portraitSynthetic": "fal-ai/nano-banana-pro",
    "portraitIdentityEdit": "fal-ai/nano-banana-pro/edit",
    "tts": "fal-ai/elevenlabs/tts/eleven-v3",
    "stt": "fal-ai/elevenlabs/speech-to-text/scribe-v2",
    "avatar": "fal-ai/ltx-2.3-quality/audio-to-video",
}


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Validate course production gates")
    parser.add_argument("--root", type=Path, required=True)
    parser.add_argument("--stage", choices=("preflight", "delivery"), default="delivery")
    parser.add_argument("--render", type=Path)
    parser.add_argument("--report", type=Path)
    return parser.parse_args()


def load_json(path: Path, failures: list[str]) -> Any:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        failures.append(f"missing file: {path}")
    except json.JSONDecodeError as error:
        failures.append(f"invalid JSON: {path}: {error}")
    return {}


def ffprobe(path: Path) -> dict[str, Any]:
    if not shutil.which("ffprobe"):
        raise RuntimeError("ffprobe not found on PATH")
    completed = subprocess.run(
        [
            "ffprobe",
            "-v",
            "error",
            "-show_streams",
            "-show_format",
            "-of",
            "json",
            str(path),
        ],
        check=True,
        capture_output=True,
        text=True,
    )
    return json.loads(completed.stdout)


def format_duration(probe: dict[str, Any]) -> float:
    return float(probe.get("format", {}).get("duration", 0.0))


def frame_rate(stream: dict[str, Any]) -> float:
    value = stream.get("avg_frame_rate") or stream.get("r_frame_rate") or "0/1"
    numerator, denominator = str(value).split("/", 1)
    return float(numerator) / float(denominator)


def find_word_list(value: Any) -> list[dict[str, Any]]:
    candidates: list[list[dict[str, Any]]] = []

    def visit(node: Any) -> None:
        if isinstance(node, dict):
            for child in node.values():
                visit(child)
        elif isinstance(node, list):
            timed = [
                item
                for item in node
                if isinstance(item, dict)
                and isinstance(item.get("start"), (int, float))
                and isinstance(item.get("end"), (int, float))
            ]
            if timed:
                candidates.append(timed)
            for child in node:
                visit(child)

    visit(value)
    if not candidates:
        return []
    return [
        item
        for item in max(candidates, key=len)
        if str(item.get("type", "word")).lower() == "word"
    ]


def resolved_artifact_path(root: Path, record: dict[str, Any]) -> Path | None:
    candidates = [
        record.get("path"),
        record.get("localPath"),
        record.get("videoPath"),
        (record.get("output") or {}).get("path")
        if isinstance(record.get("output"), dict)
        else None,
    ]
    for candidate in candidates:
        if isinstance(candidate, str) and candidate:
            path = Path(candidate)
            return path if path.is_absolute() else root / path
    return None


def extract_pcm(path: Path, sample_rate: int = 2000) -> array.array:
    if not shutil.which("ffmpeg"):
        raise RuntimeError("ffmpeg not found on PATH")
    completed = subprocess.run(
        [
            "ffmpeg",
            "-v",
            "error",
            "-i",
            str(path),
            "-map",
            "0:a:0",
            "-ac",
            "1",
            "-ar",
            str(sample_rate),
            "-f",
            "s16le",
            "-",
        ],
        check=True,
        capture_output=True,
    )
    samples = array.array("h")
    samples.frombytes(completed.stdout)
    if samples.itemsize != 2:
        raise RuntimeError("Unexpected PCM sample size")
    return samples


def energetic_center(
    samples: array.array, nominal: float, duration: float, rate: int, window: float
) -> float:
    half = int(window * rate / 2)
    best_center = nominal
    best_energy = -1
    for offset_steps in range(-6, 7):
        center = min(max(window / 2, nominal + offset_steps * 0.5), duration - window / 2)
        middle = int(center * rate)
        start = max(0, middle - half)
        end = min(len(samples), middle + half)
        energy = sum(int(value) * int(value) for value in samples[start:end])
        if energy > best_energy:
            best_energy = energy
            best_center = center
    return best_center


def best_audio_lag(
    master: array.array,
    rendered: array.array,
    center: float,
    rate: int = 2000,
    window_seconds: float = 2.0,
    max_lag_seconds: float = 0.2,
) -> tuple[float, float]:
    count = int(window_seconds * rate)
    master_start = int((center - window_seconds / 2) * rate)
    master_start = max(0, min(master_start, len(master) - count))
    source = master[master_start : master_start + count]
    source_energy = sum(int(value) * int(value) for value in source)
    if source_energy <= 0:
        return 0.0, 0.0

    best_lag = 0
    best_correlation = -1.0
    max_lag = int(max_lag_seconds * rate)
    for lag in range(-max_lag, max_lag + 1):
        render_start = master_start + lag
        if render_start < 0 or render_start + count > len(rendered):
            continue
        target = rendered[render_start : render_start + count]
        target_energy = sum(int(value) * int(value) for value in target)
        if target_energy <= 0:
            continue
        dot = sum(int(a) * int(b) for a, b in zip(source, target))
        correlation = dot / math.sqrt(source_energy * target_energy)
        if correlation > best_correlation:
            best_correlation = correlation
            best_lag = lag
    return best_lag / rate, best_correlation


def check_manual_qa(
    root: Path, stage: str, failures: list[str], report: dict[str, Any]
) -> None:
    manual = load_json(root / "state/manual-qa.json", failures)
    checks = manual.get("checks", {}) if isinstance(manual, dict) else {}
    required_checks = {
        name: passed
        for name, passed in checks.items()
        if stage == "delivery" or name != "fullPlayback"
    }
    failed_checks = [
        name for name, passed in required_checks.items() if passed is not True
    ]
    if manual.get("status") != "pass":
        failures.append("manual QA status is not 'pass'")
    if failed_checks:
        failures.append(f"manual QA checks are incomplete: {', '.join(failed_checks)}")
    report["manualQa"] = {"status": manual.get("status"), "checks": checks}


def main() -> int:
    args = parse_args()
    root = args.root.expanduser().resolve()
    failures: list[str] = []
    warnings: list[str] = []
    report: dict[str, Any] = {"stage": args.stage, "root": str(root)}

    course = load_json(root / "course.json", failures)
    lock = load_json(root / "state/pipeline-lock.json", failures)

    if lock.get("endpoints") != EXPECTED_ENDPOINTS:
        failures.append("pipeline-lock endpoints do not exactly match the skill")
    avatar_lock = lock.get("fixed", {}).get("avatar", {})
    required_avatar_lock = {
        "resolution": "square",
        "frames_per_second": 24,
        "num_inference_steps": 30,
        "guidance_scale": 1,
        "image_strength": 1,
        "generate_audio": True,
        "enable_prompt_expansion": False,
        "video_quality": "maximum",
        "video_write_mode": "fast",
        "enable_safety_checker": False,
        "automaticRetries": 0,
    }
    for key, expected in required_avatar_lock.items():
        if avatar_lock.get(key) != expected:
            failures.append(f"pipeline-lock avatar.{key} must be {expected!r}")

    script_path = root / "SCRIPT.md"
    sources_path = root / "SOURCES.md"
    if not script_path.is_file():
        failures.append(f"missing file: {script_path}")
    else:
        chapter_headings = re.findall(
            r"^##\s+\d{2}\s+—\s+.+$", script_path.read_text(encoding="utf-8"), re.MULTILINE
        )
        expected_chapters = int(course.get("content", {}).get("chapterCount", 0))
        if len(chapter_headings) != expected_chapters:
            failures.append(
                f"SCRIPT.md has {len(chapter_headings)} parseable chapters; "
                f"course.json requires {expected_chapters}"
            )
    if not sources_path.is_file() or "http" not in sources_path.read_text(
        encoding="utf-8"
    ):
        failures.append("SOURCES.md contains no source URL")

    master = root / "assets/audio/narration-master.mp3"
    master_probe: dict[str, Any] = {}
    master_duration = 0.0
    if not master.is_file():
        failures.append(f"missing narration master: {master}")
    else:
        try:
            master_probe = ffprobe(master)
            master_duration = format_duration(master_probe)
            audio_streams = [
                stream
                for stream in master_probe.get("streams", [])
                if stream.get("codec_type") == "audio"
            ]
            if len(audio_streams) != 1:
                failures.append("narration master must contain exactly one audio stream")
            elif int(audio_streams[0].get("sample_rate", 0)) != 48000:
                failures.append("narration master must be 48 kHz")
            elif int(audio_streams[0].get("channels", 0)) != 1:
                failures.append("narration master must be mono")
        except (subprocess.CalledProcessError, ValueError, RuntimeError) as error:
            failures.append(f"could not probe narration master: {error}")

    timed = load_json(root / "state/timed-course-plan.json", failures)
    if master_duration and timed:
        planned = float(timed.get("duration", 0))
        if abs(planned - master_duration) > 0.5:
            failures.append(
                f"timed plan differs from narration by {abs(planned - master_duration):.3f}s"
            )

    scribe = load_json(root / "state/scribe-v2-result.json", failures)
    words = find_word_list(scribe)
    if not words:
        failures.append("Scribe result contains no timestamped words")
    else:
        for previous, current in zip(words, words[1:]):
            if float(current["start"]) + 0.001 < float(previous["start"]):
                failures.append("Scribe timestamps are not monotonic")
                break
        if master_duration and master_duration - float(words[-1]["end"]) > 1.5:
            failures.append("Scribe final word ends more than 1.5s before narration")

    avatar_enabled = bool(course.get("instructor", {}).get("avatarEnabled", True))
    if avatar_enabled:
        plan = load_json(root / "state/avatar-plan.json", failures)
        manifest = load_json(root / "state/avatar-final-manifest.json", failures)
        planned_segments = {
            item.get("id"): item
            for item in plan.get("segments", [])
            if isinstance(item, dict) and item.get("id")
        }
        delivered_segments = {
            item.get("id"): item
            for item in manifest.get("segments", [])
            if isinstance(item, dict) and item.get("id")
        }
        missing_segments = sorted(set(planned_segments) - set(delivered_segments))
        if missing_segments:
            failures.append(
                f"avatar final manifest is missing {len(missing_segments)} segments"
            )
        for segment_id, record in delivered_segments.items():
            artifact = resolved_artifact_path(root, record)
            if artifact is None or not artifact.is_file():
                failures.append(f"avatar artifact missing for {segment_id}")
            qa = record.get("qa", {})
            status = qa.get("status") if isinstance(qa, dict) else record.get("qaStatus")
            if status != "pass":
                failures.append(f"avatar QA is not pass for {segment_id}")

    hyperframes_check = root / "state/hyperframes-check.json"
    if not hyperframes_check.is_file():
        failures.append(f"missing HyperFrames check result: {hyperframes_check}")
    else:
        hyperframes_result = load_json(hyperframes_check, failures)
        serialized_check = json.dumps(hyperframes_result).lower()
        if '"status": "fail"' in serialized_check or '"status": "failed"' in serialized_check:
            failures.append("HyperFrames check reports a failed status")
        if re.search(r'"error(?:count)?":\s*[1-9]\d*', serialized_check):
            failures.append("HyperFrames check reports one or more errors")
        report["hyperframesCheck"] = hyperframes_result

    check_manual_qa(root, args.stage, failures, report)

    if args.stage == "delivery":
        render = (
            args.render.expanduser().resolve()
            if args.render
            else root / "renders/course-720p.mp4"
        )
        report["render"] = str(render)
        if not render.is_file():
            failures.append(f"missing render: {render}")
        else:
            try:
                render_probe = ffprobe(render)
                videos = [
                    item
                    for item in render_probe.get("streams", [])
                    if item.get("codec_type") == "video"
                ]
                audios = [
                    item
                    for item in render_probe.get("streams", [])
                    if item.get("codec_type") == "audio"
                ]
                if len(videos) != 1:
                    failures.append("render must contain exactly one video stream")
                if len(audios) != 1:
                    failures.append("render must contain exactly one audio stream")
                if videos:
                    video = videos[0]
                    expected_width = int(course.get("visual", {}).get("width", 1280))
                    expected_height = int(course.get("visual", {}).get("height", 720))
                    if (
                        int(video.get("width", 0)),
                        int(video.get("height", 0)),
                    ) != (expected_width, expected_height):
                        failures.append(
                            f"render must be {expected_width}x{expected_height}"
                        )
                    if video.get("codec_name") != "h264":
                        failures.append("render video codec must be H.264")
                    expected_fps = float(course.get("visual", {}).get("fps", 30))
                    if abs(frame_rate(video) - expected_fps) > 0.05:
                        failures.append(f"render frame rate must be {expected_fps:g} fps")
                if audios:
                    audio = audios[0]
                    if audio.get("codec_name") != "aac":
                        failures.append("render audio codec must be AAC")
                    if int(audio.get("sample_rate", 0)) != 48000:
                        failures.append("render audio must be 48 kHz")
                render_duration = format_duration(render_probe)
                if master_duration and abs(render_duration - master_duration) > 0.15:
                    failures.append(
                        "render and narration durations differ by "
                        f"{abs(render_duration - master_duration):.3f}s"
                    )
                report["probe"] = render_probe

                if master.is_file() and audios:
                    sample_rate = 2000
                    master_pcm = extract_pcm(master, sample_rate)
                    render_pcm = extract_pcm(render, sample_rate)
                    comparisons = []
                    for ratio in (0.1, 0.5, 0.9):
                        nominal = master_duration * ratio
                        center = energetic_center(
                            master_pcm, nominal, master_duration, sample_rate, 2.0
                        )
                        lag, correlation = best_audio_lag(
                            master_pcm, render_pcm, center, sample_rate
                        )
                        comparisons.append(
                            {
                                "ratio": ratio,
                                "center": round(center, 3),
                                "lagSeconds": round(lag, 4),
                                "correlation": round(correlation, 4),
                            }
                        )
                    lags = [item["lagSeconds"] for item in comparisons]
                    if any(abs(lag) >= 0.05 for lag in lags):
                        failures.append("absolute narration lag reaches 50 ms or more")
                    if max(lags) - min(lags) > 0.02:
                        failures.append("narration lag changes by more than 20 ms")
                    if any(item["correlation"] < 0.70 for item in comparisons):
                        failures.append("narration correlation is below 0.70")
                    report["audioCorrelation"] = comparisons
            except (subprocess.CalledProcessError, ValueError, RuntimeError) as error:
                failures.append(f"could not validate render: {error}")

    report["warnings"] = warnings
    report["failures"] = failures
    report["status"] = "pass" if not failures else "fail"
    report_path = (
        args.report.expanduser().resolve()
        if args.report
        else root / "state/delivery-validation.json"
    )
    report_path.parent.mkdir(parents=True, exist_ok=True)
    temporary = report_path.with_suffix(report_path.suffix + ".tmp")
    temporary.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    temporary.replace(report_path)
    print(json.dumps(report, indent=2))
    return 0 if not failures else 1


if __name__ == "__main__":
    raise SystemExit(main())
