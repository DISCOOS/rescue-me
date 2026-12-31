"""Verify strict rejection in a connection-local table before testing defaults."""
import subprocess

def check(client):
    query = """
    CREATE TEMPORARY TABLE probe LIKE missing;
    ALTER TABLE probe ALTER sms_provider DROP DEFAULT,
        ALTER sms_error DROP DEFAULT, ALTER sms_provider_ref DROP DEFAULT;
    INSERT INTO probe(missing_name,missing_mobile_country,missing_mobile,
        missing_locale,missing_reported,op_id,sms_text)
        VALUES('demo','NO','0','en_US',NOW(),1,'test');
    """
    result = subprocess.run(client + ['-e',query], capture_output=True, text=True, timeout=10)
    if not result.returncode or 'ERROR 1364' not in result.stderr or 'sms_provider' not in result.stderr:
        raise RuntimeError('Expected missing SMS default rejection')
    print('PASS strict mode rejects missing SMS default')
