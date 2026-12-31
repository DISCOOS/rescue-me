"""Assemble an inactive test tree. No service, config or database access."""
import base64, hashlib, json, pathlib, sys, tempfile, zlib, os
P=pathlib.Path
os.umask(0o077)
base=P.cwd()
if not base.name.startswith('pilotrun') or not (base/'84/src').is_dir():
    sys.exit('expected test lab directory')
source=base/'84/src'
rev,expected,packed=json.loads(zlib.decompress(base64.b64decode(sys.stdin.read())))
if len(rev)!=40 or any(c not in '0123456789abcdef' for c in rev):
    sys.exit('invalid revision')
target=base/'releases'/rev
def check(path,root):
    if not path.is_relative_to(root) or path.resolve()!=path or path==root:
        sys.exit('unsafe path')
def digest(b):
    return hashlib.sha256(b).hexdigest()
check(target,base)
contents={}
for name,h in expected.items():
    p=source/name
    check(p,source)
    if name in ('config.php','outbox') or name.startswith('sessions/'):
        sys.exit('runtime path')
    b=base64.b64decode(packed[name]) if name in packed else p.read_bytes()
    if digest(b)!=h:
        sys.exit('changed '+name)
    contents[name]=b
def verify(folder):
    seen=set()
    for p in folder.rglob('*'):
        check(p,folder)
        if p.is_file():
            name=str(p.relative_to(folder))
            if digest(p.read_bytes())!=expected.get(name):
                sys.exit('unexpected or changed '+name)
            seen.add(name)
    if seen!=set(expected):
        sys.exit('incomplete release')
if not target.exists():
    target.parent.mkdir(exist_ok=True)
    tmp=P(tempfile.mkdtemp(dir=target.parent))
    for name,b in contents.items():
        p=tmp/name
        p.parent.mkdir(parents=True,exist_ok=True)
        p.write_bytes(b)
    verify(tmp)
    tmp.rename(target)
    print('staged')
verify(target)
print('verified',target,len(expected))
