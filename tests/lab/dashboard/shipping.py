"""Closed log shipping drill with a local write-once publication step."""
import hashlib
import os
from pathlib import Path
import tempfile
from encrypted import drill_keys


def ship(logs, recovered):
    destination = Path(tempfile.mkdtemp(dir='/workspace', prefix='binlog-store-'))
    expected = {p.name: hashlib.sha256(p.read_bytes()).digest() for p in logs}
    alerts = []
    stale = False

    def monitor(now):
        # Simulated source clock. A partial upload never advances coverage.
        covered_until = 0
        for source, closed_at in zip(logs, (0, 360), strict=True):
            if not (destination/(source.name+'.gpg')).is_file():
                break
            covered_until = closed_at
        nonlocal stale
        overdue = now - covered_until >= 300
        if stale != overdue:
            alerts.append('stale' if overdue else 'recovered')
            stale = overdue

    with drill_keys() as (gpg, recovery, writer, fingerprint):
        def read(path):
            plain = gpg(recovery,'--decrypt',data=path.read_bytes())
            if hashlib.sha256(plain).digest() != expected[path.stem]:
                raise ValueError('Recovered log differs from closed source')
            return plain

        def sync(interrupt=False):
            published = 0
            for source in logs:
                target = destination/(source.name+'.gpg')
                if target.exists():
                    read(target)
                    continue
                payload = gpg(writer,'--no-auto-key-locate','--trust-model','always',
                              '--encrypt','-r',fingerprint,data=source.read_bytes())
                with tempfile.NamedTemporaryFile(dir=destination,delete=False,prefix='.partial-') as f:
                    f.write(payload)
                    f.flush()
                    os.fsync(f.fileno())
                if interrupt and published == 1:
                    raise ConnectionError('Simulated missed publication')
                os.link(f.name,target)
                read(target)
                published += 1
            return published

        try:
            sync(interrupt=True)
        except ConnectionError:
            if len(list(destination.glob('*.gpg'))) != 1:
                raise RuntimeError('Partial archive visible')
        else:
            raise RuntimeError('Interruption was not exercised')
        for tick in (0,299,300,360):
            monitor(tick)
        if alerts != ['stale'] or sync() != 1 or sync() != 0:
            raise RuntimeError('Alert or resume mismatch')
        monitor(361)
        if alerts != ['stale','recovered']:
            raise RuntimeError('Expected exactly one recovery')
        recovered = Path(recovered)
        for name in expected:
            (recovered/name).write_bytes(read(destination/(name+'.gpg')))
        print('PASS encrypted logs, interrupted publish, resume, no overwrite and mock alert transitions')
        return [recovered/name for name in expected]
