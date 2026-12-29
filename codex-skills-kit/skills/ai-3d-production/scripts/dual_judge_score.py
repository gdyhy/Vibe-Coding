"""External Codex + External Claude dual-judge 10-point deduction audit for AI/Blender 3D GLBs."""
import argparse
import json
import os
import re
import shutil
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from PIL import Image, ImageDraw

CLAUDE_EXE = r"~\AppData\Roaming\npm\node_modules\@anthropic-ai\claude-code\bin\claude.exe"
PROXY_URL = "<PROXY_URL>"

PROMPT_TEMPLATE = (
    "You are a strict 3D character/asset art director. "
    "Inspect the attached stitched contact sheet: left-to-right panels are REF, FRONT, BACK, RIGHT, ISO. "
    "List every visible difference, defect, extra lump, missing part, clipping, or proportion mismatch, "
    "then score from 10.0 downward (-0.5 to -2.0 per defect; cap at 6.5 if severe clipping/floating/missing limb). "
    "End your reply with exact lines: SCORE: <number>/10 and ISSUES: <summary or None>."
)


def stitch_sheet(ref_path: Path, audit_dir: Path) -> Path:
    panels = []
    for label, p in [
        ("REF", ref_path),
        ("FRONT", audit_dir / "front.png"),
        ("BACK", audit_dir / "back.png"),
        ("RIGHT", audit_dir / "right.png"),
        ("ISO", audit_dir / "iso.png"),
    ]:
        if p.exists():
            im = Image.open(p).convert("RGBA")
            bg = Image.new("RGBA", im.size, (240, 240, 240, 255))
            bg.paste(im, (0, 0), im)
            im_rgb = bg.convert("RGB").resize((300, 300), Image.Resampling.LANCZOS)
        else:
            im_rgb = Image.new("RGB", (300, 300), (220, 220, 220))
        draw = ImageDraw.Draw(im_rgb)
        draw.rectangle([0, 0, 74, 22], fill=(20, 20, 20))
        draw.text((6, 5), label, fill=(255, 255, 255))
        panels.append(im_rgb)

    sheet = Image.new("RGB", (1500, 300), (240, 240, 240))
    for i, pan in enumerate(panels):
        sheet.paste(pan, (i * 300, 0))
    out = audit_dir / "judge_sheet.jpg"
    sheet.save(out, quality=88)
    return out


def parse_score(text: str):
    m = re.search(r"SCORE:\s*([0-9]+(?:\.[0-9]+)?)\s*/\s*10", text, re.I)
    return float(m.group(1)) if m else None


def run_codex(sheet_path: Path):
    codex_bin = shutil.which("codex") or "codex.cmd"
    try:
        res = subprocess.run(
            [codex_bin, "exec", "-i", str(sheet_path), "-s", "read-only", "-c", "model_reasoning_effort=low", PROMPT_TEMPLATE],
            stdin=subprocess.DEVNULL,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=75,
        )
        out = (res.stdout or "") + "\n" + (res.stderr or "")
        return {"judge": "codex", "ok": res.returncode == 0, "score": parse_score(out), "output": out.strip()[:1500]}
    except Exception as e:
        return {"judge": "codex", "ok": False, "score": None, "output": str(e)}


def run_claude(sheet_path: Path, audit_dir: Path):
    env = os.environ.copy()
    env["HTTP_PROXY"] = PROXY_URL
    env["HTTPS_PROXY"] = PROXY_URL
    prompt = f"Read {sheet_path} and evaluate it.\n\n{PROMPT_TEMPLATE}"
    try:
        res = subprocess.run(
            [CLAUDE_EXE, "-p", prompt, "--allowedTools", "Read", "--add-dir", str(audit_dir), "--permission-mode", "dontAsk", "--max-turns", "6"],
            stdin=subprocess.DEVNULL,
            env=env,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=75,
        )
        out = (res.stdout or "") + "\n" + (res.stderr or "")
        return {"judge": "claude", "ok": res.returncode == 0, "score": parse_score(out), "output": out.strip()[:1500]}
    except Exception as e:
        return {"judge": "claude", "ok": False, "score": None, "output": str(e)}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--glb", required=True)
    ap.add_argument("--ref", required=True)
    ap.add_argument("--audit-dir", required=True)
    ap.add_argument("--threshold", type=float, default=8.5)
    args = ap.parse_args()

    glb_path = Path(args.glb).resolve()
    ref_path = Path(args.ref).resolve()
    audit_dir = Path(args.audit_dir).resolve()
    sheet_path = stitch_sheet(ref_path, audit_dir)

    with ThreadPoolExecutor(max_workers=2) as pool:
        f_codex = pool.submit(run_codex, sheet_path)
        f_claude = pool.submit(run_claude, sheet_path, audit_dir)
        results = [f_codex.result(), f_claude.result()]

    scores = [r["score"] for r in results if r["score"] is not None]
    avg = sum(scores) / len(scores) if scores else 0.0
    passed = bool(scores) and avg >= args.threshold

    deleted = False
    if not passed and glb_path.exists():
        glb_path.unlink()
        deleted = True

    report = {
        "glb": str(glb_path),
        "threshold": args.threshold,
        "avg_score": round(avg, 2),
        "verdict": "PASS" if passed else "FAIL",
        "deleted_failed_glb": deleted,
        "judges": results,
    }
    (audit_dir / "dual_judge_report.json").write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"VERDICT: {report['verdict']} | avg={report['avg_score']}/10 | threshold={args.threshold} | deleted={deleted}")
    sys.exit(0 if passed else 1)


if __name__ == "__main__":
    main()
