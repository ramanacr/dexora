import json
import sys
from pathlib import Path

def compare(root, runtime=True):
    files=sorted(Path(root).rglob('report.json'))
    if len(files)!=2:
        raise SystemExit(f'Expected two independent reports, found {len(files)}')
    reports=[json.loads(f.read_text()) for f in files]
    for r in reports:
        if (r.get('status'),r.get('runtime')) != (('PASS','PASS') if runtime else ('STATIC_PASS_RUNTIME_NOT_RUN','NOT_RUN')):
            raise SystemExit('Integration or runtime did not pass')
        for stage in ('original','roundtrip','patched'):
            s=r['stages'][stage]
            if runtime and (s.get('ui_smoke')!='PASS' or not s.get('font_readback')):
                raise SystemExit(f'Missing runtime evidence: {stage}')
        for stage in ('roundtrip','patched'):
            if r['stages'][stage].get('decoded_postconditions')!='PASS':
                raise SystemExit(f'Missing static evidence: {stage}')
        if r['stages']['roundtrip']['semantic_sha256']==r['stages']['patched']['semantic_sha256']:
            raise SystemExit('Expected a semantic change')
    for stage in ('roundtrip','patched'):
        hashes=[r['stages'][stage]['semantic_sha256'] for r in reports]
        if hashes[0]!=hashes[1]:
            raise SystemExit(f'Non-reproducible decoded contents: {stage}')
        print(stage, hashes[0])
    for key in ('original','roundtrip','patched'):
        entries=[r.get('index',{}).get(key) for r in reports]
        if any(not e or e.get('facts')!='PASS' for e in entries):
            raise SystemExit(f'Missing index evidence: {key}')
        if entries[0]['digest']!=entries[1]['digest']:
            raise SystemExit(f'Non-reproducible index: {key}')
        print('index', key, entries[0]['digest'])
    if reports[0]['index']['original']['digest']!=reports[0]['index']['roundtrip']['digest']:
        raise SystemExit('Roundtrip index differs from original index')
    transforms=[r.get('transform') for r in reports]
    if not all(t and t.get('postconditions')=='PASS' for t in transforms):
        raise SystemExit('Missing transform postconditions')
    if any(json.dumps(t,sort_keys=True)!=json.dumps(transforms[0],sort_keys=True) for t in transforms):
        raise SystemExit('Non-reproducible transform resolution')
    print('transform', transforms[0]['spec'], transforms[0]['changed_tables'])
    matrices=[r.get('matrix') or {} for r in reports]
    if len(matrices[0])<4 or sorted(matrices[0])!=sorted(matrices[1]):
        raise SystemExit('Regression matrix missing or differs between repeats')
    for name in sorted(matrices[0]):
        a,b=matrices[0][name],matrices[1][name]
        for e in (a,b):
            if e.get('decoded_postconditions')!='PASS' or (runtime and e.get('ui_smoke')!='PASS'):
                raise SystemExit(f'Missing regression evidence: {name}')
        for k in ('semantic_sha256','index_digest','resolved','changed_tables','ui_expect'):
            if json.dumps(a.get(k),sort_keys=True)!=json.dumps(b.get(k),sort_keys=True):
                raise SystemExit(f'Non-reproducible regression result: {name} {k}')
        print('matrix', name, a['semantic_sha256'])
    benches=[r.get('benchmark') for r in reports]
    if not all(benches):
        raise SystemExit('Migration benchmark missing')
    for b in benches:
        v2=b.get('v2_patched') or {}
        if v2.get('decoded_postconditions')!='PASS' or (runtime and v2.get('ui_smoke')!='PASS'):
            raise SystemExit('Missing v2 migration evidence')
        if any(v['wrong'] for v in b['summary'].values()) or b['summary']['fingerprint']['coverage']!=1.0:
            raise SystemExit('Benchmark gate failed')
    for k in ('summary','cases','migrated_specs'):
        if json.dumps(benches[0][k],sort_keys=True)!=json.dumps(benches[1][k],sort_keys=True):
            raise SystemExit(f'Non-reproducible benchmark: {k}')
    for k in ('semantic_sha256','index_digest','resolved','migration'):
        if json.dumps(benches[0]['v2_patched'][k],sort_keys=True)!=json.dumps(benches[1]['v2_patched'][k],sort_keys=True):
            raise SystemExit(f'Non-reproducible v2 migration: {k}')
    print('benchmark', json.dumps(benches[0]['summary'],sort_keys=True))
    if reports[0]['tools']!=reports[1]['tools']:
        raise SystemExit('Tool provenance differs between repeats')
    print('PASS: two clean fixture integrations; matching decoded semantic fingerprints')

if __name__=='__main__':
    compare(sys.argv[1], runtime='--static' not in sys.argv[2:])
