"""Transaction-boundary recovery in the disposable two-server lab only."""
from pathlib import Path
import hashlib
import secrets
import subprocess

from encrypted import encrypted_export


def capture(sql, schema, lab):
    source = Path.cwd()
    if sql('84','SELECT @@datadir,@@skip_networking,@@binlog_format') != f'{source}/data84/\t1\tROW':
        raise RuntimeError('Expected isolated row-logging source')
    db = 'pitr_' + secrets.token_hex(6)
    use = f'USE {db};\n'
    setup = f'CREATE DATABASE {db} CHARACTER SET utf8;' + use + schema
    setup += '\n' + (lab/'migration/strict-defaults.sql').read_text()
    sql('84',setup)
    sql('84',use+(lab/'migration/seed.sql').read_text())
    sql('84',use+"UPDATE missing SET sms_sent=NOW(),sms_provider_ref='mock-42' WHERE missing_id=42")

    def coordinate():
        name, pos = sql('84','SHOW BINARY LOG STATUS').split('\t')[:2]
        return name, int(pos)

    first, start = coordinate()
    base = encrypted_export(['/workspace/dbtest/usr/bin/mariadb-dump','--no-defaults',
        '--skip-ssl','--socket='+str(source/'84.sock'),'-uroot','--compact',
        '--single-transaction','--skip-triggers','--no-create-info',db])
    if coordinate() != (first,start):
        raise RuntimeError('Backup requires a quiet synthetic source')
    sql('84',use+"""START TRANSACTION;
        UPDATE missing SET missing_answered=NOW() WHERE missing_id=42;
        INSERT INTO positions(missing_id,lat,lon,acc,alt,user_agent)
        VALUES(42,60.25,5.5,7,4,'fixture');
        COMMIT; FLUSH BINARY LOGS;""")
    sql('84',use+"UPDATE missing SET sms_delivery=NOW() WHERE sms_provider_ref='mock-42'")
    last, stop = coordinate()
    state = use+"""SELECT m.missing_id,m.op_id,o.op_ref,m.missing_name,m.sms_provider_ref,
        m.missing_answered,m.sms_delivery,p.pos_id,p.lat,p.lon,p.acc,p.timestamp
        FROM missing m JOIN operations o USING(op_id) JOIN positions p USING(missing_id)
        WHERE m.missing_id=42 AND o.op_closed IS NULL"""
    expected = sql('84',state)
    if not expected or 'NULL' in expected or '\n' in expected:
        raise RuntimeError('Incomplete source state')
    sql('84',use+"UPDATE operations SET op_closed=NOW(), op_ref='WRONG' WHERE op_id=21")
    if sql('84',state) or coordinate()[1] <= stop:
        raise RuntimeError('Fault was not committed')
    sql('84','FLUSH BINARY LOGS')
    prefix, n = first.rsplit('.',1)
    if last != f'{prefix}.{int(n)+1:06d}':
        raise RuntimeError('Unexpected rotation')
    logs = [source/'data84'/first, source/'data84'/last]
    def fingerprint(paths):
        return [(p.name,hashlib.sha256(p.read_bytes()).digest()) for p in paths]
    manifest = fingerprint(logs)

    def decode(paths):
        if fingerprint(paths) != manifest:
            raise ValueError('Incomplete log chain')
        return subprocess.check_output(['/workspace/cutover/usr/bin/mysqlbinlog',
            '--no-defaults','--verify-binlog-checksum',f'--start-position={start}',
            f'--stop-position={stop}',*paths],timeout=30)

    damaged = source/db
    damaged.mkdir(mode=0o700)
    truncated = damaged/last
    truncated.write_bytes(logs[1].read_bytes()[:stop-1])
    for invalid in (logs[1:], [logs[0],truncated]):
        try:
            decode(invalid)
        except ValueError:
            continue
        raise RuntimeError('Accepted incomplete binlogs')
    print('PASS missing and truncated binlogs rejected before replay')
    from shipping import ship
    from tempfile import TemporaryDirectory
    with TemporaryDirectory() as recovered:
        events = decode(ship(logs, recovered))

    def replay():
        if Path.cwd() == source or sql('84','SELECT @@datadir') != f'{Path.cwd()}/data84/':
            raise RuntimeError('Expected separate recovery target')
        sql('84',setup)
        sql('84',use+base.decode())
        if sql('84',state) or sql('84',use+'SELECT sms_delivery IS NULL FROM missing WHERE missing_id=42') != '1':
            raise RuntimeError('Unexpected base state')
        subprocess.run(['bash',lab/'sql','84','--binary-mode'],input=events,check=True,timeout=30)
        if sql('84',state) != expected or sql('84',use+'SELECT COUNT(*) FROM positions') != '1':
            raise RuntimeError('Point-in-time mismatch')
        print('PASS two binlogs, one position, delayed receipt and original open case before fault')
    return replay
