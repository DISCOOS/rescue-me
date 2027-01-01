"""Compare the staged endpoint copies over loopback with real query strings."""
from contextlib import ExitStack, contextmanager
from http.client import HTTPConnection
import json
from pathlib import Path
import socket
import subprocess
import time

@contextmanager
def server(version, directory):
    root = Path.cwd()
    with socket.socket() as probe:
        probe.bind(('127.0.0.1', 0))
        port = probe.getsockname()[1]
    cmd = ['/workspace/runtime/php', '-d', 'display_errors=0', '-d', 'log_errors=1', '-d', 'error_reporting=-1',
           '-d', 'date.timezone=UTC', '-d', 'mysqli.default_socket='+str(root/(version+'.sock')),
           '-S', f'127.0.0.1:{port}']
    with open(root/(version+'.http.log'), 'a') as log:
        proc = subprocess.Popen(cmd, cwd=directory, stderr=log)
        try:
            for _ in range(100):
                if proc.poll() is not None:
                    raise RuntimeError('HTTP server stopped')
                try:
                    socket.create_connection(('127.0.0.1',port), timeout=1).close()
                    break
                except OSError:
                    time.sleep(.02)
            else:
                raise TimeoutError('HTTP server startup')
            yield port
        finally:
            proc.terminate()
            proc.wait(timeout=5)

def get(port,path):
    client = HTTPConnection('127.0.0.1',port,timeout=15)
    try:
        client.request('GET',path)
        response=client.getresponse()
        if response.status!=200 or response.headers.get_content_type()!='application/json':
            raise RuntimeError((path,response.status,response.getheader('Content-Type'),response.read(100)))
        data=json.loads(response.read())
        if 'status' in data:
            data['status'].pop('timestamp')
        return data
    finally:
        client.close()

def sql(v, statement):
    return subprocess.check_output(['bash',lab/'sql',v], input=statement, text=True, timeout=30).strip()

if __name__ == '__main__':
    import secrets, sys
    sys.path.insert(0,str(Path(__file__).resolve().parents[3]/"infra/test/local"))
    from dashboard import install, entries
    lab = Path(__file__).resolve().parents[1]
    src = lab.parents[1]/'src'
    db = 'dashboard_' + secrets.token_hex(5)
    ddl = (src/'db/migrations/create_trend_procs.sql').read_text()
    use = f'USE {db};\n'
    with ExitStack() as stack:
        ports = []
        for v in ['55','84']:
            if sql(v,'SELECT @@datadir') != str(Path.cwd()/('data'+v))+'/':
                raise RuntimeError('Unexpected server')
            if v=='84' and 'ONLY_FULL_GROUP_BY' not in sql(v,'SELECT @@sql_mode'):
                raise RuntimeError('Strict grouping required')
            sql(v, f'CREATE DATABASE {db} CHARACTER SET utf8;'+use+(src/'db/rescueme.sql').read_text())
            if v == '55':
                sql(v,use+ddl)
            elif not install(db):
                raise RuntimeError('Expected fresh installation')
            sql(v, use+(lab/'migration/seed.sql').read_text())
            directory = Path(db+v)
            directory.mkdir(mode=0o700)
            config = Path(__file__).with_name('config.php').read_text()
            if v == '84':
                client = 'reader' + db[-10:]
                sql(v,f"CREATE USER {client}@localhost; GRANT SELECT ON `{db.replace('_',chr(92)+'_')}`.* TO {client}@localhost;")
                for entry in entries:
                    sql(v,f'GRANT EXECUTE ON PROCEDURE {db}.{entry} TO {client}@localhost')
                config = config.replace("DB_USERNAME='root'",f"DB_USERNAME='{client}'")
            (directory/'config.php').write_text(config.replace('synthetic',db).replace('COMMON_PATH',str(src/'inc/common.inc.php')))
            for name in ('stats.php','trends.php','ranks.php'):
                body = (src/name).read_bytes()
                if v=="55":
                    body = body.replace(b"ui_stats84_get",b"stats_get").replace(b"ui_stats_get",b"stats_get").replace(b"ui_trend_get",b"trend_get")
                (directory/name).write_bytes(body)
            ports.append(stack.enter_context(server(v,directory)))
        def position(case):
            return ("INSERT INTO positions(missing_id,lat,lon,acc,alt,user_agent,timestamp) "
                    f"VALUES({case},60,5,7,4,'fixture',(SELECT missing_answered FROM missing WHERE missing_id={case}))")
        phases = [
            ('opened', 'UPDATE missing SET sms_sent=NOW() WHERE missing_id=42', (1,0,0)),
            ('answered', 'UPDATE missing SET missing_answered=NOW() WHERE missing_id=42', (0,1,0)),
            ('located', position(42), (0,0,1)),
            ('duplicate', position(42), (0,0,1)),
            ('receipt', 'UPDATE missing SET sms_delivery=NOW() WHERE missing_id=42', (0,0,1)),
            ('closed', 'UPDATE operations SET op_closed=NOW() WHERE op_id=21', (0,0,1)),
        ]
        for phase, change, expected in phases:
            for v in ['55','84']:
                if sql(v,use+change+'; SELECT ROW_COUNT()') != '1':
                    raise RuntimeError((v,phase))
            for days,user in [(90,0),(7,7)]:
                for name in ('stats','trends','ranks'):
                    path = f'/{name}.php?type=exercise&days={days}&user_id={user}'
                    a,b = [get(port,path) for port in ports]
                    if a != b or 'exercise' not in a:
                        raise RuntimeError((phase,path,str(a)[:180],str(b)[:180]))
                    if name=='stats':
                        counts = a['exercise']['counts']
                        keys = ('no_response','no_location','located','total','attainable')
                        actual = tuple(int(counts[k]) for k in keys)
                        if actual != expected + (1,1-expected[0]):
                            raise RuntimeError((phase,path,actual))
            print('PASS',phase,'six HTTP pairs')

        # Two additional open cases on the same day, one per operator.
        extra = """
        INSERT INTO users(user_id,name,email,mobile_country,mobile,state)
        VALUES(8,'Second','second@example.invalid','NO','00000002','active');
        INSERT INTO operations(op_id,user_id,op_type,op_name,alert_mobile_country,alert_mobile,op_ref,op_comments)
        VALUES(22,7,'exercise','A','NO','00000001','A',''),
              (23,8,'exercise','B','NO','00000002','B','');
        INSERT INTO missing(missing_id,op_id,missing_name,missing_mobile_country,missing_mobile,missing_locale,sms_text,missing_answered)
        VALUES(43,22,'A','NO','00000003','en_US','A',NULL),
              (44,23,'B','NO','00000004','en_US','B',NOW());
        """
        for located, mutation in enumerate((extra, position(44))):
            for v in ('55','84'):
                sql(v,use+mutation)
            for user in (0,7,8):
                expected = {0:(1,1-located,1+located,3,2),
                            7:(1,0,1,2,1), 8:(0,1-located,located,1,1)}[user]
                for name in ('stats','trends','ranks'):
                    path = f'/{name}.php?type=exercise&days=90&user_id={user}'
                    a,b = [get(port,path) for port in ports]
                    if a != b:
                        raise RuntimeError(('response mismatch',path))
                    result = a['exercise']
                    if name == 'ranks':
                        # The ranking is global even for operator-specific requests.
                        users = result['users']
                        if result['best'] != 7+located or result['count'] != 2:
                            raise RuntimeError(('ranking leader',path))
                        if set(users) != {'7','8',''} or int(users['']['total']) != 0:
                            raise RuntimeError(('legacy empty group',path))
                        for key, target in [('7',(1+located,2,1,0.5)), ('8',(2-located,1,located,located))]:
                            row = users[key]
                            actual = (row['rank'],int(row['total']),int(row['located']),row['success'])
                            if actual != target:
                                raise RuntimeError((path,key,actual,target))
                        continue
                    counts = result['counts']
                    values = tuple(int(counts[k] if name=='stats' else counts[k][-1]['daily']) for k in keys)
                    if values != expected:
                        raise RuntimeError((path,values,expected))
            print('PASS two operators, nine HTTP pairs, leader',7+located)
        from restore import restore
        restore(db, directory, ports[1], sql, server, get, install, entries)
        if install(db):
            raise RuntimeError('Unexpected reinstall')
        print('PASS unchanged dashboard inventory')
        sql('84',use+"ALTER PROCEDURE ui_stats_get COMMENT 'drift' SQL SECURITY INVOKER")
        try:
            install(db)
        except RuntimeError as error:
            if 'Routine drift' not in str(error):
                raise
            print('PASS refused changed routine')
        else:
            raise RuntimeError('Undetected routine drift')
