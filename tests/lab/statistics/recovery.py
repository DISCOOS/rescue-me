"""Exercise a real MySQL rollback in a fresh, disposable load fixture."""
import secrets
import subprocess
from pathlib import Path

schema = 'load_' + secrets.token_hex(4)
for phase in ('seed', 'drain', 'recovery'):
    subprocess.run(['/workspace/runtime/php', '-d', 'display_errors=stderr',
                    Path(__file__).with_name('load.php'), schema, phase],
                   check=True, timeout=60)
