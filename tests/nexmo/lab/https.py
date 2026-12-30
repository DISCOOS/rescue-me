import time, base64, http.server, json, os, pathlib, ssl, subprocess, tempfile, threading, urllib.parse
root=pathlib.Path(__file__).resolve().parent
if not __debug__: raise RuntimeError("Assertions required")
seen=[]
class Handler(http.server.BaseHTTPRequestHandler):
    def log_message(self,*args): pass
    def do_GET(self):
        print(self.connection.version(),self.connection.cipher()[0],flush=True)
        raw=self.rfile.read(int(self.headers.get('Content-Length',0)))
        seen.append((self.command,self.path,self.headers.get('Authorization'),self.headers.get_content_type(),urllib.parse.parse_qs(raw.decode())))
        i=len(seen)
        if i==6:
            time.sleep(16)
            return
        data={'value':0} if i<=2 else {'message-count':'2','messages':[{'status':'0','message-id':'ref-1'},{'status':'1' if i==4 else '0','message-id':'ref-2'}]}
        self.send_response(401 if i==2 else 200)
        self.send_header("Content-Length",str(len(json.dumps(data).encode())))
        self.end_headers()
        self.wfile.write(json.dumps(data).encode())
    do_POST=do_GET
with tempfile.TemporaryDirectory() as tmp:
    pathlib.Path(tmp,'empty').mkdir()
    for name in ['good','other']:
        ip='127.0.0.1' if name=='good' else '127.0.0.2'
        subprocess.run(['openssl','req','-x509','-newkey','rsa:2048','-nodes','-days','1','-subj','/CN='+ip,'-addext','subjectAltName=IP:'+ip,'-keyout',name+'.key','-out',name+'.pem'],cwd=tmp,stderr=subprocess.PIPE,check=True)
    archive=pathlib.Path(os.environ['LEGACY_CA']).read_bytes()
    for name in ['other','good']:
        file=pathlib.Path(tmp,name+'.pem')
        pathlib.Path(tmp,name+'.bundle').write_bytes(archive+b'\n'+file.read_bytes())
    with http.server.HTTPServer(('127.0.0.1',0),Handler) as server:
        ctx=ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
        ctx.minimum_version=ssl.TLSVersion.TLSv1_2
        ctx.maximum_version=ssl.TLSVersion.TLSv1_2
        ctx.load_cert_chain(tmp+'/good.pem',tmp+'/good.key')
        server.socket=ctx.wrap_socket(server.socket,server_side=True)
        threading.Thread(target=server.serve_forever,daemon=True).start()
        for mode in ['untrusted','mismatch','trusted']:
            bad=mode!='trusted'
            name='other' if mode=='mismatch' else 'good'
            ctx.load_cert_chain(tmp+'/'+name+'.pem',tmp+'/'+name+'.key')
            env=dict(os.environ,MOCK_PORT=str(server.server_port),MOCK_CA=tmp+('/other.bundle' if bad else '/good.bundle'),BAD_CA=str(int(bad)),MODE=mode)
            subprocess.run([os.getenv('PHP','php'),root/'https.php'],env=env,check=True,timeout=40)
            if bad: assert not seen
        server.shutdown()
assert len(seen)==6
for i,(method,path,auth,mime,body) in enumerate(seen):
    assert auth=='Basic '+base64.b64encode(b'fake-key:fake-secret').decode()
    if i==5:
        assert (method,path)==('POST','/sms/json') and body['text']==['timeout']
    elif i<2:
        assert (method,path,body)==('GET','/account/get-balance',{})
    else:
        assert (method,path,mime)==('POST','/sms/json','application/x-www-form-urlencoded')
        assert body=={'from':['Demo'],'to':['4700000001' if i==4 else '4700000000'],'text':['Operator alert' if i==4 else 'Ø + & ? https://example.invalid/l/demo'],'type':['unicode'],'status-report-req':['true']}
print('OK HTTPS: 2 balance GET, 2 location POST, 1 operator POST, 1 timed out POST')
