"""Synthetic PHP process restart under continuous position writes."""
from pathlib import Path
import secrets
import subprocess as sp
import time
from contextlib import ExitStack

cmd = ['/workspace/runtime/php', Path(__file__).with_name('load.php'),
       'load_' + secrets.token_hex(4)]
for phase in ('seed', 'drain'):
    sp.run(cmd + [phase], check=True, timeout=60)

depths = []
with ExitStack() as stack:
    def launch(*args):
        proc = stack.enter_context(sp.Popen(cmd + list(args), stdout=sp.PIPE, text=True))
        stack.callback(proc.kill)
        return proc

    writers = [launch(str(i), '0', 'slow') for i in range(4)]
    worker = launch('monitor')
    restarted = False
    caught = None
    backlog = 0
    for _ in range(2):
        for line in worker.stdout:
            depth, refreshed = map(int, line.split())
            depths.append(depth)
            if not restarted and refreshed:
                worker.terminate()
                break
            if restarted and caught is None and not backlog:
                if depth == 0:
                    raise RuntimeError("No backlog after interruption")
                backlog = depth
            if restarted and depth == 0 and caught is None:
                if not all(w.poll() is None for w in writers):
                    raise RuntimeError('No catch-up during writes')
                caught = time.monotonic()
        code = worker.wait(timeout=3)
        if restarted:
            if code or caught is None:
                raise RuntimeError('Replacement failed')
            break
        if code != -15:
            raise RuntimeError('Expected injected SIGTERM')
        time.sleep(1)
        restart = time.monotonic()
        worker = launch('monitor')
        restarted = True
    for w in writers:
        if w.wait(timeout=5) or len(w.stdout.readlines()) != 100:
            raise RuntimeError('Incomplete writer')
sp.run(cmd + ['audit'], check=True, timeout=30)
print('PASS restart, sampled peak pending events', max(depths),
      'first empty queue after restart (s)', round(caught-restart, 3))
