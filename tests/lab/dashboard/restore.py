"""Restore an isolated synthetic MySQL 8.4 dashboard into a second instance."""
from encrypted import encrypted_export
from pathlib import Path
import os
import re
import shutil
import subprocess
import tempfile
import time


def restore(db, directory, source_port, sql, server, get, install, entries):
    home = Path.cwd()
    lab = Path(__file__).resolve().parents[1]
    launcher = lab.parents[1]/'infra/test/local/db'
    work = Path(tempfile.mkdtemp(dir='/workspace', prefix='dashboard-dr-'))
    use = f'USE {db};'
    schema = (lab.parents[1]/'src/db/rescueme.sql').read_text()
    tables = re.findall(r'CREATE TABLE IF NOT EXISTS `(\w+)`', schema)
    if len(tables) != 10 or sql('84','SELECT @@datadir') != str(home/'data84')+'/':
        raise RuntimeError('Unexpected source')
    def dump_command():
        return [
            '/workspace/dbtest/usr/bin/mariadb-dump','--no-defaults','--skip-ssl',
            '--socket='+str(Path.cwd()/'84.sock'),'-uroot','--compact','--single-transaction',
            '--skip-triggers','--skip-add-locks','--skip-disable-keys','--no-create-info',
            '--complete-insert','--order-by-primary','--hex-blob',db,*tables]

    def snapshot(port):
        return [get(port,f'/{name}.php?type=exercise&days=90&user_id={user}')
                for user in (0,7,8) for name in ('stats','trends','ranks')]

    expected = snapshot(source_port)
    backup = encrypted_export(dump_command())
    from pitr import capture
    replay = capture(sql, schema, lab)
    start = time.monotonic()
    with (work/'server.log').open('w') as log:
        subprocess.run(['bash',launcher,'--initialize-insecure'],cwd=work,stderr=log,check=True,timeout=60)
        proc = subprocess.Popen(['bash',launcher],cwd=work,stderr=log)
        try:
            os.chdir(work)
            for _ in range(300):
                if proc.poll() is not None:
                    raise RuntimeError('MySQL stopped')
                if Path('84.sock').is_socket():
                    try:
                        if sql('84','SELECT @@datadir') == str(work/'data84')+'/':
                            break
                    except subprocess.CalledProcessError:
                        pass
                time.sleep(.1)
            else:
                raise TimeoutError('MySQL startup')
            replay()
            sql('84',f'CREATE DATABASE {db} CHARACTER SET utf8;'+use+'\n'+schema)
            sql('84',use+'\n'+backup.decode())
            if subprocess.check_output(dump_command(),timeout=30) != backup:
                raise RuntimeError('Restored application rows differ')
            if not install(db):
                raise RuntimeError('Expected fresh dashboard')
            client = 'reader'+db[-10:]
            scope = db.replace('_',r'\_')
            sql('84',f'CREATE USER {client}@localhost; GRANT SELECT ON `{scope}`.* TO {client}@localhost;')
            for entry in entries:
                sql('84',f'GRANT EXECUTE ON PROCEDURE {db}.{entry} TO {client}@localhost')
            shutil.copytree(home/directory,work/directory)
            with server('84',directory) as port:
                if snapshot(port) != expected:
                    raise RuntimeError('Restored HTTP responses differ')
                print('PASS ten base tables and nine restored HTTP responses',round(time.monotonic()-start,2),'s')
                sql('84',use+"""UPDATE missing SET missing_answered=NOW() WHERE missing_id=43;
                    INSERT INTO positions(missing_id,lat,lon,acc,alt,user_agent)
                    VALUES(43,60,5,7,4,'late');""")
                current = snapshot(port)
                if int(current[0]['exercise']['counts']['located']) != 3 or current[2]['exercise']['best'] != 7:
                    raise RuntimeError('Restored dashboard failed to refresh')
                print('PASS late position changed restored ranking')
        finally:
            os.chdir(home)
            if proc.poll() is None:
                proc.terminate()
            proc.wait(timeout=30)
    if snapshot(source_port) != expected:
        raise RuntimeError('Source dashboard changed')
    print('PASS independent source dashboard')
