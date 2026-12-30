"""Generate a structured learning inbox from GitHub Radar discoveries using raw.githubusercontent.com."""

from __future__ import annotations

import argparse
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import tempfile
import urllib.error
import urllib.request

ROOT = Path(__file__).resolve().parents[1]
DATA_PATH = ROOT / "tools" / "radar_data" / "latest.json"
INBOX_PATH = ROOT / "docs" / "LEARNING_INBOX.md"
USER_AGENT = "Vibe-Coding-Radar-Learn/1.0"


def fetch_raw(repo: str, filename: str) -> str | None:
    for branch in ("main", "master"):
        url = f"https://raw.githubusercontent.com/{repo}/{branch}/{filename}"
        req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT}, method="GET")
        try:
            with urllib.request.urlopen(req, timeout=15) as resp:
                return resp.read().decode("utf-8", errors="replace")
        except urllib.error.HTTPError:
            continue
        except Exception:
            continue
    return None


def extract_highlights(text: str, max_chars: int = 1200) -> str:
    lines: list[str] = []
    for raw_line in text.splitlines():
        line = raw_line.strip()
        if not line or line.startswith("<p") or line.startswith("<img") or line.startswith("[!["):
            continue
        lines.append(line)
        if sum(len(x) + 1 for x in lines) >= max_chars:
            break
    snippet = "\n".join(lines)
    if len(snippet) > max_chars:
        snippet = snippet[: max_chars - 1].rstrip() + "…"
    return snippet or "(empty)"


def atomic_write(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(
        mode="w",
        encoding="utf-8",
        newline="\n",
        dir=path.parent,
        delete=False,
    ) as tmp:
        tmp.write(content)
        tmp.flush()
        os.fsync(tmp.fileno())
        tmp_path = Path(tmp.name)
    os.replace(tmp_path, path)


def main() -> int:
    parser = argparse.ArgumentParser(description="Fetch docs for top GitHub Radar repos")
    parser.add_argument("--top", type=int, default=3, help="Number of rising gems to inspect")
    parser.add_argument("--repos", nargs="*", help="Optional explicit owner/repo list")
    args = parser.parse_args()

    if args.repos:
        targets = [{"full_name": r, "html_url": f"https://github.com/{r}", "stars": "-", "stars_per_day": "-"} for r in args.repos]
    else:
        if not DATA_PATH.exists():
            raise SystemExit(f"Missing {DATA_PATH}; run tools/github_radar.py first.")
        snapshot = json.loads(DATA_PATH.read_text(encoding="utf-8"))
        targets = snapshot.get("rising_gems", [])[: args.top]

    now_utc = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    out: list[str] = [
        "# Radar Learning Inbox / 雷达待吸收学习清单",
        "",
        f"> **Generated (UTC)**: `{now_utc}` · **Targets**: `{len(targets)}`",
        "",
        "从 `tools/radar_data/latest.json` 自动拉取高潜项目的 `README.md` / `AGENTS.md`，供沉淀到 `codex-skills-kit/skills/*/SKILL.md` 与 `memory.py`。",
        "",
    ]

    for idx, repo in enumerate(targets, 1):
        name = repo["full_name"]
        url = repo["html_url"]
        readme = fetch_raw(name, "README.md")
        agents = fetch_raw(name, "AGENTS.md")
        out.extend(
            [
                f"## {idx}. [{name}]({url})",
                "",
                f"- ⭐ Stars: `{repo.get('stars', '-')}` · 🚀 Stars/Day: `{repo.get('stars_per_day', '-')}`",
                f"- [ ] 已完成源码/文档拆解并沉淀至 `SKILL.md` / `memory.py`",
                "",
            ]
        )
        if agents:
            out.extend(["### `AGENTS.md` 摘要", "", "```markdown", extract_highlights(agents, 900), "```", ""])
        if readme:
            out.extend(["### `README.md` 摘要", "", "```markdown", extract_highlights(readme, 1200), "```", ""])
        if not agents and not readme:
            out.extend(["*(未能从 `main` / `master` 获取 README.md 或 AGENTS.md)*", ""])

    atomic_write(INBOX_PATH, "\n".join(out))
    print(f"[radar_learn] Wrote {INBOX_PATH} ({len(targets)} repos)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
