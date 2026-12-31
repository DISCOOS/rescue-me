from pathlib import Path
import json,subprocess as sp,shutil,time,statistics
R=Path(__file__).resolve().parent
src=R.parents[2]/'src'
if not __debug__: raise RuntimeError('Assertions required')
def sql(v,q):
 return sp.check_output(['bash',R.parent/'sql',v],input=q,text=True).strip()
for v in ['55','84']:
 assert sql(v,'SELECT @@datadir')==str(Path.cwd()/('data'+v))+'/'
 print(sql(v,'SELECT VERSION()'))
def setup(v):
 sql(v,'CREATE DATABASE synthetic; USE synthetic;'+(src/'db/rescueme.sql').read_text())
 ddl=(src/'db/migrations/create_trend_procs.sql').read_text() if v=='55' else (R/'daily.sql').read_text()
 sql(v,'USE synthetic;\nDELIMITER //\n'+ddl.replace('DELIMITER //','').rstrip().removesuffix('//')+'\n//\n')
 sql(v,"""USE synthetic; SET sql_mode='';
 INSERT INTO users(user_id,state,email) VALUES(1,'active','a@example.invalid'),(2,'active','b@example.invalid');
 INSERT INTO operations(op_id,user_id,op_type) VALUES(1,1,'trace'),(2,2,'trace'),(3,1,'test');
 INSERT INTO missing(missing_id,op_id,missing_reported,missing_answered) VALUES
 (1,1,CURDATE()-INTERVAL 5 DAY,NULL),(2,1,CURDATE()-INTERVAL 4 DAY,NOW()),
 (3,2,CURDATE(),NOW()),(4,2,CURDATE()-INTERVAL 90 DAY,NULL),(5,3,CURDATE(),NULL);
 INSERT INTO positions(missing_id,timestamp) VALUES(3,'2025-01-01 01:00:00'),(3,'2025-01-01 01:00:00');""")
sql84=lambda q:sql('84','USE synthetic; '+q)
def refresh():
 dates=sql84('SELECT DISTINCT d FROM pending_day ORDER BY d').splitlines()
 for day in dates:sql84(f"CALL refresh_day('{day}')")
 return dates
for v in ['55','84']:setup(v)
assert len(refresh())==4
for v in ['55','84']:
 d=Path(v)
 d.mkdir(exist_ok=True)
 for f in ['config.php','shared.php']:shutil.copy(R/f,d/f)
 for name in ['stats','trends','ranks']:
  s=(src/(name+'.php')).read_text()
  if v=='55':
   s=s.replace('ui_stats84_get','stats_get').replace('ui_stats_get','stats_get').replace('ui_trend_get','trend_get')
  else:
   start=s.index('        $op_type =' if name!='trends' else '        $params =')
   stop=s.index({'stats':'        // Calculate max','trends':'        // Post-processing','ranks':'        $max ='}[name],start)
   block={'stats':'[$counts] = shared($type,$days,$user_id); extract($counts);',
          'trends':'[, $series] = shared($type,$days,$user_id); extract($series);',
          'ranks':"[, , $rows] = shared($type,$days,0); $rs_total=$rows['total']; $rs_located=$rows['located'];"}[name]
   s=s[:start]+block+'\n'+s[stop:]
  (d/(name+'.php')).write_text(s)
def read(v,name,days,user):
 out=sp.check_output(['/workspace/runtime/php','-d','display_errors=stderr','-d','short_open_tag=1','-d','date.timezone=UTC','-d','mysqli.default_socket='+str(Path.cwd()/(v+'.sock')),name+'.php',f'type=trace&days={days}&user_id={user}'],cwd=v,text=True)
 try:data=json.loads(out)
 except ValueError:
  print(out[:450]);raise
 if 'status' in data:data['status'].pop('timestamp')
 return data
def compare():
 for name in ['stats','trends','ranks']:
  for days,user in [(90,0),(7,1),(7,2)]:
   a,b=[read(v,name,days,user) for v in ['55','84']]
   if a!=b:
    x,y=[json.dumps(o,sort_keys=True) for o in (a,b)]
    i=next((i for i,(l,r) in enumerate(zip(x,y)) if l!=r),0)
    raise AssertionError((name,days,user,x[max(0,i-60):i+70],y[max(0,i-60):i+70]))
 print('PASS nine JSON comparisons')
compare()
for v in ['55','84']:
 sql(v,"USE synthetic; SET sql_mode=''; INSERT INTO positions(missing_id,timestamp) VALUES(2,'2025-01-01 02:00:00');")
assert refresh()==[sql84('SELECT CURDATE()-INTERVAL 4 DAY')]
assert not refresh()
print('PASS late position refreshed only the original reporting day')
compare()
print(read('84','stats',90,0)['trace']['counts'])
assert read('84','stats',90,0)['trace']['counts']['located']=='2'
for v in ['55','84']:
 sql(v,"USE synthetic; UPDATE missing SET missing_answered=NOW() WHERE missing_id=1;")
assert len(refresh())==1
compare()
for v in ['55','84']:
 for name in ['trends','stats','ranks']:
  samples=[]
  for i in range(21):
   begin=time.perf_counter()
   read(v,name,90,0)
   if i:samples.append((time.perf_counter()-begin)*1000)
  print(v,name,'median ms',round(statistics.median(samples),2),'p95',round(sorted(samples)[18],2))
