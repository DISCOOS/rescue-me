import subprocess as sp, pathlib, json, time, re
P=pathlib.Path
db=P('dbname').read_text().strip()
def sql(v,q,schema=None):
 return sp.check_output(['bash','sql',str(v),schema or db,'-e',q],text=True).splitlines()
def snap(v,schema=None):
 def read(v,q):return sql(v,q,schema)
 result={}
 for t in read(v,'SHOW TABLES'):
  cols=[r.split('\t')[0] for r in read(v,'SHOW COLUMNS FROM `'+t+'`')]
  expr=','.join("IFNULL(HEX(CAST(`"+c+"` AS BINARY)),'-')" for c in cols)
  result[t]=(cols,[r.split('\t') for r in read(v,'SELECT '+expr+' FROM `'+t+'` ORDER BY 1')])
 return result
def sms():return [json.loads(r) for r in P('outbox').read_text().splitlines()]
def http(v,url,*args):
 sp.run(['bash','http',str(v),*args,url],check=True,stdout=sp.DEVNULL)
 s=P('body').read_text()
 assert not any(x in s for x in ['Uncaught','Fatal error','SOAP-ENV:Fault','ErrorException']),s[-800:]
 return s
def freeze(v,state):sql(v,'SET GLOBAL read_only='+state)
def literal(h):return 'NULL' if h=='-' else "CONVERT(X'"+h+"' USING utf8)"
def apply_delta(base,target):
 current=snap(55,back)
 if current==target:return 'already applied'
 assert current==base
 statements=['START TRANSACTION']
 for t,(cols,rows) in target.items():
  old=base[t][1]
  if old==rows:continue
  assert t in ['logs','positions','missing']
  if t=='missing':
   assert len(rows)==len(old)==1
   changed={c:literal(h) for c,h,b in zip(cols,rows[0],old[0]) if h!=b}
   assert set(changed)<=set('sms_delivery sms_error missing_answered missing_answered_user_agent sms_mb_sent last_error last_error_code last_error_desc'.split()),changed
   statements.append('UPDATE missing SET '+','.join('`'+c+'`='+h for c,h in changed.items())+' WHERE missing_id=42')
  else:
   assert all(r in rows for r in old)
   for r in rows:
    if r not in old: statements.append('INSERT INTO `'+t+'` VALUES ('+','.join(map(literal,r))+')')
 statements.append('COMMIT')
 sql(55,';'.join(statements),back)
 assert snap(55,back)==target
 return 'reconciled'
assert re.fullmatch('drill[0-9]+',db)
assert len(sms())==1
link=sms()[0][1].split()[-1]
assert link=='http://127.0.0.1:18372/l/NLF'
freeze(55,'ON')
base=snap(55)
assert len(base)==10 and base==snap(84)
assert sql(84,"SELECT m.missing_id,o.op_id,u.user_id,m.missing_name,m.sms_provider_ref FROM missing m JOIN operations o USING(op_id) JOIN users u USING(user_id) WHERE o.op_closed IS NULL AND sms_sent IS NOT NULL AND sms_delivery IS NULL")==['42\t21\t7\tÆrlig Øvelse Å\tDR-42']
print('PASS baseline all 10 tables, open case 21, missing 42, operator 7, UTF-8, ref DR-42')
assert 'href="/a/NLF"' in http(84,link)
assert 'Your location is received' in http(84,'http://127.0.0.1:18372/r/NLF/1.25/2.5/7/4/1700000000000')
assert sql(84,'SELECT missing_id,lat,lon,acc,alt,UNIX_TIMESTAMP(timestamp_device) FROM positions')==['42\t1.25\t2.5\t7\t4\t1700000000']
utm=sql(84,"SELECT ST_AsText(ST_Transform(ST_GeomFromText('POINT(1.25 2.5)',4326),32631))")[0]
e,n=map(float,utm[6:-1].split())
assert len(sms())==2 and sms()[1][0]=='00000001' and f'31N E{int(e):07} N{int(n):07}' in sms()[1][1],sms()
print('PASS original link and report, device UTC 2023-11-14 22:13:20, UTM',utm)
time.sleep(2)
before=int(time.time())
http(84,'http://127.0.0.1:18372/sms/callback/7','-d','messageId=DR-42&msisdn=4700000000&status=delivered')
ts=int(sql(84,"SELECT UNIX_TIMESTAMP(sms_delivery) FROM missing WHERE sms_provider_ref='DR-42' AND sms_delivery>sms_sent")[0])
assert before<=ts<=time.time()
print('PASS delayed delivery timestamp UTC epoch',ts)
freeze(84,'ON')
assert snap(55)==base
after=snap(84)
back=db+'back'
sql(55,'CREATE DATABASE '+back+' DEFAULT CHARACTER SET utf8; GRANT ALL ON '+back+'.* TO synthetic@localhost')
with open('base.sql') as src: sp.run(['bash','sql','55',back],stdin=src,check=True)
assert snap(55,back)==base
assert after!=base
print('PASS stale source rejected, frozen target, delta:',apply_delta(base,after))
assert apply_delta(base,after)=='already applied'
assert snap(55,back)==after and snap(55)==base
cfg=P('app/config.php')
cfg.write_text(cfg.read_text().replace("'"+db+"'","'"+back+"'"))
db=back
print('PASS byte comparison across all table values, repeat reconciliation no-op')
freeze(55,'OFF')
assert 'href="/a/NLF"' in http(55,link)
assert len(sms())==2 and sms()[0][0]=='00000000'
assert sql(55,'select count(*) from positions')==['1']
assert sql(55,'select UNIX_TIMESTAMP(sms_delivery) from missing')==[str(ts)]
print('PASS same link after failback, 1 position, 1 receipt, 1 mock tracking SMS + 1 operator notification')
