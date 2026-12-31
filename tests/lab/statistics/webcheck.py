"""Compare the staged endpoint copies over loopback with real query strings."""
from contextlib import ExitStack, contextmanager
from http.client import HTTPConnection
import json
from pathlib import Path
import socket
import subprocess
import time

@contextmanager
def server(version):
    root = Path.cwd()
    with socket.socket() as probe:
        probe.bind(('127.0.0.1', 0))
        port = probe.getsockname()[1]
    cmd = ['/workspace/runtime/php', '-d', 'display_errors=0', '-d', 'log_errors=1', '-d', 'error_reporting=-1',
           '-d', 'date.timezone=UTC', '-d', 'mysqli.default_socket='+str(root/(version+'.sock')),
           '-S', f'127.0.0.1:{port}']
    with open(root/(version+'.http.log'), 'a') as log:
        proc = subprocess.Popen(cmd, cwd=root/version, stderr=log)
        try:
            for _ in range(100):
                if proc.poll() is not None:
                    raise RuntimeError('HTTP server stopped')
                try:
                    socket.create_connection(('127.0.0.1',port), timeout=1).close()
                    break
                except OSError:
                    time.sleep(.02)
            else:
                raise TimeoutError('HTTP server startup')
            yield port
        finally:
            proc.terminate()
            proc.wait(timeout=5)

def get(port,path):
    client = HTTPConnection('127.0.0.1',port,timeout=15)
    try:
        client.request('GET',path)
        response=client.getresponse()
        if response.status!=200 or response.headers.get_content_type()!='application/json':
            raise RuntimeError((path,response.status,response.getheader('Content-Type'),response.read(100)))
        data=json.loads(response.read())
        if 'status' in data:
            data['status'].pop('timestamp')
        return data
    finally:
        client.close()

def compare_http():
    with ExitStack() as stack:
        ports=[stack.enter_context(server(v)) for v in ('55','84')]
        n=0
        for endpoint in ('stats','trends','ranks'):
            for kind in ('trace','test','exercise','all'):
                for days,user in [(90,0),(7,1),(7,2),(7,999)]:
                    path=f'/{endpoint}.php?type={kind}&days={days}&user_id={user}'
                    a,b=[get(port,path) for port in ports]
                    if a!=b or not a or (kind!='all' and kind not in a):
                        raise AssertionError(path)
                    n+=1
        print('PASS HTTP JSON pairs', n)

if __name__=='__main__':
    compare_http()
