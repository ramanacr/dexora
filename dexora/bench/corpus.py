"""P7-B corpus: selection rules for candidate apps, and validation of `bench/corpus.json`.

Selection rules (spec): licence GPL-2.0(+)/GPL-3.0/Apache-2.0/MIT/BSD; the release build type of the module sets
minification on (verified from the build file, not assumed); not Flutter/React Native; built by its own Gradle
wrapper. The floor is >= 5 apps x >= 3 tags. For each app, the first version pair is calibration, the rest are
evaluation.
"""
from pathlib import Path
import hashlib, json, re, shutil

from . import source

ALLOWED_LICENCES = ('GPL-2.0', 'GPL-2.0+', 'GPL-3.0', 'GPL-3.0+', 'Apache-2.0', 'MIT', 'BSD')
MIN_APPS, MIN_TAGS = 5, 3
APP_KEYS = ('id', 'repo', 'licence', 'module', 'task', 'jdk', 'tags')
TAG_KEYS = ('tag', 'sha', 'wrapper_sha256')
JDKS = ('17', '21')  # the runner's preinstalled JAVA_HOME_<n>_X64
_HEX40, _HEX64 = re.compile(r'^[0-9a-f]{40}$'), re.compile(r'^[0-9a-f]{64}$')
_RELEASE = re.compile(r'(?:\brelease|getByName\(\s*"release"\s*\)|named\(\s*"release"\s*\)|create\(\s*"release"\s*\))\s*\{')
_MINIFY = re.compile(r'\b(?:minifyEnabled\s*(?:=\s*)?|isMinifyEnabled\s*=\s*)true\b')


def licence(repo_dir: Path):
    texts = [p.read_text(encoding='utf-8', errors='replace') for p in sorted(Path(repo_dir).iterdir())
             if p.is_file() and re.match(r'(?i)(licen[cs]e|copying)', p.name)]
    for t in texts:
        if 'GNU AFFERO GENERAL PUBLIC LICENSE' in t:
            return 'AGPL-3.0'
        if 'GNU GENERAL PUBLIC LICENSE' in t:
            return 'GPL-3.0' if re.search(r'Version 3', t) else 'GPL-2.0' if re.search(r'Version 2', t) else None
        if 'Apache License' in t and 'Version 2.0' in t:
            return 'Apache-2.0'
        if 'Permission is hereby granted, free of charge' in t:
            return 'MIT'
        if 'Redistribution and use in source and binary forms' in t:
            return 'BSD'
    return None


def _block(text, start):
    depth, i = 1, start
    while i < len(text) and depth:
        depth += {'{': 1, '}': -1}.get(text[i], 0); i += 1
    return text[start:i]


def minify_on(repo_dir: Path, module: str) -> bool:
    for name in ('build.gradle', 'build.gradle.kts'):
        p = Path(repo_dir) / module / name
        if p.is_file():
            text = re.sub(r'//[^\n]*|/\*.*?\*/', '', p.read_text(encoding='utf-8', errors='replace'), flags=re.S)
            if any(_MINIFY.search(_block(text, m.end())) for m in _RELEASE.finditer(text)):
                return True
    return False


def non_jvm(repo_dir: Path) -> bool:
    root = Path(repo_dir)
    if (root / 'pubspec.yaml').exists():
        return True
    pkg = root / 'package.json'
    if pkg.is_file() and 'react-native' in pkg.read_text(encoding='utf-8', errors='replace'):
        return True
    for name in ('settings.gradle', 'settings.gradle.kts'):
        p = root / name
        if p.is_file() and re.search(r'flutter|react-native', p.read_text(encoding='utf-8', errors='replace')):
            return True
    return False


_DONTOBFUSCATE = re.compile(r'^\s*-dontobfuscate\b', re.M)


def obfuscates(repo_dir: Path) -> bool:
    """False when any ProGuard/R8 rules file in the source tree turns renaming off: such a release keeps its
    original names, so its tag pairs measure nothing. Rules shipped inside dependencies cannot be seen here;
    a build without a mapping.txt fails collection instead."""
    for p in Path(repo_dir).rglob('*'):
        if p.suffix in ('.pro', '.cfg', '.txt') and p.is_file() and 'build' not in p.relative_to(repo_dir).parts \
                and _DONTOBFUSCATE.search(p.read_text(encoding='utf-8', errors='replace')):
            return False
    return True


def check_app(repo_dir: Path, module: str) -> list[str]:
    """Failed selection rules for a checked-out candidate (empty: it passes)."""
    fail = []
    if licence(repo_dir) not in ALLOWED_LICENCES:
        fail.append('licence')
    if not minify_on(repo_dir, module):
        fail.append('minify')
    if not obfuscates(repo_dir):
        fail.append('obfuscation')
    if non_jvm(repo_dir):
        fail.append('non_jvm')
    if not (Path(repo_dir) / 'gradlew').is_file():
        fail.append('gradlew')
    return fail


def load(path: Path) -> dict:
    data = json.loads(Path(path).read_text(encoding='utf-8'))
    apps = data.get('apps')
    if not isinstance(apps, list):
        raise ValueError('corpus: `apps` must be a list')
    ids = set()
    for a in apps:
        missing = [k for k in APP_KEYS if k not in a]
        if missing:
            raise ValueError(f"corpus app {a.get('id')}: missing {missing}")
        if a['id'] in ids:
            raise ValueError(f"corpus: duplicate app id {a['id']}")
        ids.add(a['id'])
        if not a['repo'].startswith('https://github.com/'):
            raise ValueError(f"corpus app {a['id']}: repo must be a public GitHub URL")
        if a['licence'] not in ALLOWED_LICENCES:
            raise ValueError(f"corpus app {a['id']}: licence {a['licence']} not allowed")
        if a['jdk'] not in JDKS:
            raise ValueError(f"corpus app {a['id']}: jdk must be one of {JDKS}")
        for t in a['tags']:
            if [k for k in TAG_KEYS if k not in t]:
                raise ValueError(f"corpus app {a['id']} tag {t.get('tag')}: needs {TAG_KEYS}")
            if not _HEX40.match(t['sha']):
                raise ValueError(f"corpus app {a['id']} tag {t['tag']}: sha must be a full commit SHA")
            if not _HEX64.match(t['wrapper_sha256']):
                raise ValueError(f"corpus app {a['id']} tag {t['tag']}: wrapper_sha256 must be a SHA-256")
        if len(a['tags']) < MIN_TAGS:
            raise ValueError(f"corpus app {a['id']}: {len(a['tags'])} tags, need >= {MIN_TAGS}")
    if len(apps) < MIN_APPS:
        raise ValueError(f'corpus: {len(apps)} apps, need >= {MIN_APPS}')
    return data


def pairs(data: dict) -> list[dict]:
    out = []
    for a in data['apps']:
        for i, (t1, t2) in enumerate(zip(a['tags'], a['tags'][1:])):
            out.append({'app': a['id'], 'v1': t1['tag'], 'v2': t2['tag'], 'sha1': t1['sha'], 'sha2': t2['sha'],
                        'split': 'calibration' if i == 0 else 'evaluation'})
    return out


def _sha256(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def collect(repo_dir: Path, module: str, out: Path, *, app_id: str, tag: str, sha: str) -> Path:
    """Keep only what the benchmark reads from one build: the R8 task's `classes*.dex`, its `mapping.txt`, and
    the source tree's declared methods. No APK, resource or decoded tree leaves the build directory."""
    build = Path(repo_dir) / module / 'build'
    dex_dirs = sorted({p.parent for p in (build / 'intermediates' / 'dex').glob('**/minify*WithR8/classes*.dex')})
    maps = sorted((build / 'outputs' / 'mapping').glob('*/mapping.txt'))
    if len(dex_dirs) != 1 or len(maps) != 1:
        raise ValueError(f'expected exactly one R8 DEX output and one mapping.txt, found {len(dex_dirs)} and {len(maps)}')
    dexes = sorted(dex_dirs[0].glob('classes*.dex'))
    if any(p.is_symlink() for p in [*dexes, maps[0], dex_dirs[0], maps[0].parent]):
        raise ValueError('R8 outputs must be regular files written by the build, not symlinks')
    out = Path(out)
    if out.exists():
        shutil.rmtree(out)
    (out / 'dex').mkdir(parents=True)
    for d in dexes:
        shutil.copyfile(d, out / 'dex' / d.name)
    shutil.copyfile(maps[0], out / 'mapping.txt')
    source.write(source.methods(repo_dir), out / 'source-methods.json')
    files = {p.relative_to(out).as_posix(): _sha256(p) for p in sorted(out.rglob('*')) if p.is_file()}
    (out / 'manifest.json').write_text(json.dumps({'app': app_id, 'tag': tag, 'sha': sha, 'files': files},
                                                  indent=1, sort_keys=True), encoding='utf-8')
    return out


def verify(out: Path) -> dict:
    """Re-hash a collected build against its manifest (cache restores are checked before use)."""
    man = json.loads((Path(out) / 'manifest.json').read_text(encoding='utf-8'))
    present = {p.relative_to(out).as_posix() for p in Path(out).rglob('*') if p.is_file()} - {'manifest.json'}
    if present != set(man['files']):
        raise ValueError(f'{out}: files differ from manifest')
    for rel, digest in man['files'].items():
        if _sha256(Path(out) / rel) != digest:
            raise ValueError(f'{out}: {rel} does not match its manifest SHA-256')
    return man


def matrix(data: dict) -> list[dict]:
    """One isolated build per (app, tag): everything the build job needs, so it never reads this repository."""
    return [{'app': a['id'], 'repo': a['repo'], 'module': a['module'], 'task': a['task'], 'jdk': a['jdk'],
             'tag': t['tag'], 'sha': t['sha'], 'wrapper_sha256': t['wrapper_sha256']}
            for a in data['apps'] for t in a['tags']]


def pair_matrix(data: dict, split: str = 'all') -> list[dict]:
    """One evaluation cell per version pair: the two cached builds it restores and the pair's split."""
    jdk = {a['id']: a['jdk'] for a in data['apps']}
    return [{**p, 'jdk': jdk[p['app']]} for p in pairs(data) if split == 'all' or p['split'] == split]


def main(argv=None) -> int:
    import argparse
    ap = argparse.ArgumentParser(prog='python -m dexora.bench.corpus')
    sub = ap.add_subparsers(dest='cmd', required=True)
    m = sub.add_parser('matrix'); m.add_argument('corpus')
    pm = sub.add_parser('pairs'); pm.add_argument('corpus'); pm.add_argument('--split', default='all',
                                                                        choices=('all', 'calibration', 'evaluation'))
    c = sub.add_parser('check'); c.add_argument('repo_dir'); c.add_argument('module')
    k = sub.add_parser('collect')
    for name in ('repo_dir', 'module', 'out'):
        k.add_argument(name)
    for name in ('--app', '--tag', '--sha'):
        k.add_argument(name, required=True)
    v = sub.add_parser('verify'); v.add_argument('out')
    args = ap.parse_args(argv)
    if args.cmd == 'matrix':
        print(json.dumps(matrix(load(Path(args.corpus))), separators=(',', ':')))
    elif args.cmd == 'pairs':
        print(json.dumps(pair_matrix(load(Path(args.corpus)), args.split), separators=(',', ':')))
    elif args.cmd == 'check':
        failures = check_app(Path(args.repo_dir), args.module)
        for f in failures:
            print(f'check failed: {f}')
        return 1 if failures else 0
    elif args.cmd == 'collect':
        collect(Path(args.repo_dir), args.module, Path(args.out), app_id=args.app, tag=args.tag, sha=args.sha)
        print(json.dumps(verify(Path(args.out))['files'], indent=1, sort_keys=True))
    else:
        verify(Path(args.out))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
