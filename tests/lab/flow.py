import os,sys,re,subprocess as sp,json,time,urllib.parse as url
from pathlib import Path
if not __debug__: raise RuntimeError('assertions required')
R=Path(__file__).resolve().parent
v=sys.argv[1]
assert v in ('55','84')
app=Path.cwd()/v/'src'
sock=str(Path.cwd()/(v+'.sock'))
def sql(q,db=True):
 return sp.check_output(['bash',R/'sql',v]+(['rescueme'] if db else [])+['-e',q],text=True).strip()
assert sql('select @@datadir',False)==str(Path.cwd()/('data'+v))+'/'
print(sql('select version()',False))
sql("CREATE DATABASE rescueme DEFAULT CHARACTER SET utf8; CREATE USER synthetic@localhost; GRANT ALL ON rescueme.* TO synthetic@localhost",False)
sql((app/'db/rescueme.sql').read_text())
defaults = (R/'migration/strict-defaults.sql').read_text()
if v == '55':
 assert sql('SELECT @@sql_mode') == ''
 sql(defaults.replace(" DEFAULT ''", ""))
else:
 assert 'STRICT_TRANS_TABLES' in sql('SELECT @@sql_mode')
 sql(defaults)
 from migration.probe import check
 check(["bash",R/"sql",v,"rescueme"])
root=Path('/workspace')
if v=='55':
 lib='/workspace/legacy/root'
 ld=':'.join(lib+s for s in ['/usr/lib/x86_64-linux-gnu','/lib/x86_64-linux-gnu','/usr/lib'])+':/workspace/cutover/old/usr/lib/x86_64-linux-gnu'
 php=[lib+'/usr/bin/php5-cgi','-n','-d','extension='+lib+'/usr/lib/php5/20090626/mysqli.so']
else:
 ld='/workspace/runtime/usr/lib/x86_64-linux-gnu'
 php=['/workspace/runtime/usr/bin/php-cgi8.4','-n','-d','extension_dir=/workspace/runtime/usr/lib/php/20240924']
 for m in 'mysqlnd mysqli mbstring gettext soap bcmath ctype tokenizer'.split():php+=['-d','extension='+m]
for setting in ['mysqli.default_socket='+sock,'session.save_path='+str(app/'sessions'),'short_open_tag=1','output_buffering=4096','date.timezone=UTC','sendmail_path=/bin/false','allow_url_fopen=0','log_errors=1','display_errors=0','error_log='+str(app/'error.log')]:
 php+=['-d',setting]
version=sp.check_output(php+['-v'],env={'LD_LIBRARY_PATH':ld},text=True).splitlines()[0]
assert ('5.3.10' if v=='55' else '8.4.29') in version
print(version)
cookies={}
def req(who,path,post=None,query=None):
 parts=path.strip('/').split('/')
 if parts[0]=='admin':
  f='admin/index.php'
  if parts[-1].isdigit():q={'id':parts.pop()}
  else:q={}
  q['view']='/'.join(parts[1:])
 elif parts[0]=='sms':f='sms/handle.php';q=dict(request='callback',user=parts[2])
 elif parts[0]=='e':f='trace/error.php';q=dict(zip('id code desc'.split(),parts[1:]))
 elif parts[0]=='a':f='trace/abort.php';q={'id':parts[1]}
 elif parts[0]=='l':f='trace/locate.php';q={'id':parts[1]}
 else:f='trace/report.php';q=dict(zip('id lat lon acc alt timestamp'.split(),parts[1:]))
 q.update(query or {})
 body=url.urlencode(post or {},doseq=True)
 env=dict(LD_LIBRARY_PATH=ld,REDIRECT_STATUS='200',SERVER_NAME='localhost',HTTP_HOST='localhost',SERVER_PORT='80',SERVER_PROTOCOL='HTTP/1.1',REMOTE_ADDR='127.0.0.1',HTTP_USER_AGENT='Mozilla/5.0 (iPhone)',REQUEST_URI=path,SCRIPT_NAME='/'+f,SCRIPT_FILENAME=str(app/f),DOCUMENT_ROOT=str(app),REQUEST_METHOD='POST' if post else 'GET',CONTENT_TYPE='application/x-www-form-urlencoded',CONTENT_LENGTH=str(len(body)),QUERY_STRING=url.urlencode(q),HTTP_COOKIE=cookies.get(who,''))
 res=sp.run(php,input=body.encode(),env=env,cwd=(app/f).parent,capture_output=True,timeout=10)
 out=res.stdout.decode(errors='replace').replace('\r','')
 h,_,b=out.partition('\n\n')
 c=re.search(r'Set-Cookie: (PHPSESSID=[^;]+)',h)
 if c:cookies[who]=c[1]
 (app/'response').write_text(out)
 if res.returncode or 'Status: 5' in h or 'Fatal error' in b or 'Uncaught' in b:
  raise RuntimeError((path,h[:180],res.stderr[:180],(app/'error.log').read_text()[-900:] if (app/'error.log').exists() else ''))
 return h,b
pw='Synthetic-Only-42'
hashval=sp.check_output(['/workspace/runtime/php','-r','require "vendor/autoload.php";define("SALT","demo-stable");echo RescueMe\\User::hash("'+pw+'");'],cwd=Path.cwd()/'84/src',text=True)
for i,state,role in [(1,'active',0),(2,'pending',2),(3,'active',2),(4,'disabled',2)]:
 sql(f"""INSERT INTO users VALUES({i},'Demo{i}','{hashval}','demo{i}@example.invalid','NO','1000000{i}','{state}');
 INSERT INTO roles VALUES({i},'test',{role});
 INSERT INTO modules(user_id,type,impl,config) VALUES({i},'RescueMe\\\\SMS\\\\Provider','RescueMe\\\\SMS\\\\Drill','[]')""")
for role,resources in [(0,['user.all','operations.all']), (2,['user','operations','setup'])]:
 for resource in resources:
  for access in ['read','write']:sql(f"INSERT INTO permissions VALUES({role},0,'{access}','{resource}')")
def login(i):
 return req(i,'/admin/logon',dict(username=f'demo{i}@example.invalid',password=pw))
def state():return sql('select state from users where user_id=2')
for i in [2,4]:
 login(i)
 assert 'Location:' in req(i,'/admin/missing/new')[0]
print('PASS pending and disabled denied')
login(3)
h,b=req(3,'/admin/user/approve/2')
assert state()=='pending' and 'Location:' not in h
print('PASS operator cannot approve')
login(1)
req(1,'/admin/user/approve/2')
assert state()=='active'
login(2)
assert len((app/'outbox').read_text().splitlines())==1
print('PASS manual approval')
for i in (2,3):
 h,b=req(i,'/admin/missing/new',dict(m_type='exercise',m_name='Øvelse'+str(i),mb_mobile_country='NO',mb_mobile='1000000'+str(i),op_ref='' if i==2 else 'S'+str(i),m_mobile_country='NO',m_mobile='1100000'+str(i),m_locale='en_US',sms_text='Test %LINK%'))
 assert 'missing/'+str(i-1) in h,h
assert sql('SELECT COUNT(*) FROM operations WHERE op_comments=\'\'')=='2'
assert sql("SELECT COUNT(*) FROM operations WHERE (op_id=1 AND op_ref='') OR (op_id=2 AND op_ref='S3')")=='2'
assert sql("SELECT COUNT(*) FROM missing WHERE sms_error='' AND sms_provider<>'' AND sms_provider_ref=CONCAT('mock-',missing_mobile)")=='2'
print('PASS two open cases with empty and supplied references, mock provider and no SMS error')
from concurrent.futures import ThreadPoolExecutor
def msgs():return [json.loads(x) for x in (app/'outbox').read_text().splitlines()]
assert len(msgs())==3
assert sql("select group_concat(user_id order by op_id) from operations where op_closed is null")=='2,3'
links=[row[1].split('/l/')[-1] for row in msgs()[1:]]
assert links==['NLN','NLa']
def openlink(token):
 assert 'href="/a/'+token+'"' in req(token,'/l/'+token)[1]
for token in links:openlink(token)
print('PASS stable links',links)
close=dict(m_sex='Test',m_age='30')
req(3,'/admin/operation/close/1',close)
assert sql('select count(*) from operations where op_closed is null')=='2'
print('PASS second operator cannot close first case')
def pos(i,stamp=1700000000):
 path=f'/r/{links[i]}/{60+i}.25/{5+i}.5/7/4/{stamp}000'
 body=req('pos'+str(i),path)[1]
 assert 'Your location is received' in body
 if v=='84':
  assert not re.search(r'(?i)string\(\d+\)|UPDATE\s+`missing`|last_error_code',body), 'Unexpected database output in mobile response'
with ThreadPoolExecutor(2) as pool:list(pool.map(pos,[0,1]))
assert sql('select missing_id,lat,lon from positions order by missing_id')=='1\t60.25\t5.5\n2\t61.25\t6.5'
print('PASS parallel reports and separate positions')
pos(0)
pos(0,1699999940)
repeated=sql("select count(*) from positions where missing_id=1 and unix_timestamp(timestamp_device)=1700000000")
assert sql("select count(*) from positions where missing_id=1 and unix_timestamp(timestamp_device)=1699999940")=="1"
print("OBS rows after same report twice", repeated,"delayed report stored once")
position_query = 'SELECT missing_id,lat,lon,acc,alt,unix_timestamp(timestamp_device) FROM positions ORDER BY missing_id,timestamp_device'
position_snapshot = sql(position_query)
assert sql('SELECT count(*) FROM positions WHERE acc=7 AND alt=4 AND unix_timestamp(timestamp_device) IN (1700000000,1699999940)')=='4'
def receipt(i):
 to=str(11000002+i)
 req('cb','/sms/callback/'+str(i+2),dict(messageId='mock-'+to,msisdn='47'+to,status='delivered'))
 return sql('select unix_timestamp(sms_delivery) from missing where missing_id='+str(i+1))
first=receipt(1)
assert first!='NULL' and sql('select sms_delivery from missing where missing_id=1')=='NULL'
time.sleep(1.1)
assert receipt(0)!='NULL'
print('PASS delayed receipts for distinct cases')
changed=receipt(1)!=first
print("OBS duplicate receipt changes delivery time",changed)
if v=='84':
 before=sql('select missing_name,missing_mobile_country,missing_mobile from missing order by missing_id')
 sql("CREATE TRIGGER reject_close BEFORE UPDATE ON operations FOR EACH ROW SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT='Synthetic failure'")
 try:
  _,failure=req(links[1],'/a/'+links[1])
  assert 'Failed to abort' in failure
 finally:
  sql('DROP TRIGGER reject_close')
 assert sql('select count(*) from operations where op_closed is null')=='2'
 assert before==sql('select missing_name,missing_mobile_country,missing_mobile from missing order by missing_id')
 print('PASS failed close rolls back contact clearing')
assert sum('/l/' in m[1] for m in msgs())==2
print('PASS exactly two tracking SMS. Total mock messages',len(msgs()))
assert len(msgs())==5
assert {str(x[0]) for x in msgs()[3:]}=={'10000002','10000003'}
print('PASS exactly one approval and one operator notice per case')
Path(v+'.json').write_text(json.dumps(dict(links=links,repeated=repeated,changed=changed,notifications=sorted(msgs()[3:]))))

assert sql("select missing_mobile from missing where missing_id=2")=='11000003'
_,body=req(links[1],'/a/'+links[1])
assert sql('select group_concat(op_closed is null order by op_id) from operations')=='1,0'
assert sql('select missing_mobile from missing where missing_id=1')=='11000002'
openlink(links[0])
print('PASS mobile abort leaves other case active')
h,b=req(2,'/admin/operation/close/1',close)
assert sql('select count(*) from operations where op_closed is null')=='0',h
assert sql('select count(*) from missing where missing_id=1 and missing_mobile=""')=='1'
print('PASS operator close clears mobile')
if v=='84':
 assert 'Øvelse3' not in body and '11000003' not in body
 assert sql("select count(*) from missing where missing_id=2 and missing_mobile='' and missing_name='' and missing_mobile_country=''")=='1'
 snapshot=sql('select op_closed,op_name from operations order by op_id')
 req(links[1],'/a/'+links[1])
 req(links[0],'/a/'+links[0])
 assert snapshot==sql('select op_closed,op_name from operations order by op_id')
 print('PASS mobile abort clears contact fields and preserves prior closures')
else:
 assert sql("select missing_mobile from missing where missing_id=2")=='11000003'
assert len(msgs())==5
print('OBS log categories with fixture numbers',sql("SELECT name,count(*) FROM logs WHERE CONCAT_WS(' ',message,context) REGEXP '1100000[23]|1000000[23]' GROUP BY name"))
if v=='84':
 assert sql("SELECT COUNT(*) FROM logs WHERE name='trace' AND message LIKE 'Location request %'")=='4'
 assert sql("SELECT COUNT(*) FROM logs WHERE name='sms' AND message LIKE 'SMS delivered for missing %'")=='3'
 assert sql("SELECT COUNT(*) FROM logs WHERE CONCAT_WS(' ',message,context) REGEXP '1100000[23]|1000000[23]|/l/(NLN|NLa)'")=='0'
 print('PASS fixture numbers and tracking URLs absent from log messages and context')

assert sql(position_query)==position_snapshot
if v=='84':
 for category in ('trace','location'):
  assert sql(f"""SELECT count(*) FROM logs WHERE name='{category}'
    AND message REGEXP '^Missing [12] reported a position with 7 m accuracy[.]$'
    AND COALESCE(context,'')=''""")=='4'
 assert sql("SELECT count(*) FROM logs WHERE CONCAT_WS(' ',message,context) REGEXP '6[01][.]25|[56][.]5([^0-9]|$)'")=='0'
 print('PASS position events omit coordinates and retain accuracy in both logs')
print('PASS position data preserved after abort and operator close')

for token in links:
 h,b=req('new-device','/l/'+token)
 print('Reopened trace offers tracking:', 'href="/a/'+token+'"' in b)
 if v=='84':
  assert '410 Gone' in h and 'closed' in b.lower() and '<script' not in b
  before=sql('select count(*) from positions')
  for path in ['/r/'+token+'/1/2/3/4/1700010000000','/e/'+token+'/2/synthetic']:
   h,b=req('old-device',path)
   assert '410 Gone' in h and 'closed' in b.lower()
  assert sql('select count(*) from positions')==before
  assert len(msgs())==5

if v=='84':
 h,b=req(2,'/admin/setup/2',query=dict(name='general'))
 assert 'property-editor' in b, (h[:80],len(b))
 def save_setting(value):
  return req(2,'/admin/property/put/2',dict(pk='system.page.size',name='name',value=value,response='json'))
 h,b=save_setting('32')
 assert json.loads(b)==dict(value='32',text='32')
 h,b=save_setting('invalid')
 assert 'Status: 400' in h
 assert 'data-value="32"' in json.loads(req(2,'/admin/setup/2',query=dict(name='general'))[1])['html']
 print('PASS setting saved, rejected invalid value and preserved state')
 for key,raw,expected in [
     ('map.default.base','terrain','terrain'),
     ('trace.details',['trace.reference','trace.details.location'],'trace.reference,trace.details.location')]:
  h,b=req(2,'/admin/property/put/2',{'pk':key,'value[]' if isinstance(raw,list) else 'value':raw,'response':'json'})
  assert json.loads(b)['value']==expected,(key,h[:50],b[:100])
 h,b=req(2,'/admin/property/put/2',dict(pk='system.page.size',value='25'))
 assert not b.strip() and '400' not in h
 print('PASS select, checklist and legacy empty response')
