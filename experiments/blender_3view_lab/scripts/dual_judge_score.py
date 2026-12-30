import argparse
import os
import re
import sys
import glob
import shutil
import tempfile
import subprocess
from concurrent.futures import ThreadPoolExecutor

def _prep_jpeg(path, max_w=1600):
    try:
        from PIL import Image
        im = Image.open(path).convert("RGB")
        if im.width > max_w:
            im = im.resize((max_w, int(im.height * max_w / im.width)), Image.Resampling.LANCZOS)
        fd, tmp = tempfile.mkstemp(suffix=".jpg")
        os.close(fd)
        im.save(tmp, "JPEG", quality=85)
        return tmp, True
    except Exception:
        return path, False


def _prep_stacked_comparison(ref_path, render_path, max_w=384):
    try:
        from PIL import Image
        r1 = Image.open(ref_path).convert("RGB")
        r2 = Image.open(render_path).convert("RGB")
        r1 = r1.resize((max_w, int(r1.height * max_w / r1.width)), Image.Resampling.LANCZOS)
        r2 = r2.resize((max_w, int(r2.height * max_w / r2.width)), Image.Resampling.LANCZOS)
        canvas = Image.new("RGB", (max_w * 2 + 8, max(r1.height, r2.height)), (40, 40, 40))
        canvas.paste(r1, (0, 0))
        canvas.paste(r2, (max_w + 8, 0))
        tmp = os.path.join(os.path.dirname(render_path), "_tmp_claude_stack.jpg")
        canvas.save(tmp, "JPEG", quality=55)
        return tmp, True
    except Exception:
        return None, False
    try:
        from PIL import Image
        im = Image.open(path).convert("RGB")
        if im.width > max_w:
            im = im.resize((max_w, int(im.height * max_w / im.width)), Image.Resampling.LANCZOS)
        fd, tmp = tempfile.mkstemp(suffix=".jpg")
        os.close(fd)
        im.save(tmp, "JPEG", quality=85)
        return tmp, True
    except Exception:
        return path, False

CLAUDE_EXE = r"C:\Users\22534\AppData\Roaming\npm\node_modules\@anthropic-ai\claude-code\bin\claude.exe"
PROXY_URL = "http://127.0.0.1:7897"

PROMPT_TEMPLATE = """You are a strict 3D architectural & asset QA judge. Compare the Reference 3-view sheet against the Blender Render sheet.
Reference image: {ref}
Blender Render image: {render}

Use a STRICT 10-POINT DEDUCTION RUBRIC (start from 10.0, list EVERY visible defect across Front, Side, Back, and 3/4 views, then deduct):
- Missing or misplaced visible timber beam, post, strut, window, door, or step: -0.5 each
- Roof-to-wall proportion, roof pitch, or overhang mismatch: -1.0 to -1.5
- Texture mismatch (Western stone/brick instead of Song clay bricks/tiles, glossy glare, uniform unweathered plaster): -1.0 to -2.0
- Any clipping, floating part, or z-fighting: cap total score at <= 6.5

Output ONLY:
DEDUCTIONS:
- [View] defect (-X.X)
SUGGESTIONS:
- Concrete actionable fix for next round
SCORE: X.X/10.0
"""

ORGANIC_PROMPT_TEMPLATE = """You are a strict 3D organic character & animal asset QA judge. Compare the Reference 3-view sheet against the Blender Render sheet.
Reference image: {ref}
Blender Render image: {render}

Use a STRICT 10-POINT DEDUCTION RUBRIC (start from 10.0, list EVERY visible defect across Front, Side, Back, and 3/4 views, then deduct):
- Silhouette, body massing, posture, or head-to-body proportion mismatch across Front/Side/Back/3-4 views: -1.0 to -1.5
- Missing, misaligned, or crude anatomical features (ears, snout, nose, glossy eyes, cheek/whisker pads, whiskers, paws/toes, tail curve/taper): -0.5 each
- Material/shading mismatch (plastic glare, wrong fur/belly/ear/paw colors, missing velvety fur micro-texture): -1.0 to -2.0
- Any clipping, floating/disconnected limb/ear/tail, or paws not grounded: cap total score at <= 6.5

Output ONLY:
DEDUCTIONS:
- [View] defect (-X.X)
SUGGESTIONS:
- Concrete actionable fix for next round
SCORE: X.X/10.0
"""

HUMAN_PROMPT_TEMPLATE = """You are a strict 3D human character asset QA judge. Compare the Reference 4-view sheet against the Blender Render sheet (which may include a 5th posed rig-check panel on the right).
Reference image: {ref}
Blender Render image: {render}

Use a STRICT 10-POINT DEDUCTION RUBRIC (start from 10.0, list EVERY visible defect across Front, Side, Back, 3/4, and Posed Rig views, then deduct):
- Head-to-body proportion (~1:7.2), posture, symmetrical A-pose, or silhouette mismatch across Front/Side/Back/3-4 views: -1.0 to -1.5
- Missing, misaligned, or crude facial/anatomical/costume details (eyes, eyebrows, nose, lips, ears, low chignon bun + dark wood hairpin, open-front straight-collar Beizi with dark-taupe trim & side slits, off-white cross-collar inner Ru, pleated ochre-brown Ruqun skirt + waist sash, sleeves, hands/fingers, flat cloth shoes): -0.5 each
- Material/shading mismatch (plastic skin or cloth glare, muddy/double face shadows, wrong Song palette, flat untextured fabric, missing woven linen micro-texture): -1.0 to -2.0
- Skeletal rigging & animation deformation (sleeve-to-torso sticking/粘连, backward/unnatural arm/elbow bend, armpit tearing, hollow chest/neck cutout under collar, hair/bun detaching from head): -1.0 to -2.0 (cap total score at <= 6.5 if severe sleeve sticking, backward bend, or hollow torso cutout is visible)
- Any clipping (skin/inner skirt poking through Beizi, sleeves clipping torso), floating/disconnected parts, or shoes not grounded on Z=0: cap total score at <= 6.5

Output ONLY:
DEDUCTIONS:
- [View] defect (-X.X)
SUGGESTIONS:
- Concrete actionable fix for next round
SCORE: X.X/10.0
"""

RIG_PROMPT_TEMPLATE = """You are a strict 3D character rigging & skinning QA judge. Inspect the 4-pose Rigging Deformation Audit Sheet (Rest | Wave | Walk | Nod & Head Turn) against the reference character.
Reference image: {ref}
Rigging Audit Sheet: {render}

Use a STRICT 10-POINT DEDUCTION RUBRIC (start from 10.0, list EVERY visible rigging/skinning defect across all 4 poses, then deduct):
- Joint pivot misalignment (shoulder, elbow, wrist, neck, hip, knee pivots noticeably offset from anatomical joints): -1.0 to -2.0
- Arm/shoulder/elbow/wrist deformation in Wave pose (shoulder puffing, noodle-arm pinching, wrist twist, backward bend, or sleeve-to-torso sticking/粘连): -1.0 to -2.5
- Skirt/leg deformation in Walk pose (center-crotch ripping, knee collapse, or severe clipping): -1.0 to -2.0
- Head/neck/collar/hair deformation in Nod & Turn pose (neck kink, bun detachment, or collar distortion): -0.5 to -1.5
- Any severe mesh collapse, sleeve sticking, or backward joint bend caps total score at <= 6.5 (PASS threshold >= 8.5/10.0).

Output ONLY:
DEDUCTIONS:
- [Pose] defect (-X.X)
SUGGESTIONS:
- Concrete actionable rigging/weight fix
SCORE: X.X/10.0
"""

RUBRICS = {
    "arch": PROMPT_TEMPLATE,
    "organic": ORGANIC_PROMPT_TEMPLATE,
    "human": HUMAN_PROMPT_TEMPLATE,
    "rig": RIG_PROMPT_TEMPLATE,
    "wave_arm": (
        "Strict 10-point close-up QA rubric focusing EXCLUSIVELY on the WAVING RIGHT ARM in {render} "
        "(front + oblique close-up; {ref} is costume reference). Start at 10.0; deduct per defect: "
        "1) Shoulder-to-armpit & torso flank seam (0-35%): natural clavicle lift, zero jagged dent/scar; "
        "2) Mid upper-arm sleeve thickness (35-70%): continuous uniform taper—penalize BOTH flat/pinched thin sections AND over-inflated balloon bulges; "
        "3) Elbow bend & fold (70-100%): smooth natural flexion, zero angular kink or pinched crease; "
        "4) Forearm-to-cuff & wrist transition: clean drape. "
        "Cap <= 6.5 if severe ballooning, severe pinching, or jagged torn seam. "
        "Output exact deductions per segment (0-35%, 35-70%, 70-100%, armpit seam) and end with SCORE: X.X/10."
    ),
    "creature_rig": (
        "You are a strict 3D quadruped creature rigging & animation QA judge. Compare the Reference animal ({ref}) "
        "against the 2x2 Rigging & Animation QA Sheet ({render}: Eat front-3/4, Eat side, Walk frame 7, Walk frame 22).\n"
        "Use a STRICT 10-POINT DEDUCTION RUBRIC (start from 10.0, list EVERY visible defect, then deduct):\n"
        "- Leg-to-ankle-to-paw continuity across Walk & Eat (no ankle disconnect, pinching, or torso-pinned shin): -1.0 to -2.5\n"
        "- Eat posture & hand anatomy (both front paws cupped inward with palms facing EACH OTHER and the MOUTH, NOT outward/forward; smooth elbow/wrist bend; no chin/snout clipping): -1.0 to -2.5 (cap <= 6.5 if palms face outward away from mouth)\n"
        "- Paw grounding & tail continuity (stance paws grounded at Z=0, hind paws grounded in Eat, curved tail smooth without kinks): -0.5 to -1.5\n"
        "- Facial/ear/whisker integrity (eyes, eyelids, nose, whiskers, ears intact without distortion): -0.5 to -1.5\n"
        "- Cap total score at <= 6.5 for severe clipping, floating parts, detached ankles, or outward-facing palms in Eat (PASS threshold >= 8.5/10.0).\n"
        "Output ONLY:\nDEDUCTIONS:\n- [View] defect (-X.X)\nSUGGESTIONS:\n- Concrete actionable fix\nSCORE: X.X/10.0"
    ),
    "yak_rig": (
        "You are a strict 3D bovine/yak rigging & animation QA judge. Compare the Reference yak ({ref}) against the 2x2 QA Sheet ({render}):\n"
        "Panel layout: Top-left = Rest 3/4 | Top-right = Walk mid-stride | Bottom-left = Graze (low head, open mouth showing teeth/tongue, 4 hooves grounded) | Bottom-right = KneelDrink (folded front carpal knees grounded on Z=0, hind hooves braced on Z=0, head lowered to drink, jaw parted).\n"
        "Use a STRICT 10-POINT DEDUCTION RUBRIC (start from 10.0, list EVERY visible defect, then deduct):\n"
        "- Yak anatomy & fur fidelity vs Reference (withers hump, horns, head/muzzle proportion, shaggy coat & dark charcoal-umber shading): -0.5 to -2.0\n"
        "- Mouth opening & lip seal (clean rounded lips, NO red gum/cavity poking through outer lips/chin in Rest/Walk/Graze/KneelDrink, no jagged cheek flaps): -1.0 to -2.5 (cap <= 6.5 if severe red gum/cavity poke-through)\n"
        "- Walk & Graze articulation (natural 4-beat walk stride without limb collapse, smooth 3-segment neck bend in Graze, 4 hooves grounded on Z=0): -0.5 to -2.0\n"
        "- KneelDrink articulation (front carpal knees folded cleanly backward onto Z=0, chest supported, hind hooves braced on Z=0): -0.5 to -2.0\n"
        "PASS threshold >= 8.5/10.0. Output ONLY:\nDEDUCTIONS:\n- [Panel] defect (-X.X)\nSUGGESTIONS:\n- Concrete actionable fix\nSCORE: X.X/10.0"
    ),
}


def _extract_score(text):
    m = re.search(r"SCORE:\s*\**\s*([0-9]+(?:\.[0-9]+)?)\s*/\s*10\b", text, re.IGNORECASE)
    if m:
        return float(m.group(1))
    m100 = re.search(r"([0-9]+(?:\.[0-9]+)?)\s*/\s*100", text)
    if m100:
        return round(float(m100.group(1)) / 10.0, 2)
    return None


def run_codex(ref_path, render_path, rubric="arch"):
    codex_bin = shutil.which("codex") or "codex"
    prompt = RUBRICS[rubric].format(ref="Image 1 (Reference)", render="Image 2 (Blender Render)")
    cmd = [
        codex_bin, "exec",
        "-i", ref_path,
        "-i", render_path,
        "--sandbox", "read-only",
        "--skip-git-repo-check",
        "-",
    ]
    res = subprocess.run(cmd, input=prompt, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=120)
    out = (res.stdout or "") + ("\n" + res.stderr if res.returncode != 0 and res.stderr else "")
    return "Codex", res.returncode, out.strip(), _extract_score(out)


def run_claude(stacked_path, rubric="arch"):
    prompt = (
        f"Use Read tool on {stacked_path}. LEFT=Reference 3-view, RIGHT=Blender Render. "
        f"Strict 10-point {rubric} rubric (start 10.0, cap <=6.5 if clipping/floating). "
        "Output ONLY 3 short lines:\n"
        "DEDUCTIONS: ...\n"
        "SUGGESTIONS: ...\n"
        "SCORE: X.X/10.0"
    )
    env = os.environ.copy()
    env["HTTP_PROXY"] = PROXY_URL
    env["HTTPS_PROXY"] = PROXY_URL
    env["MAX_THINKING_TOKENS"] = "0"
    env["CLAUDE_CODE_DISABLE_THINKING"] = "1"
    env["CLAUDE_CODE_DISABLE_ADAPTIVE_THINKING"] = "1"
    cmd = [
        CLAUDE_EXE, "-p", prompt,
        "--model", "sonnet",
        "--tools", "Read",
        "--allowedTools", "Read",
        "--permission-mode", "bypassPermissions",
        "--max-turns", "3",
    ]
    try:
        res = subprocess.run(cmd, stdin=subprocess.DEVNULL, capture_output=True, text=True, encoding="utf-8", errors="replace", env=env, timeout=120)
        out = (res.stdout or "") + ("\n" + res.stderr if res.returncode != 0 and res.stderr else "")
        return "Claude", res.returncode, out.strip(), _extract_score(out)
    except subprocess.TimeoutExpired:
        return "Claude", -1, "TIMEOUT after 90s", None


def main():
    ap = argparse.ArgumentParser(description="External Codex + Claude dual-judge scorer with auto scrap cleanup")
    ap.add_argument("ref_img")
    ap.add_argument("render_img")
    ap.add_argument("--glb", default="", help="Path to exported .glb; deleted automatically if score < threshold")
    ap.add_argument("--threshold", type=float, default=8.5, help="Passing score threshold (default 8.5)")
    ap.add_argument("--rubric", choices=["arch", "organic", "human", "rig", "wave_arm", "creature_rig", "yak_rig"], default="arch", help="Scoring rubric")
    ap.add_argument("--skip-codex", action="store_true", help="Skip external Codex judge")
    ap.add_argument("--skip-claude", action="store_true", help="Skip external Claude judge (paused)")
    args = ap.parse_args()

    ref_path = os.path.abspath(args.ref_img)
    render_path = os.path.abspath(args.render_img)
    ref_j, ref_tmp = _prep_jpeg(ref_path)
    ren_j, ren_tmp = _prep_jpeg(render_path)
    stk_j, stk_tmp = (None, False) if args.skip_claude else _prep_stacked_comparison(ref_path, render_path)

    try:
        with ThreadPoolExecutor(max_workers=2) as ex:
            if args.skip_claude:
                results = [ex.submit(run_codex, ref_j, ren_j, args.rubric).result()]
            elif args.skip_codex:
                results = [ex.submit(run_claude, stk_j or ren_j, args.rubric).result()]
            else:
                f_codex = ex.submit(run_codex, ref_j, ren_j, args.rubric)
                f_claude = ex.submit(run_claude, stk_j or ren_j, args.rubric)
                results = [f_codex.result(), f_claude.result()]
    finally:
        for p, is_t in ((ref_j, ref_tmp), (ren_j, ren_tmp), (stk_j, stk_tmp)):
            if p and is_t and os.path.exists(p):
                try:
                    os.remove(p)
                except OSError:
                    pass

    scores = []
    for name, rc, out, sc in results:
        print(f"=== {name} (exit={rc}, score={sc}) ===")
        print(out)
        print()
        if sc is not None:
            scores.append(sc)

    avg = (sum(scores) / len(scores)) if scores else None
    if avg is not None:
        print(f"FINAL_AVG_SCORE: {avg:.2f}/10.0")
    else:
        print("FINAL_AVG_SCORE: NONE")

    if args.glb:
        glb_path = os.path.abspath(args.glb)
        if avg is None or avg < args.threshold:
            if os.path.exists(glb_path):
                os.remove(glb_path)
                print(f"CLEANED_REJECTED_GLB: {glb_path}")
        else:
            print(f"PASS_KEEP_GLB: {glb_path}")
            # Prune older rejected round PNGs in the same directory
            stem = re.sub(r"_r\d+$", "", os.path.splitext(os.path.basename(render_path))[0])
            for p in glob.glob(os.path.join(os.path.dirname(render_path), f"{stem}_r*.png")):
                if os.path.abspath(p) != render_path:
                    try:
                        os.remove(p)
                        print(f"PRUNED_OLD_RENDER: {p}")
                    except OSError:
                        pass


if __name__ == "__main__":
    main()
