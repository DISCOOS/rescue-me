"""Run from Git root with the tested 84/src directory as argument."""
import base64, hashlib, json, pathlib, sys, zlib, subprocess
def git(*args):
    return subprocess.check_output(['git',*args])
root=pathlib.Path(sys.argv[1])
rev=(root/'VERSION').read_text().strip()
if git('rev-parse',rev).decode().strip()!=rev:
    sys.exit('invalid version')
files={}
packed={}
for name in git('ls-tree','-r','--name-only',rev+':src').decode().splitlines():
    if name in ['classes/RescueMe/SMS/'+x+'.php' for x in ('Clickatell','Sveve','UMS')]:
        continue
    data=git('show',rev+':src/'+name)
    if name=='min/config.php':
        data=data.replace(b"dirname(__FILE__).DIRECTORY_SEPARATOR.'cache'",b"dirname(__DIR__, 2).'/cache'")
        packed[name]=base64.b64encode(data).decode()
    elif (root/name).read_bytes()!=data:
        sys.exit('unexpected build drift '+name)
    files[name]=hashlib.sha256(data).hexdigest()
for p in [root/'VERSION',root/'config.minify.php',root/'classes/RescueMe/SMS/Drill.php',*(root/'vendor').rglob('*')]:
    if p.is_file():
        name=str(p.relative_to(root))
        data=p.read_bytes()
        files[name]=hashlib.sha256(data).hexdigest()
        packed[name]=base64.b64encode(data).decode()
print(base64.b64encode(zlib.compress(json.dumps([rev,files,packed]).encode())).decode())
