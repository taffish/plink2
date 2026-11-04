#!/usr/bin/env python3
"""对固定成员安装契约做离线负向/恢复测试，不冒充生产下载。"""
import fcntl
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

helper = sys.argv[1]
with tempfile.TemporaryDirectory(prefix='plink2-resource-test-') as td:
    t = Path(td)
    payload = b'resource fixture\n'
    m = dict(id='tiny-v1', version='1', source='synthetic fixture', license='CC0 synthetic', files=[dict(name='tiny.txt',url='https://example.invalid/tiny',sha256=hashlib.sha256(payload).hexdigest(),bytes=len(payload))])
    catalog=t/'catalog.json'; catalog.write_text(json.dumps(dict(schema=1,members=[m])))
    root=t/'root'; root.mkdir()
    cases=[]
    def run(label, tail, code=0, marker=None):
        r=subprocess.run([sys.executable,helper,*tail],text=True,capture_output=True)
        ok=(r.returncode==code if code==0 else r.returncode!=0) and (marker is None or marker in r.stdout+r.stderr)
        cases.append(dict(label=label,exit=r.returncode,passed=ok,stdout=r.stdout,stderr=r.stderr))
        print(json.dumps(cases[-1]),flush=True)
        assert ok,label
    args=['--catalog',str(catalog),'--resource-root',str(root),'--member','tiny-v1']
    run('dry-run', ['install',*args,'--dry-run'])
    run('selector-required',['install','--catalog',str(catalog),'--dry-run'],1,'--member is required')
    run('missing-root',['install',*args[:-2],'--resource-root',str(t/'absent'),'--member','tiny-v1'],1,'existing actual')
    key=hashlib.sha256(json.dumps(m,sort_keys=True,separators=(',',':')).encode()).hexdigest()
    partial=root/('.partial-'+key); partial.mkdir(mode=0o700)
    stage=partial/'member'; stage.mkdir(mode=0o700)
    (stage/'tiny.txt').write_bytes(payload)
    lock=open(root/'.plink2-resources.lock','w'); os.fchmod(lock.fileno(),0o600); fcntl.flock(lock,fcntl.LOCK_EX)
    run('lock-refusal',['install',*args],1,'locked')
    lock.close()
    lockpath=root/'.plink2-resources.lock'; lockpath.chmod(0o644)
    run('permissive-lock-refusal',['install',*args],1,'unsafe lock')
    lockpath.chmod(0o600)
    run('verified-cache-promote',['install',*args],marker='INSTALLED')
    target=root/'tiny-v1'
    assert target.stat().st_mode & 0o777 == 0o755
    assert all(f.stat().st_mode & 0o777 == 0o644 for f in target.iterdir())
    run('verify',['verify',*args],marker='VERIFIED')
    run('idempotent',['install',*args],marker='VERIFIED')
    # A bad unrelated member must block install and verify before any mutation.
    sibling=root/'broken-v1'; sibling.mkdir(); (sibling/'keep').write_bytes(b'old recovery evidence')
    newmember=dict(m,id='new-v1')
    catalog.write_text(json.dumps(dict(schema=1,members=[m,newmember])))
    before={str(f.relative_to(root)):f.read_bytes() for f in root.rglob('*') if f.is_file()}
    run('bad-sibling-new-install',['install','--catalog',str(catalog),'--resource-root',str(root),'--member','new-v1'],1,'receipt')
    run('bad-sibling-idempotent',['install',*args],1,'receipt')
    run('bad-sibling-verify',['verify',*args],1,'receipt')
    assert before=={str(f.relative_to(root)):f.read_bytes() for f in root.rglob('*') if f.is_file()}
    assert not (root/'new-v1').exists()
    (sibling/'keep').unlink(); sibling.rmdir()
    catalog.write_text(json.dumps(dict(schema=1,members=[m])))
    run('whole-root-recovery',['install',*args],marker='VERIFIED')
    (target/'tiny.txt').write_bytes(b'x'*len(payload))
    run('same-size-corrupt',['verify',*args],1,'mismatch')
    run('no-overwrite-corrupt',['install',*args],1,'mismatch')
    (target/'tiny.txt').write_bytes(payload)
    (target/'extra').write_text('unexpected')
    run('extra-file',['verify',*args],1,'unexpected')
    (target/'extra').unlink()
    (target/'tiny.txt').unlink(); (target/'tiny.txt').symlink_to(catalog)
    run('symlink-file',['verify',*args],1,'mismatch')
    (target/'tiny.txt').unlink(); (target/'tiny.txt').write_bytes(payload)
    (target/'receipt.json').write_text('{}')
    run('wrong-receipt',['verify',*args],1,'invalid member ID')
    # URL/size/hash validation must precede network or install.
    for field,value in [('url','http://example.invalid/tiny'),('bytes',0),('sha256','bad'),('name','../escape')]:
        bad=json.loads(json.dumps(m)); bad['files'][0][field]=value
        catalog.write_text(json.dumps(dict(schema=1,members=[bad])))
        run('reject-'+field,['install',*args,'--dry-run'],1)
    catalog.write_text(json.dumps(dict(schema=1,members=[m])))
    source=t/'source'; source.mkdir(); (source/'tiny.txt').write_bytes(payload)
    for label, prefix in [('empty',b''),('prefix',payload[:5]),('absent',None),('bad-prefix',b'BAD')]:
        newroot=t/label; newroot.mkdir()
        part=newroot/('.partial-'+key); part.mkdir(mode=0o700)
        staged=part/'member'; staged.mkdir(mode=0o700)
        if prefix is not None: (staged/'tiny.txt').write_bytes(prefix)
        extra=['--catalog',str(catalog),'--resource-root',str(newroot),'--member','tiny-v1','--source-dir',str(source)]
        run('resume-'+label,['install',*extra],1 if label=='bad-prefix' else 0)
        if label=='bad-prefix':
            assert (staged/'tiny.txt').read_bytes()==prefix
        else:
            run('resume-idempotent-'+label,['install',*extra],marker='VERIFIED')
            assert not part.exists()
    # A re-signed local receipt may not impersonate a reserved packaged member.
    fixed=json.loads((Path(helper).resolve().parent/'resources.json').read_text())['members'][0]['id'] if (Path(helper).resolve().parent/'resources.json').is_file() else json.loads((Path(helper).resolve().parents[1]/'src/resources.json').read_text())['members'][0]['id']
    forged=dict(m,id=fixed); foreign=t/'forged.json';foreign.write_text(json.dumps(dict(schema=1,members=[forged])))
    run('reserved-id',['install','--catalog',str(foreign),'--member',fixed,'--dry-run'],1,'reserved official')
    for node in ('tiny.txt','receipt.json','READY','SHA256SUMS'):
        hazard=t/('hardlink-'+node);hazard.mkdir()
        slot=hazard/('.partial-'+key);slot.mkdir(mode=0o700);stage=slot/'member';stage.mkdir(mode=0o700)
        outside=t/('sentinel-'+node);outside.write_bytes(b'keep me');os.link(outside,stage/node)
        run('hardlink-'+node,['install','--catalog',str(catalog),'--resource-root',str(hazard),'--member','tiny-v1','--source-dir',str(source)],1,'unexpected staging')
        assert outside.read_bytes()==b'keep me' and not (hazard/m['id']).exists()
    # A concurrent empty destination must never be replaced.
    import importlib.machinery
    mod=importlib.machinery.SourceFileLoader('resources',helper).load_module()
    a=t/'promotion'; b=t/'existing'; a.mkdir(); b.mkdir(); (a/'keep').write_text('x')
    try: mod.promote(a,b)
    except OSError: pass
    else: raise AssertionError('promotion overwrote existing directory')
    assert (a/'keep').read_text()=='x' and b.is_dir()
    # Unsupported filesystems must fail closed, never fall back to replacing rename.
    import ctypes, errno
    from unittest.mock import patch
    class Unsupported:
        def renameat2(self, *args):
            ctypes.set_errno(errno.EINVAL)
            return -1
    with patch.object(mod.ctypes, 'CDLL', return_value=Unsupported()):
        try: mod.promote(a,t/'new-target')
        except OSError as e: assert 'completed partial retained' in str(e)
        else: raise AssertionError('unsupported promotion unexpectedly succeeded')
    assert (a/'keep').read_text()=='x' and not (t/'new-target').exists()
    print('PASS',len(cases),'resource contract tests')
