# Platform installation contract

The repository root is one canonical Agent Skill. Do not fork or maintain platform-specific copies.

## Supported discovery targets

| Platform | User scope | Project scope |
|---|---|---|
| OpenAI Codex | `~/.codex/skills/ai-course-creator` | `.codex/skills/ai-course-creator` |
| Claude Code | `~/.claude/skills/ai-course-creator` | `.claude/skills/ai-course-creator` |
| Hermes Agent | `~/.hermes/skills/ai-course-creator` | Use user scope |
| Google Antigravity | `~/.gemini/config/skills/ai-course-creator` | `.agents/skills/ai-course-creator` |

Antigravity still recognizes legacy `.agent/skills`, but new installs use `.agents/skills`.

Agents that implement the open Agent Skills `SKILL.md` format can install the repository through their package manager or copy the payload directory unchanged.

## Installer behavior

Run:

```bash
python3 scripts/install_skill.py --platform all --scope user
```

The installer:

- copies one identical payload to every selected target;
- refuses to replace an existing installation unless `--force` is explicit;
- renames a replaced install to a timestamped backup;
- does not copy `.git`, tests, build artifacts, or local secrets;
- validates the installed `SKILL.md` and required references.

For a project-scoped install:

```bash
python3 scripts/install_skill.py \
  --platform antigravity \
  --scope project \
  --project-root /absolute/path/to/project
```

## Runtime capability note

The skill requires filesystem, shell, web research, and network access to fal. It is fully executable in Codex, Claude Code, Hermes CLI, and Antigravity workspaces with those capabilities enabled.

Claude.ai and sandboxed Claude API Skill containers can ingest the package, but their skill runtime may not have outbound network access. In that surface, use the skill for planning and artifact preparation, then run paid fal stages in a network-enabled local agent. Do not claim end-to-end fal execution in a network-disabled container.
