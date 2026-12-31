"""Compare fresh repository schemas and strict synthetic imports in the socket lab."""
from pathlib import Path
import re
import secrets
import subprocess as sp

here = Path(__file__).resolve().parent
db = 'compare_' + secrets.token_hex(5)
schema = (here.parents[2] / 'src/db/rescueme.sql').read_text()
seed = (here / 'seed.sql').read_text()
seed += """
INSERT INTO positions(missing_id,lat,lon,acc,alt,timestamp_device,timestamp,user_agent)
VALUES(42,60,5,7,4,'2026-01-01 12:00:00','2026-01-01 12:00:02','fixture');
UPDATE operations SET op_opened='2026-01-01 11:57:00' WHERE op_id=21;
UPDATE missing SET missing_reported='2026-01-01 11:58:00',sms_sent='2026-01-01 11:59:00' WHERE missing_id=42;
"""

def sql(v, query):
    return sp.check_output(['bash', here.parent / 'sql', v], input=query,
                           text=True, timeout=30).splitlines()

for v in ('55', '84'):
    if sql(v, 'SELECT @@datadir') != [str(Path.cwd() / ('data'+v)) + '/']:
        raise RuntimeError('Unexpected lab directory')
    print(sql(v, 'SELECT VERSION(),@@sql_mode'))
if 'STRICT_TRANS_TABLES' not in sql('84', 'SELECT @@sql_mode')[0]:
    raise RuntimeError('Strict target required')
for v in ('55', '84'):
    sql(v, f'CREATE DATABASE {db} CHARACTER SET utf8; USE {db};\n' + schema)

def compare(query):
    def normalize(row):
        return re.sub(r'\b(tinyint|smallint|mediumint|int|bigint)\(\d+\)', r'\1',
                      row.replace('utf8mb3_', 'utf8_').replace('CURRENT_TIMESTAMP()', 'CURRENT_TIMESTAMP'))
    a,b = [set(map(normalize, sql(v, query))) for v in ('55','84')]
    print('Matched', len(a & b), 'source only', sorted(a-b), 'target only', sorted(b-a))
    return bool(a) and a == b

columns = compare(f"""SELECT table_name,column_name,ordinal_position,column_type,
is_nullable,column_default,collation_name FROM information_schema.columns WHERE table_schema='{db}'""")
indexes = compare(f"""SELECT table_name,index_name,non_unique,seq_in_index,column_name,sub_part,index_type
FROM information_schema.statistics WHERE table_schema='{db}'""")
sql('55', f'USE {db};\n' + seed)
dump = sp.check_output(['old/usr/bin/mysqldump','--no-defaults','--socket='+str(Path.cwd()/'55.sock'),
                        '-uroot','--compact','--skip-add-locks','--skip-disable-keys','--no-create-info',
                        '--skip-triggers','--single-transaction','--hex-blob',db], text=True, timeout=30)
rows = [line for line in dump.splitlines() if line.startswith('INSERT INTO ')]
if len(rows) != 5:
    raise RuntimeError('Unexpected seed dump')
sql('84', f'USE {db};\n' + '\n'.join(rows))
for table in ('users','operations','missing','modules','positions'):
    values = [sql(v, f'USE {db}; SELECT * FROM {table}') for v in ('55','84')]
    if len(values[0]) != 1 or values[0] != values[1]:
        raise RuntimeError(table)
print('PASS five synthetic rows under strict mode')
sql('84', f"USE {db}; UPDATE missing SET sms_delivery='2026-01-01 12:05:00' WHERE missing_id=42 AND sms_delivery IS NULL;")
if sql('84', f"USE {db}; SELECT COUNT(*) FROM missing JOIN positions USING(missing_id) WHERE missing_id=42 AND sms_sent<positions.timestamp AND positions.timestamp<sms_delivery") != ['1']:
    raise RuntimeError('Delayed receipt mismatch')
print('PASS synthetic SQL receipt after import')
if not (columns and indexes):
    raise SystemExit('Metadata mismatch')
