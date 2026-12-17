"""Build a Java source set with javac + R8 (release, obfuscated) and disassemble the DEX with standalone baksmali.

Used for the P7-A synthetic set only; third-party apps are built by their own Gradle wrapper. Only `classes*.dex`
and `mapping.txt` leave the build directory. Nothing here runs Apktool or AAPT.
"""
from dataclasses import dataclass
from pathlib import Path
import os, shutil, subprocess, zipfile

BAKSMALI_MAIN = 'com.android.tools.smali.baksmali.Main'


@dataclass(frozen=True)
class R8Output:
    dex_dir: Path
    mapping: Path


def _run(cmd):
    r = subprocess.run([str(x) for x in cmd], capture_output=True, text=True)
    if r.returncode != 0:
        raise RuntimeError(f'{Path(str(cmd[0])).name} failed ({r.returncode}): {(r.stderr or r.stdout)[-2000:]}')
    return r


def build(src: Path, out: Path, *, android_jar: Path, d8_jar: Path, rules: Path, min_api: int = 23) -> R8Output:
    """javac --release 8 against `android_jar`, then R8 --release with `rules`; returns the DEX dir and mapping."""
    out = Path(out)
    if out.exists():
        shutil.rmtree(out)
    classes, dex_dir, mapping = out / 'classes', out / 'dex', out / 'mapping.txt'
    classes.mkdir(parents=True); dex_dir.mkdir()
    sources = sorted(str(p) for p in Path(src).rglob('*.java'))
    if not sources:
        raise ValueError(f'no .java sources under {src}')
    _run(['javac', '-nowarn', '--release', '8', '-encoding', 'UTF-8', '-classpath', android_jar, '-d', classes,
          *sources])
    jar = out / 'input.jar'
    with zipfile.ZipFile(jar, 'w', zipfile.ZIP_DEFLATED) as z:
        for p in sorted(classes.rglob('*.class')):
            z.write(p, p.relative_to(classes).as_posix())
    _run(['java', '-cp', d8_jar, 'com.android.tools.r8.R8', '--release', '--lib', android_jar,
          '--min-api', str(min_api), '--pg-conf', rules, '--pg-map-output', mapping, '--output', dex_dir, jar])
    if not list(dex_dir.glob('classes*.dex')) or not mapping.is_file():
        raise RuntimeError('R8 produced no classes*.dex or no mapping.txt')
    return R8Output(dex_dir, mapping)


def baksmali_cmd(jar: Path):
    """A fat baksmali jar runs with `-jar`; a directory of jars (baksmali + its dependencies) runs on `-cp`."""
    jar = Path(jar)
    if jar.is_dir():
        jars = sorted(str(p) for p in jar.glob('*.jar'))
        if not jars:
            raise ValueError(f'no jars in {jar}')
        return ['java', '-cp', os.pathsep.join(jars), BAKSMALI_MAIN]
    return ['java', '-jar', str(jar)]


def baksmali(dex_dir: Path, out: Path, *, jar: Path) -> Path:
    """Disassemble every `classes*.dex` in `dex_dir` into `out/<dexname>` (the layout `index.build_dex` reads)."""
    out = Path(out)
    dexes = sorted(Path(dex_dir).glob('classes*.dex'))
    if not dexes:
        raise ValueError(f'no classes*.dex in {dex_dir}')
    if out.exists():
        shutil.rmtree(out)
    for dex in dexes:
        _run([*baksmali_cmd(jar), 'd', dex, '-o', out / dex.stem])
    return out
