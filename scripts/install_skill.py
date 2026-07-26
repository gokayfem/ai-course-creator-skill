#!/usr/bin/env python3
"""Install the canonical Agent Skill into supported discovery locations."""

from __future__ import annotations

import argparse
import shutil
import tempfile
from datetime import datetime, timezone
from pathlib import Path


SKILL_NAME = "ai-course-creator"
PLATFORMS = ("codex", "claude", "hermes", "antigravity")
PAYLOAD = ("SKILL.md", "VERSION", "agents", "references", "scripts")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Install AI Course Creator skill")
    parser.add_argument(
        "--platform",
        nargs="+",
        choices=(*PLATFORMS, "all"),
        default=["all"],
    )
    parser.add_argument("--scope", choices=("user", "project"), default="user")
    parser.add_argument(
        "--project-root",
        type=Path,
        help="Required for project-scoped installation",
    )
    parser.add_argument(
        "--force",
        action="store_true",
        help="Back up and replace an existing installation",
    )
    parser.add_argument("--dry-run", action="store_true")
    return parser.parse_args()


def target_for(platform: str, scope: str, project_root: Path | None) -> Path:
    if scope == "user":
        home = Path.home()
        targets = {
            "codex": home / ".codex/skills" / SKILL_NAME,
            "claude": home / ".claude/skills" / SKILL_NAME,
            "hermes": home / ".hermes/skills" / SKILL_NAME,
            "antigravity": home / ".gemini/config/skills" / SKILL_NAME,
        }
        return targets[platform]

    if project_root is None:
        raise SystemExit("--project-root is required when --scope project")
    root = project_root.expanduser().resolve()
    if platform == "hermes":
        raise SystemExit("Hermes supports this skill at user scope; use --scope user")
    targets = {
        "codex": root / ".codex/skills" / SKILL_NAME,
        "claude": root / ".claude/skills" / SKILL_NAME,
        "antigravity": root / ".agents/skills" / SKILL_NAME,
    }
    return targets[platform]


def validate_payload(root: Path) -> None:
    missing = [name for name in PAYLOAD if not (root / name).exists()]
    if missing:
        raise SystemExit(f"Skill payload is incomplete: {', '.join(missing)}")
    text = (root / "SKILL.md").read_text(encoding="utf-8")
    if not text.startswith("---\n") or "name: ai-course-creator" not in text[:1200]:
        raise SystemExit("SKILL.md frontmatter is missing or has the wrong name")
    required_references = ("contract.md", "endpoints.md", "qa-gates.md", "platforms.md")
    for name in required_references:
        if not (root / "references" / name).is_file():
            raise SystemExit(f"Missing reference: references/{name}")


def copy_payload(source: Path, destination: Path) -> None:
    destination.mkdir(parents=True, exist_ok=False)
    for name in PAYLOAD:
        source_item = source / name
        target_item = destination / name
        if source_item.is_dir():
            shutil.copytree(
                source_item,
                target_item,
                ignore=shutil.ignore_patterns(
                    "__pycache__", "*.pyc", ".DS_Store", "test_*"
                ),
            )
        else:
            shutil.copy2(source_item, target_item)


def main() -> int:
    args = parse_args()
    source = Path(__file__).resolve().parents[1]
    validate_payload(source)

    platforms = list(PLATFORMS) if "all" in args.platform else list(dict.fromkeys(args.platform))
    if args.scope == "project" and "hermes" in platforms:
        raise SystemExit("Hermes project scope is unsupported; install it at user scope")

    operations = [
        (platform, target_for(platform, args.scope, args.project_root))
        for platform in platforms
    ]
    for platform, target in operations:
        if target.exists() and not args.force:
            raise SystemExit(
                f"{platform} target already exists: {target}. "
                "Use --force to create a backup and replace it."
            )

    if args.dry_run:
        for platform, target in operations:
            print(f"would install {platform}: {target}")
        return 0

    timestamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    for platform, target in operations:
        target.parent.mkdir(parents=True, exist_ok=True)
        if target.exists():
            backup = target.with_name(f"{target.name}.backup-{timestamp}")
            if backup.exists():
                raise SystemExit(f"Backup target already exists: {backup}")
            target.rename(backup)
            print(f"backed up {platform}: {backup}")

        staging_parent = target.parent
        staging = Path(
            tempfile.mkdtemp(prefix=f".{SKILL_NAME}.installing-", dir=staging_parent)
        )
        try:
            staging.rmdir()
            copy_payload(source, staging)
            validate_payload(staging)
            staging.rename(target)
        except Exception:
            if staging.exists():
                shutil.rmtree(staging)
            raise
        print(f"installed {platform}: {target}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
