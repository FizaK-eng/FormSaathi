import json, os, sqlite3, uuid, re, html, urllib.request, urllib.parse, ipaddress, socket
from pathlib import Path
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from formsaathi import PROGRAMS
DB = Path.home()/'.formsaathi-web.sqlite3'

def db():
    c=sqlite3.connect(DB); c.row_factory=sqlite3.Row
    c.execute('CREATE TABLE IF NOT EXISTS students (id TEXT PRIMARY KEY, profile TEXT NOT NULL)')
    c.execute('CREATE TABLE IF NOT EXISTS web_drafts (student_id TEXT, program TEXT, intake TEXT, payload TEXT, PRIMARY KEY(student_id,program,intake))')
    return c

def practice(program, intake, profile):
    title, region, url, steps=PROGRAMS[program]
    req=[]
    if program=='hec':
        req=[('Application form','Interested applicants can receive the Scholarship Application Form from the Financial Aid Office (FAO) at the participating University/Institution.','form'),('Supporting documents','The Scholarship Form will be submitted along with supporting documents to the same Financial Aid office (at the university only) after completion.','documents'),('University admission','Students need to secure admission to any one of the approved disciplines at the participating Universities/Institutions as per their admission criteria.','university')]
    elif program=='mext-ug':
        req=[('Application materials','Guidelines, application form and other supporting documents can be downloaded directly from the link below.','form'),('Academic transcripts','Applicants who are attending, or have already graduated from, a university: academic transcripts from both the higher secondary school and the university.','transcripts')]
    else: req=[(s,s,'') for s in steps]
    return {'program':program,'title':title,'intake':intake,'source':url,'mode':'Practice checklist · no Gemini call','items':[{'id':str(i),'title':a,'passage':b,'status':('reusable' if k and profile.get(k) else 'missing'),'answer':profile.get(k,'') if k else ''} for i,(a,b,k) in enumerate(req)],'question':'Do you have the documents listed above? / Kya aap ke paas yeh documents hain?','instructions':''}

def load(student, program, intake):
    with db() as c:
        row=c.execute('SELECT payload FROM web_drafts WHERE student_id=? AND program=? AND intake=?',(student,program,intake)).fetchone()
        return json.loads(row['payload']) if row else None

def save(student,draft):
    with db() as c: c.execute('INSERT OR REPLACE INTO web_drafts VALUES (?,?,?,?)',(student,draft['program'],draft['intake'],json.dumps(draft,ensure_ascii=False)))

def public_url(url):
    u=urllib.parse.urlparse(url)
    if u.scheme not in ('http','https') or not u.hostname: raise ValueError('Enter a public http or https URL.')
    for x in socket.getaddrinfo(u.hostname,u.port or (443 if u.scheme=='https' else 80),type=socket.SOCK_STREAM):
        if not ipaddress.ip_address(x[4][0]).is_global: raise ValueError('Only public links are allowed.')
    return url

class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,*args,**kwargs): raise ValueError('Redirects are not supported. Paste the final public link.')

def fetch(url):
    req=urllib.request.Request(public_url(url),headers={'User-Agent':'FormSaathi/1.0'})
    with urllib.request.build_opener(NoRedirect).open(req,timeout=12) as r:
        raw=r.read(1000000); kind=r.headers.get_content_type()
    if kind=='application/pdf':
        from pypdf import PdfReader
        import io
        return '\n'.join((p.extract_text() or '') for p in PdfReader(io.BytesIO(raw)).pages)[:30000]
    text=raw.decode('utf-8','replace'); text=re.sub(r'<(script|style)\b[^>]*>.*?</\1>', ' ', text, flags=re.I|re.S)
    return html.unescape(re.sub(r'<[^>]+>',' ',text))[:30000]

def live_review(profile,draft,language):
    from google import genai
    from google.genai import types
    project=os.environ.get('GOOGLE_CLOUD_PROJECT')
    if not project: raise ValueError('Set GOOGLE_CLOUD_PROJECT and configure Application Default Credentials on the backend.')
    client=genai.Client(vertexai=True,project=project,location=os.environ.get('GOOGLE_CLOUD_LOCATION','global'))
    proposal = {}
    def read_saved_profile() -> dict:
        """Read this student's saved profile."""
        return profile
    def inspect_requirements() -> dict:
        """Read the official source text and source URL for this draft."""
        return {'source':draft['source'],'instructions':draft.get('instructions','')}
    def ask_focused_follow_up(question: str) -> dict:
        """Record one focused follow-up question for the student."""
        proposal['question'] = question
        return {'recorded': True}
    def save_revised_checklist(items: list[dict[str, str]]) -> dict:
        """Propose checklist items with title, exact source passage, status and answer."""
        proposal['items'] = items
        return {'recorded': True}
    prompt=('Use read_saved_profile and inspect_requirements, then use ask_focused_follow_up and save_revised_checklist. '
            'Review only requirements supported by the supplied instructions. Each checklist item must have title, passage, status and answer. '
            'Passage must be an exact short quotation from the supplied instructions; status must be reusable or missing. '
            'Ask one focused follow-up in '+language+'. Do not assume eligibility or invent requirements. '
            'If instructions are insufficient, save an empty list and ask for official text.')
    client.models.generate_content(model=os.environ.get('GEMINI_MODEL','gemini-2.5-flash'), contents=prompt,
        config=types.GenerateContentConfig(tools=[read_saved_profile,inspect_requirements,ask_focused_follow_up,save_revised_checklist],automatic_function_calling=types.AutomaticFunctionCallingConfig(maximum_remote_calls=12)))
    if 'items' not in proposal or 'question' not in proposal:
        raise ValueError('Gemini did not complete the review tools; no live checklist was saved. Try again.')
    source=draft.get('instructions',''); items=[]
    for i,item in enumerate(proposal['items']):
        passage=str(item.get('passage','')).strip()
        if passage and passage in source:
            items.append({'id':str(i),'title':str(item.get('title','Requirement')),'passage':passage,'status':item.get('status') if item.get('status') in ('missing','reusable') else 'missing','answer':str(item.get('answer',''))})
    draft.update(items=items,question=str(proposal['question']),mode='Live Gemini review · Vertex AI')
    return draft

class Handler(BaseHTTPRequestHandler):
    def send(self,code,obj,ctype='application/json; charset=utf-8'):
        body=(json.dumps(obj,ensure_ascii=False) if ctype.startswith('application/json') else obj).encode('utf-8'); self.send_response(code); self.send_header('Content-Type',ctype); self.send_header('Content-Length',str(len(body))); self.end_headers(); self.wfile.write(body)
    def do_GET(self):
        if self.path=='/': return self.send(200,Path('index.html').read_text(encoding='utf8'),'text/html; charset=utf-8')
        if self.path=='/style.css': return self.send(200,Path('style.css').read_text(encoding='utf8'),'text/css; charset=utf-8')
        if self.path=='/app.js': return self.send(200,Path('app.js').read_text(encoding='utf8'),'application/javascript; charset=utf-8')
        if self.path=='/api/programs': return self.send(200,{k:{'title':v[0],'region':v[1],'url':v[2]} for k,v in PROGRAMS.items()})
        self.send(404,{'error':'Not found'})
    def do_POST(self):
        try:
            size=int(self.headers.get('Content-Length','0'))
            if size>8000000: raise ValueError('Upload is too large (8 MB maximum).')
            data=json.loads(self.rfile.read(size) or b'{}'); action=self.path; student=data.get('student','')
            if not re.fullmatch(r'[a-f0-9]{32}',student): raise ValueError('Invalid local student ID')
            if action=='/api/profile':
                p=data['profile'];
                with db() as c: c.execute('INSERT OR REPLACE INTO students VALUES (?,?)',(student,json.dumps(p,ensure_ascii=False)))
                return self.send(200,{'ok':True})
            if action=='/api/state':
                with db() as c:
                    row=c.execute('SELECT profile FROM students WHERE id=?',(student,)).fetchone(); drafts=c.execute('SELECT payload FROM web_drafts WHERE student_id=? ORDER BY rowid DESC',(student,)).fetchall()
                return self.send(200,{'profile':json.loads(row['profile']) if row else {},'drafts':[json.loads(x['payload']) for x in drafts]})
            if action=='/api/draft':
                program=data['program']; intake=data['intake'].strip()
                if program not in PROGRAMS or not intake: raise ValueError('Choose a scholarship and intake.')
                with db() as c: row=c.execute('SELECT profile FROM students WHERE id=?',(student,)).fetchone()
                if not row: raise ValueError('Save your profile first.')
                draft=load(student,program,intake) or practice(program,intake,json.loads(row['profile'])); save(student,draft); return self.send(200,draft)
            if action=='/api/save':
                draft=data['draft']; old=load(student,draft['program'],draft['intake'])
                if not old: raise ValueError('Draft not found.')
                save(student,draft); return self.send(200,draft)
            if action=='/api/fetch': return self.send(200,{'text':fetch(data['url'])})
            if action=='/api/pdf':
                import base64, io
                from pypdf import PdfReader
                raw=base64.b64decode(data['base64'],validate=True)
                if len(raw)>5000000: raise ValueError('PDF is too large (5 MB maximum).')
                return self.send(200,{'text':'\n'.join((p.extract_text() or '') for p in PdfReader(io.BytesIO(raw)).pages)[:30000]})
            if action=='/api/review':
                draft=load(student,data['program'],data['intake'])
                if not draft: raise ValueError('Draft not found.')
                with db() as c: row=c.execute('SELECT profile FROM students WHERE id=?',(student,)).fetchone()
                draft=live_review(json.loads(row['profile']),draft,data.get('language','English')); save(student,draft); return self.send(200,draft)
            self.send(404,{'error':'Not found'})
        except Exception as e: self.send(400,{'error':str(e) or type(e).__name__})

if __name__=='__main__':
    print('FormSaathi: http://127.0.0.1:8765',flush=True); ThreadingHTTPServer(('127.0.0.1',8765),Handler).serve_forever()
