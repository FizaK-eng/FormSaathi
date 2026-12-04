import json, urllib.request, uuid
base='http://127.0.0.1:8765/api/'
s=uuid.uuid4().hex
def call(path,**kw):
    req=urllib.request.Request(base+path,data=json.dumps(dict(student=s,**kw)).encode(),headers={'Content-Type':'application/json'})
    return json.load(urllib.request.urlopen(req))
call('profile',profile={'name':'Test Student','university':'Test University','degree':'BS','documents':'transcript'})
a=call('draft',program='hec',intake='2026'); b=call('draft',program='mext-ug',intake='2027')
a['items'][0]['answer']='Corrected answer'; a['items'][0]['status']='reusable';call('save',draft=a)
state=call('state'); assert len(state['drafts'])==2
hec=next(d for d in state['drafts'] if d['program']=='hec'); assert hec['items'][0]['answer']=='Corrected answer' and hec['items'][0]['status']=='reusable'
assert next(d for d in state['drafts'] if d['program']=='mext-ug')['intake']=='2027'
print('PASS: profile, two drafts, corrected answer, reloaded both drafts')
