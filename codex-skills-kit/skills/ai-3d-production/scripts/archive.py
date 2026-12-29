"""Verify, search, register, and publish 3D asset packages. Python 3.11+."""
from pathlib import Path
import argparse, datetime, hashlib, html, json, os, re, shutil, sys, uuid
from urllib.parse import quote

ROOT = Path(r'<ASSET_LIBRARY_DIR>\3D模型库')
REQUIRED = {'model.blend', 'model.glb', 'front.png', 'right.png', 'top.png', 'prompts.md'}
OPTIONAL = {'recipe.py', 'iso.png'}


def check(ok, reason):
    if not ok:
        raise ValueError(reason)


def digest(p):
    with p.open('rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()


def read(p):
    m = json.loads((p / 'manifest.json').read_text(encoding='utf-8'))
    check(re.fullmatch(r'[\w-]{1,48}', m['id']) and not re.fullmatch(r'(?i:con|prn|aux|nul|com\d|lpt\d)', m['id']), 'bad asset id')
    check(re.fullmatch(r'v\d{8}-\d{6}-[a-f0-9]{6}', m['version']), 'bad version')
    return m


def verify(p):
    m = read(p)
    files = set(m['sha256'])
    check(REQUIRED <= files <= REQUIRED | OPTIONAL, 'unexpected or missing file')
    check({f.name for f in p.iterdir()} == files | {'manifest.json'}, 'file list mismatch')
    for name in sorted(files):
        f = p / name
        check(f.is_file() and not f.is_symlink() and f.stat().st_size > 0 and digest(f) == m['sha256'][name], f'corrupt: {f}')
    return m


def publish(p, root):
    m = verify(p)
    root.mkdir(parents=True, exist_ok=True)
    d = root / m['id']
    check(d.resolve().parent == root.resolve(), 'unsafe destination')
    d.mkdir(exist_ok=True)
    target = d / m['version']
    if target.exists():
        check(target.resolve().parent == d.resolve() and verify(target) == m, 'conflict, existing version preserved')
        print('UNCHANGED', target)
        return
    temp = d / ('.incoming-' + uuid.uuid4().hex)
    shutil.copytree(p, temp)
    check(verify(temp) == m, 'copy failed')
    temp.rename(target)
    verify(target)
    print('PUBLISHED', target)


def catalog_file(root):
    return root.parent / 'catalog.json'


def load_catalog(root):
    cf = catalog_file(root)
    if not cf.is_file():
        return {'version': 1, 'count': 0, 'items': []}
    try:
        data = json.loads(cf.read_text(encoding='utf-8'))
        if isinstance(data, dict) and isinstance(data.get('items'), list):
            return data
    except (OSError, ValueError):
        pass
    return {'version': 1, 'count': 0, 'items': []}


def save_catalog(root, data):
    cf = catalog_file(root)
    data['count'] = len(data['items'])
    tmp = cf.parent / (f'.catalog-{uuid.uuid4().hex}.tmp')
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding='utf-8')
    os.replace(tmp, cf)


def collect_entries(root, latest=False):
    entries = []
    for f in sorted(root.glob('*/v*/manifest.json')):
        p = f.parent
        try:
            m = read(p)
            check((p.parent.name, p.name) == (m['id'], m['version']), 'wrong folder')
            entries.append((m, p))
        except (ValueError, KeyError, TypeError, OSError) as e:
            print('SKIPPED', p, e, file=sys.stderr)
    if latest:
        by_id = {}
        for m, p in entries:
            prev = by_id.get(m['id'])
            if prev is None or m['version'] > prev[0]['version']:
                by_id[m['id']] = (m, p)
        entries = sorted(by_id.values(), key=lambda x: (x[0]['id'].lower(), x[0]['version']))
    return entries


def catalog(root, write=False, latest=False, keyword=None):
    entries = collect_entries(root, latest=latest)
    if keyword is not None:
        kw = keyword.lower()
        filtered = []
        for m, p in entries:
            if kw in m['id'].lower():
                filtered.append((m, p))
                continue
            ptxt = (p / 'prompts.md').read_text(encoding='utf-8', errors='ignore').lower() if (p / 'prompts.md').is_file() else ''
            if kw in ptxt:
                filtered.append((m, p))
        entries = filtered
    rows = []
    render_entries = sorted(entries, key=lambda x: x[0]['version'], reverse=True) if write else entries
    for m, p in render_entries:
        size = ' × '.join(f'{x:.3g}' for x in m['dimensions_m'])
        print(m['id'], m['version'], size, 'm', p)
        if write:
            path = quote(p.relative_to(root).as_posix())
            title = html.escape(m['id'] + ' / ' + m['version'])
            views = ['front', 'right', 'top']
            if (p / 'iso.png').is_file():
                views.append('iso')
            images = ''.join(f'<a href="{path}/{v}.png"><img width="160" alt="{v}" src="{path}/{v}.png"></a>' for v in views)
            links = ' · '.join(f'<a href="{path}/{k}">{t}</a>' for k, t in [('model.blend', 'Blender'), ('model.glb', 'GLB'), ('prompts.md', '提示词'), ('manifest.json', '清单')])
            rows.append(f'<article data-key="{html.escape((m["id"] + " " + size).lower())}"><h2>{title}</h2><p>{size} m · {int(m["triangles"])} 三角形</p>{images}<p>{links}</p></article>')
    if write:
        page = '<!doctype html><meta charset=utf-8><title>三维资产库</title><style>body{background:#f2f4f7;color:#142a38;font:16px system-ui;margin:4%}input{width:100%;max-width:420px;padding:10px 12px;border:1px solid #c5d0dc;border-radius:10px;font:inherit;margin:8px 0 16px}article{background:white;padding:18px;margin:16px 0;border-radius:14px}img{background:#dae0e6;margin:3px}a{color:#006963}</style><h1>三维资产库</h1><p>正视 · 右视 · 顶视 · 透视</p><input id="q" placeholder="按名称/尺寸筛选..." oninput="for(const a of document.querySelectorAll(\'article\'))a.style.display=a.dataset.key.includes(this.value.trim().toLowerCase())?\'\':\'none\'">'
        tmp = root / ('index-' + uuid.uuid4().hex + '.tmp')
        tmp.write_text(page + ''.join(rows), encoding='utf-8')
        os.replace(tmp, root / 'index.html')
    print('VERSIONS', len(entries))

    if keyword is not None:
        kw = keyword.lower()
        cat_data = load_catalog(root)
        cat_hits = []
        for item in cat_data.get('items', []):
            hay = ' '.join([
                str(item.get('id', '')),
                str(item.get('category', '')),
                str(item.get('style', '')),
                ' '.join(item.get('tags') or []),
                str(item.get('source', '')),
                str(item.get('quality_note', '')),
            ]).lower()
            if kw in hay:
                cat_hits.append(item)
        for item in cat_hits:
            tags = ','.join(item.get('tags') or [])
            print(f"[CATALOG:{item.get('library')}] {item.get('id')} | cat={item.get('category')} | style={item.get('style')} | tags=[{tags}] | glb={item.get('glb_path')}")
        print('CATALOG_HITS', len(cat_hits))


def copy_asset(root, asset_id, version, dest_dir):
    check(dest_dir is not None, 'supply --to <dest_dir>')
    asset_dir = root / asset_id
    if asset_dir.is_dir():
        if version:
            pkg = asset_dir / version
            check(pkg.is_dir(), 'Version not found: ' + version)
        else:
            versions = sorted((d for d in asset_dir.iterdir() if d.is_dir() and (d / 'manifest.json').is_file()), key=lambda d: d.name, reverse=True)
            check(versions, 'No valid versions for: ' + asset_id)
            pkg = versions[0]
        m = verify(pkg)
        out = dest_dir / m['id']
        out.mkdir(parents=True, exist_ok=True)
        for name in ('model.blend', 'model.glb', 'prompts.md'):
            shutil.copy2(pkg / name, out / name)
        print('COPIED', pkg, '->', out)
        return

    cat_data = load_catalog(root)
    match = next((it for it in cat_data.get('items', []) if it.get('id') == asset_id), None)
    check(match is not None, 'Asset not found: ' + asset_id)
    glb = Path(match['glb_path'])
    check(glb.is_file(), 'GLB missing: ' + str(glb))
    out = dest_dir / asset_id
    out.mkdir(parents=True, exist_ok=True)
    shutil.copy2(glb, out / glb.name)
    print('COPIED_CATALOG', glb, '->', out / glb.name)


def register_asset(root, args):
    check(args.source and args.id, 'supply --source and --id')
    check(re.fullmatch(r'[\w-]{1,64}', args.id), 'bad asset id')
    src = Path(args.source)
    check(src.exists(), 'Source not found: ' + str(src))
    pack = args.pack or 'GitHub'
    dest = root.parent / 'OpenSource' / pack / args.id
    dest.mkdir(parents=True, exist_ok=True)

    if src.is_file():
        shutil.copy2(src, dest / src.name)
        glb_path = dest / src.name
    else:
        for f in src.iterdir():
            if f.is_file():
                shutil.copy2(f, dest / f.name)
        glbs = list(dest.glob('*.glb')) + list(dest.glob('*.gltf'))
        check(glbs, 'No .glb/.gltf found in source dir')
        glb_path = glbs[0]

    tags = [t.strip() for t in (args.tags or '').split(',') if t.strip()]
    entry = {
        'id': args.id,
        'library': 'OpenSource',
        'rel_path': f'OpenSource/{pack}/{args.id}',
        'glb_path': str(glb_path),
        'preview_path': '',
        'category': args.category or 'prop',
        'style': args.style or 'stylized',
        'tags': tags,
        'source': args.source_url or pack,
        'license': args.license or 'unknown',
        'triangles': None,
        'dimensions_m': None,
        'quality_note': f'Registered {datetime.date.today().isoformat()} from {pack}',
    }
    (dest / 'meta.json').write_text(json.dumps(entry, ensure_ascii=False, indent=2), encoding='utf-8')

    cat_data = load_catalog(root)
    cat_data['items'] = [it for it in cat_data['items'] if it.get('id') != args.id]
    cat_data['items'].append(entry)
    save_catalog(root, cat_data)
    print('REGISTERED', args.id, '->', glb_path)

    if args.to:
        out = args.to / args.id
        out.mkdir(parents=True, exist_ok=True)
        shutil.copy2(glb_path, out / glb_path.name)
        print('COPIED_TO_PROJECT', glb_path, '->', out / glb_path.name)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('action', choices=['list', 'search', 'copy', 'publish', 'verify', 'index', 'register'])
    parser.add_argument('paths', nargs='*')
    parser.add_argument('--root', type=Path, default=ROOT)
    parser.add_argument('--latest', action='store_true')
    parser.add_argument('--to', type=Path)
    parser.add_argument('--source')
    parser.add_argument('--id')
    parser.add_argument('--category', default='prop')
    parser.add_argument('--style', default='stylized')
    parser.add_argument('--tags', default='')
    parser.add_argument('--source-url', default='')
    parser.add_argument('--license', default='CC0')
    parser.add_argument('--pack', default='GitHub')
    a = parser.parse_args()
    if a.root == ROOT and os.name != 'nt':
        raise ValueError('Use an explicit Windows library mount')
    if a.action == 'register':
        register_asset(a.root, a)
    elif a.action in ('publish', 'verify'):
        check(a.paths, 'supply at least one version directory')
        for raw in a.paths:
            p = Path(raw)
            if a.action == 'publish':
                publish(p, a.root)
            else:
                verify(p)
                print('VERIFIED', p)
        if a.action == 'publish':
            check(a.root.is_dir(), 'Library unavailable: ' + str(a.root))
            catalog(a.root, write=True)
    elif a.action == 'copy':
        check(1 <= len(a.paths) <= 2, 'usage: copy <id> [version] --to <dest_dir>')
        check(a.root.is_dir(), 'Library unavailable: ' + str(a.root))
        copy_asset(a.root, a.paths[0], a.paths[1] if len(a.paths) == 2 else None, a.to)
    elif a.action == 'search':
        check(len(a.paths) == 1, 'usage: search <keyword>')
        check(a.root.is_dir(), 'Library unavailable: ' + str(a.root))
        catalog(a.root, write=False, latest=a.latest, keyword=a.paths[0])
    else:
        check(a.root.is_dir(), 'Library unavailable: ' + str(a.root))
        catalog(a.root, write=(a.action == 'index'), latest=a.latest)


if __name__ == '__main__':
    try:
        main()
    except (OSError, ValueError, KeyError, TypeError) as e:
        sys.exit('INCOMPLETE: ' + str(e))
