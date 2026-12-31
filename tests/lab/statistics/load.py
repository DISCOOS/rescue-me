"""Run from the disposable lab directory after check.py."""
import concurrent.futures, secrets, subprocess, time
from pathlib import Path

for concurrent_refresh in (False, True):
    schema = 'load_' + secrets.token_hex(4)
    def run(mode, start=0):
        return subprocess.check_output(['/workspace/runtime/php','-d','display_errors=stderr',Path(__file__).with_suffix('.php'),
                                        schema, str(mode), str(start)],text=True,timeout=60)
    run('seed')
    run('drain')
    with concurrent.futures.ThreadPoolExecutor(5) as pool:
        start = time.time()+0.25
        jobs = [pool.submit(run, i, start) for i in range(4)]
        if concurrent_refresh:
            worker = pool.submit(run,'worker',start)
        samples = sorted(float(n) for job in jobs for n in job.result().splitlines())
        if concurrent_refresh:
            refreshes = worker.result()
            if int(refreshes.split()[1]) == 0:
                raise RuntimeError('Worker never ran')
            print(refreshes)
        if len(samples)!=400:
            raise RuntimeError('Missing timings')
        print('Concurrent refresh',concurrent_refresh,'insert ms p50/p95/max',samples[199],samples[379],samples[-1])
    print(run('verify'))
