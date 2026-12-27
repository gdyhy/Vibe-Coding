"""Compare aligned 2048px mouse sheets.

Run python scripts/measure_mouse.py reference.jpg out_mouse/mouse_r20.png out_mouse/mouse_r21.png

Regions use local panel pixels (origin at top left). Luma is BT.709 Y' on
8-bit sRGB. The mask estimates the coat boundary, not individual whiskers.
"""
import argparse
import json
from pathlib import Path

import numpy as np
from PIL import Image, ImageFilter


PANELS = ('quarter', 'front', 'side', 'back')
EARS = (((205, 349), (400, 580)), ((290, 443), (580, 730)),
        ((270, 435),), ((299, 465), (559, 725)))
FLOOR = ((524, 844, 670, 878), (477, 835, 546, 871),
         (420, 789, 535, 823), (388, 830, 489, 866))
REGIONS = (
    dict(chin=(266, 587, 316, 605), chest=(352, 618, 428, 668), flank=(571, 497, 673, 604)),
    dict(chin=(487, 596, 537, 610), chest=(475, 629, 549, 682), belly=(484, 700, 540, 735)),
    dict(belly=(498, 655, 579, 687), ribs=(480, 542, 510, 572), thigh=(665, 561, 695, 591)),
    dict(back=(455, 479, 564, 588)),
)
LUMA = np.array([.2126, .7152, .0722])


def span(line):
    hits = np.flatnonzero(line)
    if not hits.size:
        raise ValueError('Missing landmark. Check panel order and registration.')
    return int(hits[0]), int(hits[-1])


def measure(path):
    with Image.open(path) as sheet:
        if sheet.size != (2048, 2048):
            raise ValueError(f'{path} must be a 2048 x 2048 sheet')
        sheet = sheet.convert('RGB')
    results, masks, curves = {}, {}, {}
    for i, name in enumerate(PANELS):
        x, y = (i % 2) * 1024, (i // 2) * 1024
        panel = sheet.crop((x, y, x+1024, y+1024))
        luma = np.asarray(panel) @ LUMA
        smooth = np.asarray(panel.filter(ImageFilter.BoxBlur(3)), dtype=float)
        mask = (smooth @ LUMA < 193) & (smooth[:, :, 0] - smooth[:, :, 2] > 12)
        # Exclude paws, most of the tail and the shadow catcher from overlap.
        masks[name] = mask[:710]
        stats = results[name] = {}
        regions = dict(REGIONS[i], floor=FLOOR[i], paper=(18, 895, 100, 934))
        stats['luma'] = {k: round(float(luma[t:b, l:r].mean()), 2)
                         for k, (l, t, r, b) in regions.items()}
        stats['shadow_drop'] = round(stats['luma']['paper'] - stats['luma']['floor'], 2)
        stats['ears_top_y'] = [span(mask[:, l:r].sum(1) >= 5)[0] for l, r in EARS[i]]
        if name == 'front':
            # Tilt proxy from apex to outer edge. Ear bases overlap the crown.
            for j, (l, r) in enumerate(EARS[i]):
                top = stats['ears_top_y'][j]
                apex = l + sum(span(mask[top+5, l:r])) / 2
                outer = l + span(mask[390, l:r])[j]
                stats.setdefault('ears_apex_x', []).append(apex)
                stats.setdefault('ears_outward_run_px', []).append(abs(outer-apex))
                outward = (apex-512) * (1 if j else -1)
                # Use two isolated horizontal sections above the crown. This
                # angle measures the visible upper pinna, not the ear canal.
                lower = l + sum(span(mask[top+42, l:r])) / 2
                run = outward - abs(lower-512)
                tilt = np.degrees(np.arctan2(run, 37))
                stats.setdefault('upper_ear_tilt_deg', []).append(round(float(tilt), 2))
            stats['width_px'] = {}
            for row in (440, 485, 520, 600, 650, 700):
                left, right = span(mask[row])
                stats['width_px'][row] = right-left+1
        if name == 'side':
            top = mask.argmax(axis=0)
            for label, start, stop in [('bridge', 115, 266), ('dorsal', 450, 801)]:
                if not mask[:, start:stop].any(axis=0).all():
                    raise ValueError(f'Missing {label} contour in {path}')
                curves[label] = top[start:stop]
            stats['neck_dip_px'] = int(top[450:496].max() - top[540:620].min())
            stats['dorsal_y'] = {k: int(top[k]) if mask[:, k].any() else None
                                 for k in range(450, 826, 25)}
            stats['muzzle_y_span'] = {k: span(mask[:, k]) for k in range(125, 251, 25)}
            stats['bridge_slope'] = float((top[250] - top[125]) / 125)
            left, right = span(mask[410:630].sum(0) > 10)
            foot = span(mask[:, 250:440].sum(1) > 10)[1]
            height = foot - stats['ears_top_y'][0] + 1
            stats.update(length_px=right-left+1, height_px=height,
                         length_over_height=round((right-left+1)/height, 4))
    return results, masks, curves


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('reference', type=Path)
    cli.add_argument('renders', nargs='+', type=Path)
    args = cli.parse_args()
    reference, masks, curves = measure(args.reference)
    report = {'reference': reference}
    for path in args.renders:
        result, other, profiles = measure(path)
        for k, m in masks.items():
            result[k]['upper_mask_iou_pct'] = round(float(
                100 * (m & other[k]).sum() / (m | other[k]).sum()), 2)
        for k, values in curves.items():
            result['side'][k+'_mae_px'] = round(float(np.abs(values-profiles[k]).mean()), 2)
        report[path.name] = result
    print(json.dumps(report, indent=2))


if __name__ == '__main__':
    main()
