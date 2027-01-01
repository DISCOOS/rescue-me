import http.client, os
for file in ["css/admin.css","css/index.css","js/map.js","js/admin.js","js/index.js"]:
    c=http.client.HTTPConnection("127.0.0.1",int(os.environ["PORT"]),timeout=15)
    c.request("GET","/"+file)
    r=c.getresponse()
    data=r.read()
    c.close()
    print(file,r.status,len(data),r.getheader("Content-Type"))
    assert r.status==200 and len(data)>500
    assert ("javascript" if file.endswith(".js") else "text/css") in r.getheader("Content-Type")
    assert not any(x in data for x in [b"Fatal error:",b"Deprecated:",b"http://www.google.com/intl/en_us/mapfiles/"])
    if file=="js/map.js": assert b"https://www.google.com/intl/en_us/mapfiles/" in data

import json
for name in ('stats', 'trends', 'ranks'):
    c = http.client.HTTPConnection('127.0.0.1', int(os.environ['PORT']), timeout=15)
    c.request('GET', '/'+name+'.php?type=exercise&days=90&user_id=0')
    response = c.getresponse()
    body = response.read()
    c.close()
    if response.status != 200 or 'exercise' not in json.loads(body):
        raise RuntimeError('Dashboard smoke check failed for '+name)
    print('PASS dashboard',name)
