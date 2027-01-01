import sys
from pathlib import Path
p=Path('/workspace/modern/tests/lab/flow.py')
sys.path.insert(0, str(p.parent))
s=p.read_text()
s=s[:s.index('root=Path')]+'cookies={}\n'+Path('/workspace/modern/infra/test/local/http.py.in').read_text()+s[s.index("pw='Synthetic"):]
s=s.replace('GRANT ALL','GRANT SELECT,INSERT,UPDATE,DELETE')
s+="\nassert repeated=='2' and changed is True\n"
exec(compile(s,str(p),'exec'),{'__file__':str(p)})
