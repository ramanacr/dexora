"""Build our own fixture, decode, patch, reconstruct, sign and verify.
No third-party APK input is accepted. Use a dedicated emulator, never a personal device.
"""
import argparse, hashlib, json, os, re, shutil, subprocess, tempfile, time, zipfile
from pathlib import Path
import xml.etree.ElementTree as ET
from . import core, index, migrate, transform

ROOT=Path(__file__).resolve().parents[1]
PASSWORD='dexora-fixture-only'
SPEC=ROOT/'specs'/'p0-fixture.json'
APKTOOL_SHA256='66cf4524a4a45a7f56567d08b2c9b6ec237bcdd78cee69fd4a59c8a0243aeafa'

def run(args, *, capture=False):
    args=[str(a) for a in args]
    print('>', ' '.join(args), flush=True)
    return subprocess.run(args,check=True,text=True,capture_output=capture,timeout=180).stdout

def binary(folder,name):
    p=folder/(name+('.exe' if os.name=='nt' else ''))
    if not p.is_file(): raise FileNotFoundError(p)
    return p

def java_jar(path): return ['java','-jar',path]

def ui_expect(spec=None):
    """Visible UI state implied by a spec applied to the original fixture."""
    e={'label':core.OLD_NAME,'large':False,'marker':'UNCHANGED: READY'}
    for op in (spec or {}).get('operations',[]):
        if op['op']=='set_string_resource' and op['name']=='app_name' and not op.get('qualifier'): e['label']=op['value']
        elif op['op']=='set_boolean_return': e['large']=op['value']
        elif op['op']=='replace_string_literal' and op['expect']==e['marker']: e['marker']=op['value']
        else: raise core.Rejected('No UI expectation for operation: '+op['op'])
    return e

def verify_ui(xml, expect, density, font_scale):
    core.require(abs(font_scale-1.0)<0.001,'Font scale must be 1.0 for pixel comparison')
    if isinstance(expect,bool): expect=ui_expect(transform.load(SPEC) if expect else None)  # P0 contract
    patched=expect['large']
    expected_mode='MODE: LARGE' if patched else 'MODE: DEFAULT'
    expected={expect['label'],expected_mode,expect['marker'],*expect.get('extra',())}
    nodes=list(ET.fromstring(xml).iter('node'))
    core.require(expected <= {n.get('text') for n in nodes},'UI labels differ')
    modes=[n for n in nodes if n.get('text')==expected_mode and n.get('package')==core.PACKAGE]
    core.require(len(modes)==1,'Mode node missing or ambiguous')
    size=re.fullmatch(r'DEXORA_TEXT_SIZE_PX=([0-9]+(?:\.[0-9]+)?)',modes[0].get('content-desc',''))
    core.require(size is not None,'Text size readback missing')
    actual=float(size[1]); expected_px=(24 if patched else 14)*density/160
    core.require(abs(actual-expected_px)<=0.5,'Actual TextView size differs')
    return {'actual_px':actual,'expected_px':expected_px,'density_dpi':density,'font_scale':font_scale}

def runtime(adb, serial, apk, expect):
    prefix=[adb,'-s',serial]
    core.require(run(prefix+['shell','getprop','ro.kernel.qemu'],capture=True).strip()=='1','Target is not an emulator')
    scale=float(run(prefix+['shell','settings','get','system','font_scale'],capture=True).strip())
    density_text=run(prefix+['shell','wm','density'],capture=True)
    densities=re.findall(r'(?:Physical|Override) density:\s*(\d+)',density_text)
    core.require(bool(densities),'Unable to read display density')
    density=int(densities[-1])
    run(prefix+['install','-r',apk]); run(prefix+['shell','am','force-stop',core.PACKAGE])
    run(prefix+['shell','am','start','-W','-n',core.PACKAGE+'/.MainActivity'])
    last=None
    for _ in range(5):
        run(prefix+['shell','uiautomator','dump','/sdcard/dexora-window.xml'])
        xml=run(prefix+['exec-out','cat','/sdcard/dexora-window.xml'],capture=True)
        apk.with_suffix('.xml').write_text(xml,encoding='utf-8')
        try:
            evidence=verify_ui(xml,expect,density,scale)
        except (core.Rejected,ET.ParseError) as exc:
            last=exc; time.sleep(1); continue
        screenshot=subprocess.run([str(x) for x in prefix+['exec-out','screencap','-p']],check=True,capture_output=True,timeout=30).stdout
        core.require(screenshot.startswith(b'\x89PNG\r\n\x1a\n'),'Screenshot is not PNG')
        apk.with_suffix('.png').write_bytes(screenshot)
        return evidence
    raise RuntimeError('UI assertions failed: '+str(last))


def build_fixture(src, aapt, android, d8, w):
    """Compile a project-owned fixture source tree into an unsigned APK."""
    w.mkdir(); classes=w/'classes'; classes.mkdir(); dex=w/'dex'; dex.mkdir()
    run([aapt,'compile','--dir',src/'res','-o',w/'resources.zip'])
    run([aapt,'link','-I',android,'--manifest',src/'AndroidManifest.xml','-o',w/'unsigned.apk',w/'resources.zip'])
    run(['javac','--release','8','-classpath',android,'-d',classes,*sorted((src/'src').rglob('*.java'))])
    run(['java','-cp',d8,'com.android.tools.r8.D8','--debug','--lib',android,'--min-api','23','--output',dex,*sorted(classes.rglob('*.class'))])
    with zipfile.ZipFile(w/'unsigned.apk','a',compression=zipfile.ZIP_DEFLATED) as z: z.write(dex/'classes.dex','classes.dex')
    return w/'unsigned.apk'

def rebuild_equivalent(spec, resolved, applied_db, post_db):
    """After rebuild+re-decode, the index must equal the applied tree's index, except raw-byte hashes of
    XML resource files the spec rewrote (Apktool re-encodes them; canonical content is checked separately)."""
    xml={r['file'] for op,r in zip(spec['operations'],resolved) if op['op']=='set_string_resource'}
    d=index.diff(applied_db,post_db)
    core.require(set(d)<={'files','meta'},'Rebuilt index differs from applied index: '+','.join(sorted(d)))
    core.require(all(r[0]=='source_digest' for r in d.get('meta',{}).get('removed',[])+d.get('meta',{}).get('added',[])),'Index metadata differs after rebuild')
    files=sorted({r[0] for r in d.get('files',{}).get('removed',[])+d.get('files',{}).get('added',[])})
    core.require(set(files)<=xml,'Rebuilt file differs from applied file: '+','.join(sorted(set(files)-xml)))
    return files

def index_and_check(decoded, db, patched):
    digest=index.build(decoded,db); con=index.connect(db)
    try: facts=index.fixture_facts(con)
    finally: con.close()
    core.require(facts==index.expected_fixture_facts(patched),'Index facts differ from fixture expectations: '+json.dumps(facts,sort_keys=True))
    return {'digest':digest,'facts':'PASS'}

def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--sdk',default=os.getenv('ANDROID_SDK_ROOT') or os.getenv('ANDROID_HOME'))
    parser.add_argument('--apktool-jar',required=True,type=Path)
    parser.add_argument('--build-tools',default='35.0.0'); parser.add_argument('--platform',default='35')
    parser.add_argument('--output',type=Path,required=True)
    parser.add_argument('--emulator',help='Explicit emulator serial, e.g. emulator-5554')
    parser.add_argument('--matrix',type=Path,help='Directory of regression specs (P4), each built, signed and verified')
    parser.add_argument('--benchmark',type=Path,help='Directory of extra benchmark specs (P5); builds fixture-v2 and migrates')
    a=parser.parse_args(argv)
    out=a.output.resolve(); out.mkdir(parents=True,exist_ok=False)
    report={'status':'FAILED_OR_INCOMPLETE','stages':{},'tools':{'build_tools':a.build_tools,'platform':a.platform},'runtime':'NOT_RUN','phase':'preflight'}
    def record():
        tmp=out/'report.json.tmp'
        tmp.write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
        tmp.replace(out/'report.json')
    record()
    try:
        core.require(a.sdk,'Android SDK path required')
        if a.emulator:
            core.require(a.emulator.startswith('emulator-') and a.emulator[9:].isdigit(),'Only dedicated emulator serials accepted')
        sdk=Path(a.sdk).resolve(); bt=sdk/'build-tools'/a.build_tools; android=sdk/'platforms'/('android-'+a.platform)/'android.jar'
        aapt=binary(bt,'aapt2'); align=binary(bt,'zipalign'); d8=bt/'lib'/'d8.jar'; signer=bt/'lib'/'apksigner.jar'; apktool=a.apktool_jar.resolve()
        for p in (android,d8,signer,apktool): core.require(p.is_file(),f'Missing tool: {p}')
        core.require(core.sha256(apktool)==APKTOOL_SHA256,'Unverified Apktool release; P0 requires the pinned archive')
        for name in ('java','javac','keytool'): core.require(shutil.which(name),f'Missing tool: {name}')
        if a.emulator:
            adb=binary(sdk/'platform-tools','adb')
        report['tools'].update(apktool_sha256=core.sha256(apktool),apktool_version=run(java_jar(apktool)+['--version'],capture=True).strip())
        report['tools'].update(android_jar_sha256=core.sha256(android),d8_sha256=core.sha256(d8),apksigner_sha256=core.sha256(signer),aapt2_sha256=core.sha256(aapt),zipalign_sha256=core.sha256(align),java_version=subprocess.run(['java','-version'],check=True,capture_output=True,text=True,timeout=30).stderr.strip()); report['phase']='build'; record()
        with tempfile.TemporaryDirectory(prefix='dexora-') as temp:
            w=Path(temp); key=w/'fixture.p12'
            run(['keytool','-genkeypair','-keystore',key,'-storetype','PKCS12','-storepass',PASSWORD,'-keypass',PASSWORD,'-alias','fixture','-keyalg','RSA','-keysize','2048','-validity','365','-dname','CN=Dexora Fixture Only'])
            def sign(unsigned,dest):
                aligned=w/(dest.stem+'-aligned.apk'); run([align,'-f','4',unsigned,aligned])
                run(java_jar(signer)+['sign','--ks',key,'--ks-key-alias','fixture','--ks-pass','pass:'+PASSWORD,'--key-pass','pass:'+PASSWORD,'--out',dest,aligned])
                run(java_jar(signer)+['verify','--verbose',dest]); run([align,'-c','4',dest])
                return core.inventory(dest)
            unsigned_v1=build_fixture(ROOT/'fixture',aapt,android,d8,w/'build-v1')
            original=out/'original.apk'; report['stages']['original']=sign(unsigned_v1,original); record()
            def decode(apk,directory): run(java_jar(apktool)+['d','-f','-o',directory,apk])
            for name,patched in [('roundtrip',False),('patched',True)]:
                decoded=w/name; decode(original,decoded)
                if name=='roundtrip':
                    index.copy_text_tree(decoded,out/'decoded-original')
                    report['index']={'original':index_and_check(decoded,out/'index-original.db',False)}; record()
                pre=w/(name+'-pre.db'); index.build(decoded,pre)
                if patched:
                    spec=transform.load(SPEC); applied=transform.apply(spec,decoded,pre); m=applied['manifest']
                    report['transform']={'spec':SPEC.relative_to(ROOT).as_posix(),'resolved':applied['resolved']}; record()
                else:
                    m=core.apply(decoded,apply_patch=False)
                expected_snapshot=core.content_snapshot(decoded)
                unsigned=w/(name+'-unsigned.apk'); run(java_jar(apktool)+['b',decoded,'-o',unsigned])
                dest=out/(name+'.apk'); report['stages'][name]=sign(unsigned,dest)
                check=w/(name+'-check'); decode(dest,check); core.verify(check,m,patched)
                core.require(core.content_snapshot(check)==expected_snapshot,'Unexpected decoded smali or resource difference')
                report['index'][name]=index_and_check(check,out/f'index-{name}.db',patched)
                if patched:
                    post=out/f'index-{name}.db'; transform.verify(spec,check,post,m)
                    report['transform']['changed_tables']=sorted(transform.check_diff(spec,applied['resolved'],pre,post)); report['transform']['postconditions']='PASS'
                report['stages'][name]['decoded_postconditions']='PASS'; report['stages'][name]['decoded_content_files']=len(expected_snapshot); report['stages'][name]['semantic_sha256']=hashlib.sha256(json.dumps({'manifest':m,'content':expected_snapshot},sort_keys=True).encode()).hexdigest(); record()
            matrix_specs=sorted(a.matrix.resolve().glob('*.json')) if a.matrix else []
            if a.matrix: core.require(matrix_specs,'Regression matrix is empty')
            report['matrix']={}
            for sp in matrix_specs:
                name='v-'+sp.stem; core.require(re.fullmatch(r'v-[a-z0-9-]{1,40}',name) is not None,'Invalid matrix spec name')
                vspec=transform.load(sp); expect=ui_expect(vspec)
                decoded=w/name; decode(original,decoded); pre=w/(name+'-pre.db'); index.build(decoded,pre)
                applied=transform.apply(vspec,decoded,pre); m=applied['manifest']
                applied_db=w/(name+'-applied.db'); index.build(decoded,applied_db); expected_snapshot=core.content_snapshot(decoded)
                unsigned=w/(name+'-unsigned.apk'); run(java_jar(apktool)+['b',decoded,'-o',unsigned])
                dest=out/(name+'.apk'); entry=sign(unsigned,dest)
                check=w/(name+'-check'); decode(dest,check)
                core.require(core.content_snapshot(check)==expected_snapshot,f'{name}: unexpected decoded difference after rebuild')
                post=w/(name+'-post.db'); post_digest=index.build(check,post)
                reencoded=rebuild_equivalent(vspec,applied['resolved'],applied_db,post)
                transform.verify(vspec,check,post,m); changed=sorted(transform.check_diff(vspec,applied['resolved'],pre,post))
                entry.update(spec=sp.relative_to(ROOT).as_posix() if sp.is_relative_to(ROOT) else sp.name,resolved=applied['resolved'],changed_tables=changed,reencoded_xml=reencoded,
                             index_digest=post_digest,ui_expect=expect,decoded_postconditions='PASS',
                             semantic_sha256=hashlib.sha256(json.dumps({'manifest':m,'content':expected_snapshot},sort_keys=True).encode()).hexdigest())
                report['matrix'][name]=entry; record()
            if a.benchmark:
                report['phase']='benchmark'; record()
                v2=out/'v2-original.apk'; bench={'v2_original':sign(build_fixture(ROOT/'fixture-v2',aapt,android,d8,w/'build-v2'),v2)}
                v1dec=w/'bench-v1'; decode(original,v1dec); v2dec=w/'bench-v2'; decode(v2,v2dec)
                index.copy_text_tree(v2dec,out/'decoded-v2')
                truth=json.loads((ROOT/'fixture-v2'/'MIGRATION-TRUTH.json').read_text(encoding='utf-8'))['methods']
                specs=migrate.load_specs([SPEC,*matrix_specs,*sorted(a.benchmark.resolve().glob('*.json'))])
                result=migrate.benchmark(specs,v1dec,v2dec,truth); bench.update(result)
                core.require(all(v['wrong']==0 for v in result['summary'].values()),'Benchmark: a strategy resolved a wrong method')
                core.require(result['summary']['fingerprint']['coverage']==1.0,'Benchmark: fingerprint migration incomplete')
                core.require(all(v['status']=='APPLIED' for v in result['migrated_specs'].values()),'Benchmark: a migrated spec failed to apply')
                report['benchmark']=bench; record()
                v1db=w/'bench-v1.db'; index.build(v1dec,v1db); pre=w/'bench-v2-pre.db'; index.build(v2dec,pre)
                p0=transform.load(SPEC); migrated,notes=migrate.migrate_spec(p0,v1db,pre)
                applied=transform.apply(migrated,v2dec,pre); m=applied['manifest']
                v2_applied=w/'bench-v2-applied.db'; index.build(v2dec,v2_applied); expected_snapshot=core.content_snapshot(v2dec)
                unsigned=w/'v2-patched-unsigned.apk'; run(java_jar(apktool)+['b',v2dec,'-o',unsigned])
                dest=out/'v2-patched.apk'; entry=sign(unsigned,dest); check=w/'v2-patched-check'; decode(dest,check)
                core.require(core.content_snapshot(check)==expected_snapshot,'v2-patched: unexpected decoded difference after rebuild')
                post=w/'bench-v2-post.db'; post_digest=index.build(check,post)
                reencoded=rebuild_equivalent(migrated,applied['resolved'],v2_applied,post)
                transform.verify(migrated,check,post,m); changed=sorted(transform.check_diff(migrated,applied['resolved'],pre,post))
                entry.update(migration=notes,resolved=applied['resolved'],changed_tables=changed,index_digest=post_digest,reencoded_xml=reencoded,
                             ui_expect=dict(ui_expect(p0),extra=['BETA: OFF']),decoded_postconditions='PASS',
                             semantic_sha256=hashlib.sha256(json.dumps({'manifest':m,'content':expected_snapshot},sort_keys=True).encode()).hexdigest())
                bench['v2_patched']=entry; record()
            if a.emulator:
                report['phase']='runtime'; record()
                p0=transform.load(SPEC)
                for name in ('original','roundtrip','patched'):
                    report['stages'][name]['font_readback']=runtime(adb,a.emulator,out/(name+'.apk'),ui_expect(p0 if name=='patched' else None))
                    report['stages'][name]['ui_smoke']='PASS'; record()
                for name,entry in report['matrix'].items():
                    entry['font_readback']=runtime(adb,a.emulator,out/(name+'.apk'),entry['ui_expect'])
                    entry['ui_smoke']='PASS'; record()
                if a.benchmark:  # v2 has a higher versionCode, so it is installed last
                    entry=report['benchmark']['v2_patched']
                    entry['font_readback']=runtime(adb,a.emulator,out/'v2-patched.apk',entry['ui_expect'])
                    entry['ui_smoke']='PASS'; record()
                report['runtime']='PASS'
            report['status']='PASS' if report['runtime']=='PASS' else 'STATIC_PASS_RUNTIME_NOT_RUN'
            report['phase']='complete'
    except Exception as e:
        report['error']=str(e); report['error_type']=type(e).__name__; raise
    finally: record()

if __name__=='__main__': main()
