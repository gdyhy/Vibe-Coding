"""Zero-dependency GitHub AI-Skill & 3D-Automation Intelligence Radar."""

from __future__ import annotations

import argparse
from datetime import datetime, timedelta, timezone
from email.utils import parsedate_to_datetime
import json
import os
from pathlib import Path
import sys
import tempfile
import time
import urllib.error
import urllib.parse
import urllib.request

ROOT = Path(__file__).resolve().parents[1]
DATA_PATH = ROOT / "tools" / "radar_data" / "latest.json"
REPORT_PATH = ROOT / "docs" / "RADAR_REPORT.md"
USER_AGENT = "Vibe-Coding-GitHub-Radar/1.0"

TRACK_DEFS = [
    (
        "agent_skills",
        "Agent Skills & Codex / Claude 工作流",
        "agent skills codex claude fork:false archived:false",
    ),
    (
        "blender_automation",
        "Blender bpy / MCP 自动化",
        "blender (mcp OR bpy) (agent OR automation) fork:false archived:false",
    ),
    (
        "ai_3d_rigging",
        "AI 3D 生成与自动绑骨",
        "hunyuan3d OR mixamo fork:false archived:false",
    ),
    (
        "threejs_webgl",
        "Three.js / WebGL 3D 展示",
        "threejs (glb OR gltf OR avatar OR animation) fork:false archived:false",
    ),
]


def _request_headers(token: str | None) -> dict[str, str]:
    headers = {
        "Accept": "application/vnd.github+json",
        "User-Agent": USER_AGENT,
        "X-GitHub-Api-Version": "2022-11-28",
    }
    if token:
        headers["Authorization"] = f"Bearer {token}"
    return headers


def get_server_utc(token: str | None) -> datetime:
    """Fetch GitHub's real UTC time from HTTP Date header to avoid local clock drift."""
    req = urllib.request.Request(
        "https://api.github.com/rate_limit",
        headers=_request_headers(token),
        method="GET",
    )
    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            date_hdr = resp.headers.get("Date")
            if date_hdr:
                return parsedate_to_datetime(date_hdr).astimezone(timezone.utc)
    except Exception as exc:  # pragma: no cover - fallback to local UTC
        print(f"[warn] Could not sync GitHub server time ({exc}); using local UTC.", file=sys.stderr)
    return datetime.now(timezone.utc)


def search_github(query: str, per_page: int, token: str | None) -> list[dict]:
    params = urllib.parse.urlencode(
        {
            "q": query,
            "sort": "stars",
            "order": "desc",
            "per_page": str(per_page),
        }
    )
    url = f"https://api.github.com/search/repositories?{params}"
    req = urllib.request.Request(url, headers=_request_headers(token), method="GET")
    try:
        with urllib.request.urlopen(req, timeout=20) as resp:
            payload = json.loads(resp.read().decode("utf-8"))
            return payload.get("items", [])
    except urllib.error.HTTPError as exc:
        body = exc.read().decode("utf-8", errors="replace")[:300]
        print(f"[error] GitHub API HTTP {exc.code} for query={query!r}: {body}", file=sys.stderr)
        if exc.code in (403, 429):
            raise RuntimeError(f"GitHub API rate limit / forbidden (HTTP {exc.code})") from exc
        return []


def load_previous_stars(path: Path) -> dict[str, int]:
    if not path.exists():
        return {}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, ValueError):
        return {}
    prev: dict[str, int] = {}
    for track in data.get("tracks", []):
        for item in track.get("items", []):
            name = item.get("full_name")
            stars = item.get("stars")
            if isinstance(name, str) and isinstance(stars, int):
                prev[name] = stars
    return prev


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


def score_repo(item: dict, now_utc: datetime, prev_stars: dict[str, int]) -> dict:
    full_name = item["full_name"]
    stars = int(item.get("stargazers_count", 0))
    created_dt = datetime.fromisoformat(item["created_at"].replace("Z", "+00:00"))
    pushed_dt = datetime.fromisoformat(item["pushed_at"].replace("Z", "+00:00"))
    age_days = max((now_utc - created_dt).days, 1)
    days_since_push = max((now_utc - pushed_dt).days, 0)
    stars_per_day = round(stars / age_days, 2)
    hot_score = round(
        stars_per_day * 10.0
        + (min(stars, 5000) ** 0.5)
        + (5.0 if days_since_push <= 7 else 0.0),
        2,
    )
    is_new = full_name not in prev_stars
    star_delta = 0 if is_new else stars - prev_stars[full_name]
    license_info = item.get("license") or {}
    return {
        "full_name": full_name,
        "html_url": item["html_url"],
        "description": (item.get("description") or "").replace("\n", " ").strip(),
        "stars": stars,
        "star_delta": star_delta,
        "is_new": is_new,
        "forks": int(item.get("forks_count", 0)),
        "language": item.get("language") or "-",
        "license": license_info.get("spdx_id") or "-",
        "age_days": age_days,
        "days_since_push": days_since_push,
        "pushed_at": pushed_dt.strftime("%Y-%m-%d"),
        "stars_per_day": stars_per_day,
        "hot_score": hot_score,
    }


def _escape_md(text: str, max_len: int = 90) -> str:
    cleaned = text.replace("|", "\\|").strip()
    if len(cleaned) > max_len:
        cleaned = cleaned[: max_len - 1].rstrip() + "…"
    return cleaned or "-"


def render_markdown(snapshot: dict) -> str:
    lines: list[str] = [
        "# GitHub AI-Skill & 3D-Automation Radar",
        "",
        f"> **Updated (UTC)**: `{snapshot['generated_at_utc']}` · "
        f"**Window**: last `{snapshot['params']['days']}` days · "
        f"**Min Stars**: `{snapshot['params']['min_stars']}` · "
        f"**Tracks**: `{len(snapshot['tracks'])}`",
        "",
        "自动追踪全网 **Agent Skills / Blender 自动化 / AI 3D 绑骨 / Three.js WebGL** 领域的高潜开源项目，按 `Hot Score`（日均涨星速率 + 规模平滑 + 近期活跃度）排序。",
        "",
        "## Top 10 Rising Gems（全赛道新锐榜）",
        "",
        "| # | Repository | ⭐ Stars | 🚀 Stars/Day | Hot Score | Last Push | Description |",
        "| :---: | :--- | :---: | :---: | :---: | :---: | :--- |",
    ]
    for idx, repo in enumerate(snapshot["rising_gems"], 1):
        delta_str = " *(new)*" if repo["is_new"] else (f" (+{repo['star_delta']})" if repo["star_delta"] > 0 else "")
        lines.append(
            f"| {idx} | [{repo['full_name']}]({repo['html_url']}) | "
            f"{repo['stars']}{delta_str} | {repo['stars_per_day']} | {repo['hot_score']} | "
            f"{repo['pushed_at']} | {_escape_md(repo['description'])} |"
        )

    for track in snapshot["tracks"]:
        lines.extend(
            [
                "",
                f"## {track['title']} (`{track['id']}`)",
                "",
                "| Repository | ⭐ Stars | 🚀 Stars/Day | Hot Score | Last Push | License | Description |",
                "| :--- | :---: | :---: | :---: | :---: | :---: | :--- |",
            ]
        )
        for repo in track["items"]:
            delta_str = " *(new)*" if repo["is_new"] else (f" (+{repo['star_delta']})" if repo["star_delta"] > 0 else "")
            lines.append(
                f"| [{repo['full_name']}]({repo['html_url']}) | "
                f"{repo['stars']}{delta_str} | {repo['stars_per_day']} | {repo['hot_score']} | "
                f"{repo['pushed_at']} | {repo['license']} | {_escape_md(repo['description'])} |"
            )

    lines.extend(
        [
            "",
            "---",
            "",
            "## Local CLI Usage / 本地运行",
            "",
            "```bash",
            "python tools/github_radar.py --days 30 --limit 8 --min-stars 5",
            "```",
            "",
        ]
    )
    return "\n".join(lines)


def main() -> int:
    parser = argparse.ArgumentParser(description="GitHub AI-Skill & 3D-Automation Radar")
    parser.add_argument("--days", type=int, default=30, help="Lookback window for pushed:>=")
    parser.add_argument("--limit", type=int, default=8, help="Max repos per track")
    parser.add_argument("--min-stars", type=int, default=5, help="Minimum star count")
    args = parser.parse_args()

    token = os.environ.get("GITHUB_TOKEN") or None
    now_utc = get_server_utc(token)
    since = (now_utc - timedelta(days=args.days)).strftime("%Y-%m-%d")
    prev_stars = load_previous_stars(DATA_PATH)
    sleep_sec = 0.4 if token else 1.5

    tracks_out: list[dict] = []
    all_repos: dict[str, dict] = {}
    fetch_count = max(args.limit * 2, 16)

    for idx, (track_id, title, base_query) in enumerate(TRACK_DEFS):
        if idx > 0:
            time.sleep(sleep_sec)
        query = f"{base_query} stars:>={args.min_stars} pushed:>={since}"
        raw_items = search_github(query, per_page=fetch_count, token=token)
        scored = [score_repo(item, now_utc, prev_stars) for item in raw_items]
        scored.sort(key=lambda r: r["hot_score"], reverse=True)
        top_items = scored[: args.limit]
        tracks_out.append({"id": track_id, "title": title, "query": query, "items": top_items})
        for repo in top_items:
            existing = all_repos.get(repo["full_name"])
            if existing is None or repo["hot_score"] > existing["hot_score"]:
                all_repos[repo["full_name"]] = repo
        print(f"[radar] {track_id}: {len(top_items)} repos (from {len(raw_items)} fetched)")

    young_repos = [r for r in all_repos.values() if r["age_days"] <= 180]
    if len(young_repos) >= 5:
        rising_gems = sorted(young_repos, key=lambda r: r["stars_per_day"], reverse=True)[:10]
    else:
        rising_gems = sorted(all_repos.values(), key=lambda r: r["hot_score"], reverse=True)[:10]

    snapshot = {
        "generated_at_utc": now_utc.strftime("%Y-%m-%dT%H:%M:%SZ"),
        "params": {"days": args.days, "limit": args.limit, "min_stars": args.min_stars, "since": since},
        "tracks": tracks_out,
        "rising_gems": rising_gems,
    }

    atomic_write(DATA_PATH, json.dumps(snapshot, ensure_ascii=False, indent=2) + "\n")
    atomic_write(REPORT_PATH, render_markdown(snapshot))
    print(f"[radar] Wrote {DATA_PATH} and {REPORT_PATH}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
