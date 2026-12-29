"""Lightweight self-maintaining memory store for self-learning-evolution skill. Python 3.11+."""
from pathlib import Path
import argparse, datetime, json, os, sys, uuid

DEFAULT_DIR = Path(r"~/.agents/skills\_memory")
MAX_TEXT_LEN = 220


def ensure_dir(d: Path) -> Path:
    d.mkdir(parents=True, exist_ok=True)
    return d


def load_jsonl(f: Path) -> list[dict]:
    if not f.is_file():
        return []
    out = []
    for line in f.read_text(encoding="utf-8", errors="ignore").splitlines():
        line = line.strip()
        if line:
            try:
                out.append(json.loads(line))
            except ValueError:
                pass
    return out


def save_jsonl(f: Path, items: list[dict]) -> None:
    tmp = f.parent / f".{f.stem}-{uuid.uuid4().hex}.tmp"
    tmp.write_text("\n".join(json.dumps(x, ensure_ascii=False) for x in items) + ("\n" if items else ""), encoding="utf-8")
    os.replace(tmp, f)


def load_recipes(d: Path) -> list[dict]:
    f = d / "recipes.json"
    if not f.is_file():
        return []
    try:
        data = json.loads(f.read_text(encoding="utf-8"))
        return data.get("items", []) if isinstance(data, dict) else []
    except ValueError:
        return []


def save_recipes(d: Path, items: list[dict]) -> None:
    f = d / "recipes.json"
    tmp = d / f".recipes-{uuid.uuid4().hex}.tmp"
    tmp.write_text(json.dumps({"version": 1, "count": len(items), "items": items}, ensure_ascii=False, indent=2), encoding="utf-8")
    os.replace(tmp, f)


def score_item(q: str, x: dict, fields: tuple[str, ...]) -> int:
    s = 0
    if q in x.get("id", "").lower():
        s += 5
    if q in " ".join(x.get("tags") or []).lower():
        s += 4
    if q in x.get("domain", "").lower():
        s += 2
    for fn in fields:
        if q in str(x.get(fn, "")).lower():
            s += 2
    return s


def cmd_search(d: Path, kw: str, limit: int) -> None:
    q = kw.lower()
    today = datetime.date.today().isoformat()
    lessons = load_jsonl(d / "lessons.jsonl")
    recipes = load_recipes(d)

    l_scored = []
    for x in lessons:
        sc = score_item(q, x, ("trigger", "anti", "solution"))
        if sc > 0:
            l_scored.append((sc, int(x.get("hits", 0)), x.get("updated", ""), x))
    l_scored.sort(key=lambda t: (t[0], t[1], t[2]), reverse=True)
    l_top = [t[3] for t in l_scored[:limit]]

    r_scored = []
    for x in recipes:
        sc = score_item(q, x, ("goal", "steps"))
        if sc > 0:
            r_scored.append((sc, int(x.get("hits", 0)), x.get("updated", ""), x))
    r_scored.sort(key=lambda t: (t[0], t[1], t[2]), reverse=True)
    r_top = [t[3] for t in r_scored[:limit]]

    hit_l_ids = {x.get("id") for x in l_top}
    if hit_l_ids:
        for x in lessons:
            if x.get("id") in hit_l_ids:
                x["hits"] = int(x.get("hits", 0)) + 1
                x["last_used"] = today
        save_jsonl(d / "lessons.jsonl", lessons)

    hit_r_ids = {x.get("id") for x in r_top}
    if hit_r_ids:
        for x in recipes:
            if x.get("id") in hit_r_ids:
                x["hits"] = int(x.get("hits", 0)) + 1
                x["last_used"] = today
        save_recipes(d, recipes)

    print(f"LESSONS_HITS {len(l_scored)} (showing {len(l_top)})")
    for x in l_top:
        print(f"- [{x.get('domain')}] {x.get('id')} (hits={x.get('hits', 0)}): 触发={x.get('trigger')} | 避坑={x.get('anti')} | 正解={x.get('solution')}")
    print(f"RECIPES_HITS {len(r_scored)} (showing {len(r_top)})")
    for x in r_top:
        print(f"- [{x.get('domain')}] {x.get('id')} (hits={x.get('hits', 0)}): 目标={x.get('goal')} | 配方={x.get('steps')}")


def check_similar(items: list[dict], new_id: str, domain: str, tags: list[str]) -> None:
    tset = {t.lower() for t in tags}
    if not tset:
        return
    for x in items:
        if x.get("id") == new_id or x.get("domain") != domain:
            continue
        xset = {t.lower() for t in (x.get("tags") or [])}
        if xset and len(tset & xset) / max(len(tset), len(xset)) >= 0.7:
            print(f"[SIMILAR_EXISTS] id={x.get('id')} overlaps >=70% tags; consider updating it directly.")


def cmd_add_lesson(d: Path, args) -> None:
    if len(args.solution) > MAX_TEXT_LEN:
        sys.exit(f"REJECTED: --solution exceeds {MAX_TEXT_LEN} chars ({len(args.solution)}); distill it first.")
    ensure_dir(d)
    f = d / "lessons.jsonl"
    items = load_jsonl(f)
    tags = [t.strip() for t in args.tags.split(",") if t.strip()]
    check_similar(items, args.id, args.domain, tags)
    prev = next((x for x in items if x.get("id") == args.id), None)
    items = [x for x in items if x.get("id") != args.id]
    items.append({
        "id": args.id,
        "domain": args.domain,
        "tags": tags,
        "trigger": args.trigger,
        "anti": args.anti,
        "solution": args.solution,
        "source": args.source,
        "confidence": args.confidence,
        "hits": int(prev.get("hits", 0)) if prev else 0,
        "updated": datetime.date.today().isoformat(),
    })
    save_jsonl(f, items)
    print("LESSON_SAVED", args.id)


def cmd_add_recipe(d: Path, args) -> None:
    if len(args.steps) > MAX_TEXT_LEN:
        sys.exit(f"REJECTED: --steps exceeds {MAX_TEXT_LEN} chars ({len(args.steps)}); distill it first.")
    ensure_dir(d)
    items = load_recipes(d)
    tags = [t.strip() for t in args.tags.split(",") if t.strip()]
    check_similar(items, args.id, args.domain, tags)
    prev = next((x for x in items if x.get("id") == args.id), None)
    items = [x for x in items if x.get("id") != args.id]
    items.append({
        "id": args.id,
        "domain": args.domain,
        "tags": tags,
        "goal": args.goal,
        "steps": args.steps,
        "source": args.source,
        "confidence": args.confidence,
        "hits": int(prev.get("hits", 0)) if prev else 0,
        "updated": datetime.date.today().isoformat(),
    })
    save_recipes(d, items)
    print("RECIPE_SAVED", args.id)


def cmd_prune(d: Path, days: int, apply: bool) -> None:
    cutoff = (datetime.date.today() - datetime.timedelta(days=days)).isoformat()
    lessons = load_jsonl(d / "lessons.jsonl")
    stale = [x for x in lessons if int(x.get("hits", 0)) == 0 and x.get("updated", "9999") < cutoff]
    print(f"STALE_CANDIDATES {len(stale)} (hits=0, updated<{cutoff})")
    for x in stale:
        print(f"- {x.get('id')} (updated={x.get('updated')})")
    if apply and stale:
        arch_f = d / "archive.jsonl"
        arch = load_jsonl(arch_f) + stale
        save_jsonl(arch_f, arch)
        stale_ids = {x.get("id") for x in stale}
        save_jsonl(d / "lessons.jsonl", [x for x in lessons if x.get("id") not in stale_ids])
        print("ARCHIVED", len(stale), "->", arch_f)


def cmd_promote(d: Path, min_hits: int) -> None:
    all_items = load_jsonl(d / "lessons.jsonl") + load_recipes(d)
    hot = sorted([x for x in all_items if int(x.get("hits", 0)) >= min_hits], key=lambda x: int(x.get("hits", 0)), reverse=True)
    print(f"PROMOTE_CANDIDATES {len(hot)} (hits>={min_hits})")
    for x in hot:
        print(f"- [{x.get('domain')}] {x.get('id')} (hits={x.get('hits', 0)}): {x.get('solution') or x.get('steps')}")


def cmd_stats(d: Path) -> None:
    lessons = load_jsonl(d / "lessons.jsonl")
    recipes = load_recipes(d)
    domains = sorted(set([x.get("domain", "") for x in lessons + recipes if x.get("domain")]))
    print(f"MEMORY_DIR={d} | LESSONS={len(lessons)} | RECIPES={len(recipes)} | DOMAINS={','.join(domains)}")


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("action", choices=["search", "add-lesson", "add-recipe", "stats", "prune", "promote"])
    p.add_argument("keyword", nargs="?")
    p.add_argument("--dir", type=Path, default=DEFAULT_DIR)
    p.add_argument("--limit", type=int, default=5)
    p.add_argument("--id")
    p.add_argument("--domain", default="general")
    p.add_argument("--tags", default="")
    p.add_argument("--trigger", default="")
    p.add_argument("--anti", default="")
    p.add_argument("--solution", default="")
    p.add_argument("--goal", default="")
    p.add_argument("--steps", default="")
    p.add_argument("--source", default="web+local_verified")
    p.add_argument("--confidence", choices=["high", "medium"], default="high")
    p.add_argument("--days", type=int, default=90)
    p.add_argument("--apply", action="store_true")
    p.add_argument("--min-hits", type=int, default=3)
    a = p.parse_args()

    if a.action == "search":
        if not a.keyword:
            sys.exit("usage: search <keyword>")
        cmd_search(a.dir, a.keyword, a.limit)
    elif a.action == "add-lesson":
        if not a.id or not a.solution:
            sys.exit("supply --id and --solution")
        cmd_add_lesson(a.dir, a)
    elif a.action == "add-recipe":
        if not a.id or not a.steps:
            sys.exit("supply --id and --steps")
        cmd_add_recipe(a.dir, a)
    elif a.action == "prune":
        cmd_prune(a.dir, a.days, a.apply)
    elif a.action == "promote":
        cmd_promote(a.dir, a.min_hits)
    else:
        cmd_stats(a.dir)


if __name__ == "__main__":
    main()
