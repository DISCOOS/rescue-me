from contextlib import contextmanager
"""Synthetic drill only. Use independent keyrings and a local storage stand-in."""
import gzip
import hashlib
import os
from pathlib import Path
import subprocess as sp
import tempfile


@contextmanager
def drill_keys():
    with tempfile.TemporaryDirectory() as recovery, tempfile.TemporaryDirectory() as writer:
        def gpg(home,*args,data=None):
            return sp.check_output(['gpg','--homedir',home,'--batch',*args],
                                   input=data,timeout=30)
        try:
            gpg(recovery,'--pinentry-mode','loopback','--passphrase','',
                '--quick-gen-key','drill@example.invalid','rsa2048','encr','1d')
            fingerprint = next(line.split(':')[9] for line in
                               gpg(recovery,'--with-colons','--list-keys').decode().splitlines()
                               if line.startswith('fpr:'))
            gpg(writer,'--import',data=gpg(recovery,'--export',fingerprint))
            yield gpg, recovery, writer, fingerprint
        finally:
            for home in (writer,recovery):
                sp.run(['gpgconf','--homedir',home,'--kill','gpg-agent'],check=True)


def encrypted_export(command):
    archive = Path(__file__).resolve().parents[1]/'dr/archive.sh'
    destination = Path(tempfile.mkdtemp(prefix='archive-',dir='/workspace'))
    with drill_keys() as (gpg, recovery, writer, fingerprint):
        env = dict(os.environ,DEST=str(destination),GNUPGHOME=writer,RECIPIENT=fingerprint)
        env.pop('DRILL',None)
        def run(args):
            return sp.run(['bash',archive,*args],env=env,timeout=60).returncode
        if not run(['true']):
            raise RuntimeError('Accepted unmounted storage')
        env['DRILL'] = '1'
        if not run(['false']) or list(destination.glob('20*')):
            raise RuntimeError('Published failed export')
        if run(command):
            raise RuntimeError('Archive failed')
        folder, = destination.glob('20*')
        digest = (folder/'SHA256SUMS').read_text().split()[0]
        def recover(content):
            if hashlib.sha256(content).hexdigest() != digest:
                raise ValueError('Checksum mismatch')
            return gzip.decompress(gpg(recovery,'--decrypt',data=content))
        payload = (folder/'db.gpg').read_bytes()
        try:
            recover(payload[:-1])
        except ValueError:
            print('PASS missing mount, failed export and damaged archive rejected')
        else:
            raise RuntimeError('Accepted truncated backup')
        return recover(payload)
