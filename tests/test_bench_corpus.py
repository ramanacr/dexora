import copy, hashlib, json, shutil, tempfile, textwrap, unittest
from pathlib import Path

from dexora.bench import corpus, source

GPL3 = 'GNU GENERAL PUBLIC LICENSE\n Version 3, 29 June 2007\n'
APACHE = 'Apache License\n Version 2.0, January 2004\n'
GROOVY_ON = '''android {
    buildTypes {
        debug { minifyEnabled false }
        release {
            minifyEnabled true
            proguardFiles getDefaultProguardFile('proguard-android-optimize.txt')
        }
    }
}
'''
KTS_ON = '''android {
    buildTypes {
        getByName("debug") { isMinifyEnabled = true }
        named("release") {
            isMinifyEnabled = true
        }
    }
}
'''
GROOVY_OFF = '''android {
    buildTypes {
        debug { minifyEnabled true }
        release { minifyEnabled false }
    }
}
'''


def app(root, files):
    for name, text in files.items():
        p = root / name
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(textwrap.dedent(text), encoding='utf-8')
    return root


class CheckAppTests(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp)

    def test_check_app_rules(self):
        ok = app(self.tmp / 'ok', {'LICENSE': GPL3, 'gradlew': '#!/bin/sh', 'app/build.gradle': GROOVY_ON})
        self.assertEqual(corpus.check_app(ok, 'app'), [])
        self.assertEqual(corpus.licence(ok), 'GPL-3.0')
        kts = app(self.tmp / 'kts', {'LICENSE.md': APACHE, 'gradlew': '', 'app/build.gradle.kts': KTS_ON})
        self.assertEqual(corpus.check_app(kts, 'app'), [])
        self.assertEqual(corpus.licence(kts), 'Apache-2.0')
        off = app(self.tmp / 'off', {'LICENSE': GPL3, 'gradlew': '', 'app/build.gradle': GROOVY_OFF})
        self.assertEqual(corpus.check_app(off, 'app'), ['minify'])
        flutter = app(self.tmp / 'fl', {'LICENSE': GPL3, 'gradlew': '', 'app/build.gradle': GROOVY_ON,
                                        'pubspec.yaml': 'name: x\ndependencies:\n  flutter:\n'})
        self.assertEqual(corpus.check_app(flutter, 'app'), ['non_jvm'])
        nolic = app(self.tmp / 'nl', {'LICENSE': 'All rights reserved.', 'app/build.gradle': GROOVY_ON})
        self.assertEqual(corpus.check_app(nolic, 'app'), ['licence', 'gradlew'])
        nomod = app(self.tmp / 'nm', {'LICENSE': GPL3, 'gradlew': ''})
        self.assertEqual(corpus.check_app(nomod, 'app'), ['minify'])

    def test_check_app_requires_obfuscation(self):
        base = {'LICENSE': GPL3, 'gradlew': '', 'app/build.gradle': GROOVY_ON}
        plain = app(self.tmp / 'p', {**base, 'app/proguard-rules.pro': '-keep class a.B { *; }\n'})
        self.assertEqual(corpus.check_app(plain, 'app'), [])
        commented = app(self.tmp / 'c', {**base, 'app/proguard-rules.pro': '# -dontobfuscate\n'})
        self.assertEqual(corpus.check_app(commented, 'app'), [])
        names = app(self.tmp / 'n', {**base, 'app/proguard-rules.pro': '-keep class a.B\n  -dontobfuscate\n'})
        self.assertEqual(corpus.check_app(names, 'app'), ['obfuscation'])
        shared = app(self.tmp / 's', {**base, 'proguard/common.pro': '-dontobfuscate\n'})
        self.assertEqual(corpus.check_app(shared, 'app'), ['obfuscation'])


class CorpusLoadTests(unittest.TestCase):
    def corpus(self, apps=5, tags=3):
        return {'apps': [{'id': f'a{i}', 'repo': f'https://github.com/x/a{i}', 'licence': 'GPL-3.0', 'module': 'app',
                          'task': ':app:minifyReleaseWithR8', 'jdk': '17',
                          'tags': [{'tag': f'v{j}', 'sha': f'{j:040d}', 'wrapper_sha256': 'f' * 64}
                                   for j in range(tags)]} for i in range(apps)]}

    def write(self, data):
        d = Path(tempfile.mkdtemp()); self.addCleanup(shutil.rmtree, d)
        (d / 'corpus.json').write_text(json.dumps(data)); return d / 'corpus.json'

    def test_corpus_load_floor(self):
        self.assertEqual(len(corpus.load(self.write(self.corpus()))['apps']), 5)
        with self.assertRaises(ValueError):
            corpus.load(self.write(self.corpus(apps=4)))
        with self.assertRaises(ValueError):
            corpus.load(self.write(self.corpus(tags=2)))

    def test_corpus_load_rejects_bad_shape(self):
        bad = self.corpus(); bad['apps'][0]['licence'] = 'Proprietary'
        with self.assertRaises(ValueError):
            corpus.load(self.write(bad))
        bad = self.corpus(); bad['apps'][1]['tags'][0]['sha'] = 'main'
        with self.assertRaises(ValueError):
            corpus.load(self.write(bad))
        bad = self.corpus(); del bad['apps'][2]['tags'][1]['wrapper_sha256']
        with self.assertRaises(ValueError):
            corpus.load(self.write(bad))

    def test_corpus_load_rejects_unpinned_jdk(self):
        bad = self.corpus(); bad['apps'][0]['jdk'] = '11'
        with self.assertRaises(ValueError):
            corpus.load(self.write(bad))

    def test_matrix_one_cell_per_tag(self):
        cells = corpus.matrix(corpus.load(self.write(self.corpus(apps=5, tags=3))))
        self.assertEqual(len(cells), 15)
        self.assertEqual(cells[0], {'app': 'a0', 'repo': 'https://github.com/x/a0', 'module': 'app',
                                    'task': ':app:minifyReleaseWithR8', 'jdk': '17', 'tag': 'v0',
                                    'sha': '0' * 40, 'wrapper_sha256': 'f' * 64})
        self.assertEqual(len({(c['app'], c['tag']) for c in cells}), 15)

    def test_pair_matrix_carries_cache_keys(self):
        cells = corpus.pair_matrix(corpus.load(self.write(self.corpus(apps=5, tags=3))), split='calibration')
        self.assertEqual(len(cells), 5)
        self.assertEqual(cells[0], {'app': 'a0', 'v1': 'v0', 'v2': 'v1', 'sha1': '0' * 40, 'sha2': '0' * 39 + '1',
                                    'split': 'calibration', 'jdk': '17'})
        self.assertEqual(len(corpus.pair_matrix(corpus.load(self.write(self.corpus())), split='all')), 10)

    def test_pairs_split(self):
        pairs = corpus.pairs(corpus.load(self.write(self.corpus(apps=5, tags=4))))
        mine = [p for p in pairs if p['app'] == 'a0']
        self.assertEqual([(p['v1'], p['v2'], p['split']) for p in mine],
                         [('v0', 'v1', 'calibration'), ('v1', 'v2', 'evaluation'), ('v2', 'v3', 'evaluation')])

    def test_repository_corpus_meets_floor(self):
        path = Path(__file__).resolve().parents[1] / 'bench' / 'corpus.json'
        if not path.exists():
            self.skipTest('bench/corpus.json not selected yet')
        corpus.load(path)


class CollectTests(unittest.TestCase):
    def test_collect_keeps_only_dex_mapping_and_source_methods(self):
        root = Path(tempfile.mkdtemp()); self.addCleanup(shutil.rmtree, root)
        repo = app(root / 'repo', {'app/src/main/java/p/A.java': 'package p; class A { void a() {} }',
                                   'app/build/outputs/mapping/fossRelease/mapping.txt': 'p.A -> a.a:\n',
                                   'app/build/outputs/apk/foss/release/app.apk': 'not kept'})
        dex = repo / 'app/build/intermediates/dex/fossRelease/minifyFossReleaseWithR8'
        dex.mkdir(parents=True)
        (dex / 'classes.dex').write_bytes(b'dex1'); (dex / 'classes2.dex').write_bytes(b'dex2')
        out = corpus.collect(repo, 'app', root / 'out', app_id='x', tag='v1', sha='0' * 40)
        self.assertEqual(sorted(p.name for p in out.iterdir()),
                         ['dex', 'manifest.json', 'mapping.txt', 'source-methods.json'])
        self.assertEqual(sorted(p.name for p in (out / 'dex').iterdir()), ['classes.dex', 'classes2.dex'])
        man = json.loads((out / 'manifest.json').read_text())
        self.assertEqual(man['app'], 'x')
        self.assertEqual(man['files']['dex/classes.dex'], hashlib.sha256(b'dex1').hexdigest())
        self.assertIn(('p.A', 'a'), source.read(out / 'source-methods.json'))
        corpus.verify(out)
        (out / 'dex' / 'classes.dex').write_bytes(b'tampered')
        with self.assertRaises(ValueError):
            corpus.verify(out)

    def test_collect_refuses_symlinked_outputs(self):
        root = Path(tempfile.mkdtemp()); self.addCleanup(shutil.rmtree, root)
        (root / 'secret').write_text('outside the build')
        repo = app(root / 'repo', {'app/src/main/java/p/A.java': 'package p; class A {}'})
        mapping = repo / 'app/build/outputs/mapping/release/mapping.txt'
        mapping.parent.mkdir(parents=True); mapping.symlink_to(root / 'secret')
        dex = repo / 'app/build/intermediates/dex/release/minifyReleaseWithR8'
        dex.mkdir(parents=True); (dex / 'classes.dex').write_bytes(b'dex1')
        with self.assertRaises(ValueError):
            corpus.collect(repo, 'app', root / 'out', app_id='x', tag='v1', sha='0' * 40)

    def test_collect_requires_exactly_one_r8_output(self):
        root = Path(tempfile.mkdtemp()); self.addCleanup(shutil.rmtree, root)
        repo = app(root / 'repo', {'app/x.txt': ''})
        with self.assertRaises(ValueError):
            corpus.collect(repo, 'app', root / 'out', app_id='x', tag='v1', sha='0' * 40)


class SourceMethodsTests(unittest.TestCase):
    def test_source_methods_java_kotlin_nested(self):
        root = Path(tempfile.mkdtemp()); self.addCleanup(shutil.rmtree, root)
        app(root, {
            'src/main/java/com/ex/Service.java': '''
                package com.ex;
                // void commented(int x) {}
                public class Service {
                    private static final String S = "void fake(int y) {";
                    public Service() {}
                    public <T> java.util.List<T> load(int a, String b) throws Exception { return null; }
                    static class Inner {
                        int[] size() { if (true) { return new int[0]; } return null; }
                    }
                    interface Cb { void done(); }
                }
                ''',
            'src/main/kotlin/com/ex/Repo.kt': '''
                package com.ex.data
                fun topLevel(x: Int): Int = x
                class Repo(val id: Long) {
                    var name: String = ""
                    suspend fun fetch(): String { return "" }
                    fun <T> List<T>.ext(): Int = size
                    companion object {
                        fun create(): Repo = Repo(1)
                    }
                    object Cache { fun clear() {} }
                }
                ''',
        })
        got = source.methods(root)
        for want in [('com.ex.Service', 'load'), ('com.ex.Service', '<init>'), ('com.ex.Service$Inner', 'size'),
                     ('com.ex.Service$Cb', 'done'), ('com.ex.data.RepoKt', 'topLevel'), ('com.ex.data.Repo', 'fetch'),
                     ('com.ex.data.Repo', 'ext'), ('com.ex.data.Repo$Companion', 'create'),
                     ('com.ex.data.Repo$Cache', 'clear'), ('com.ex.data.Repo', 'getName'),
                     ('com.ex.data.Repo', 'setName'), ('com.ex.data.Repo', 'getId')]:
            self.assertIn(want, got)
        self.assertNotIn(('com.ex.Service', 'commented'), got)
        self.assertNotIn(('com.ex.Service', 'fake'), got)
        self.assertNotIn(('com.ex.Service', 'if'), got)

    def test_source_methods_json_roundtrip(self):
        root = Path(tempfile.mkdtemp()); self.addCleanup(shutil.rmtree, root)
        app(root, {'A.java': 'package p; class A { void a() {} }'})
        out = root / 'm.json'
        got = source.methods(root)
        source.write(got, out)
        self.assertEqual(source.read(out), got)
        self.assertIn(('p.A', 'a'), got)


if __name__ == '__main__':
    unittest.main()
