"""Count only by default. Rehearse only on a disposable lab socket."""
from pathlib import Path
import subprocess
import sys

lab = Path(__file__).resolve().parents[1]
version = sys.argv[1]
if version not in ('55', '84') or sys.argv[2:] not in ([], ['--rehearse']):
    raise SystemExit('Expected 55 or 84 and optionally --rehearse')


def sql(query, database=True):
    cmd = ['bash', lab/'sql', version] + (['rescueme'] if database else [])
    return subprocess.check_output(cmd, input=query, text=True).strip()


if sql('SELECT @@datadir', False) != str(Path.cwd()/('data'+version))+'/':
    raise SystemExit('Unexpected lab directory')
rules = Path(__file__).with_name('classify.sql').read_text()
counts = f'SELECT category, COUNT(*) FROM ({rules}) c GROUP BY category ORDER BY category'
print('Historical log inventory', version, flush=True)
print(sql(counts))
if len(sys.argv) == 2:
    sys.exit()

# Use a separate fixture table in this connection. Never update the original.
setup = """
CREATE TEMPORARY TABLE fixture_logs LIKE rescueme.logs;
INSERT INTO fixture_logs (name,level,message,context,user_id) VALUES
('sms','info','SMS sent to +4711000002. Reference is demo.', '{"message":"https://example.invalid/l/demo"}',1),
('sms','error','Failed to send message to 11000002','broken JSON',1),
('sms','info','SMS mock-11000002 is delivered',NULL,1),
('trace','info','Location request demo sent to missing 7 (11000002)','{"to":"11000002"}',1),
('trace','info','Missing 7 created.','{"missing_mobile":"11000002"}',1),
('trace','error','Failed to send second SMS to missing 7','11000002',1),
('system','info','Call +47 11 00 00 02',NULL,1),
('system','info','Reference 20261231',NULL,1),
('trace','info','Operation 7 closed',NULL,1);
"""
# Update a separate temporary projection, preserving the input for comparison.
rules = rules.replace("FROM logs", "FROM fixture_logs")
project = f"""
CREATE TEMPORARY TABLE plan AS {rules};
CREATE TEMPORARY TABLE projected LIKE fixture_logs;
INSERT INTO projected SELECT * FROM fixture_logs;
START TRANSACTION;
"""
update = """
UPDATE projected p JOIN plan c ON p.log_id=c.log_id
SET p.message=c.category,p.context=NULL
WHERE c.category IN ('Position reported','SMS accepted','SMS failed','SMS delivered','Location request sent','Trace saved','Trace notification failed');
SELECT ROW_COUNT();
"""
verify = """
SELECT COUNT(*) FROM projected WHERE log_id<=6 AND (context IS NOT NULL OR message REGEXP '11000002|/l/|demo');
SELECT COUNT(*) FROM projected p JOIN fixture_logs l USING(log_id)
 WHERE p.date=l.date AND p.user_id=l.user_id AND p.name=l.name AND p.level=l.level
 AND p.client_ip=l.client_ip AND (p.log_id<=6 OR (p.message=l.message AND p.context<=>l.context));
SELECT COUNT(*) FROM plan WHERE category='Review';
ROLLBACK;
SELECT COUNT(*) FROM projected p JOIN fixture_logs l USING(log_id)
 WHERE p.message=l.message AND p.context<=>l.context;
"""
if sql(setup+project+update+update+verify).splitlines() != ['6','0','0','9','2','9']:
    raise SystemExit('Unexpected redaction, repeat, review or rollback counts')
print('PASS 6 redacted, 2 flagged, 1 preserved, repeat and rollback verified')

# Project the synthetic CGI run as well, including the legacy send templates.
source = "CREATE TEMPORARY TABLE fixture_logs LIKE logs; INSERT INTO fixture_logs SELECT * FROM logs;"
check = """
SELECT COUNT(*) FROM projected WHERE CONCAT_WS(' ',message,context) REGEXP '1100000[23]|1000000[23]|/l/(NLN|NLa)';
SELECT COUNT(*) FROM projected p JOIN fixture_logs f USING(log_id)
 WHERE p.name IN ('location','trace') AND p.context IS NULL AND p.message='Position reported';
ROLLBACK;
"""
expected = '17' if version == '55' else '0'
if sql(source+project+update+check).splitlines() != [expected, '0', '8' if version == '55' else '0']:
    raise SystemExit('Unexpected CGI redaction or location counts')
print('PASS synthetic CGI projection, changed rows', expected)
