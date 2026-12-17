"""Fetch the pinned P7 tool jars (bench/tools.json) and verify SHA-256; any mismatch fails closed."""
from pathlib import Path
import argparse, hashlib, json, sys, time, urllib.request


def fetch(manifest: Path, dest: Path, *, tool='baksmali', retries=6, delay=15) -> Path:
    spec = json.loads(Path(manifest).read_text(encoding='utf-8'))[tool]
    dest = Path(dest); dest.mkdir(parents=True, exist_ok=True)
    for jar in spec['jars']:
        path = dest / jar['name']
        if path.is_file() and hashlib.sha256(path.read_bytes()).hexdigest() == jar['sha256']:
            continue
        for attempt in range(retries):
            try:
                with urllib.request.urlopen(jar['url'], timeout=120) as r:
                    data = r.read()
                break
            except OSError:
                if attempt == retries - 1:
                    raise
                time.sleep(delay * (attempt + 1))
        got = hashlib.sha256(data).hexdigest()
        if got != jar['sha256']:
            path.unlink(missing_ok=True)
            raise ValueError(f"{jar['name']}: SHA-256 {got} does not match the pinned {jar['sha256']}")
        path.write_bytes(data)
    return dest


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('manifest', type=Path)
    ap.add_argument('dest', type=Path)
    a = ap.parse_args(argv)
    print(fetch(a.manifest, a.dest))


if __name__ == '__main__':
    sys.exit(main())
