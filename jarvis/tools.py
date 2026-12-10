import json, platform, shutil, subprocess, webbrowser, re, hashlib, os, tempfile, threading
from .store import uid, now
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlsplit
import httpx
from .advanced import allowed_document, extract_document, search_documents, linked_path

class ToolError(Exception): pass

def schema(**props):
    return {'type':'object','properties':{k:{'type':v[0],'description':v[1]} for k,v in props.items()},'required':list(props),'additionalProperties':False}

class Tools:
    def __init__(self, settings, store):
        self.cfg=settings; self.workspace=Path(settings.workspace).resolve(); self.store=store; self.edit_lock=threading.Lock()
        self.registry={
            'file_revision':('Read SHA-256 revision and text for an editable workspace file.',schema(path=('string','Relative path')),False,self.file_revision),
            'edit_file':('Replace text in an existing workspace text/code file only if expected SHA-256 matches; save backup for undo.',schema(path=('string','Relative path'),expected_sha256=('string','Exact current SHA-256 from file_revision'),content=('string','New full file text')),True,self.edit_file),
            'undo_edit':('Restore a previous edit only if the current file still matches the edited revision.',schema(revision_id=('string','ID from edit_file')),True,self.undo_edit),
            'search_documents':('Search authorized workspace filenames and text contents; PDF/Word filenames only.',schema(query=('string','Search terms')),False,self.search_documents),
            'read_document':('Extract text from an approved workspace text, PDF or Word document.',schema(path=('string','Relative path')),False,self.read_document),
            'make_directory':('Create a new directory within the workspace.',schema(path=('string','Relative path')),True,self.make_directory),
            'system_info':('Read basic OS and disk information.',schema(),False,self.system_info),
            'current_time':('Read current local time.',schema(),False,self.current_time),
            'list_files':('List files in an authorized workspace directory. Use . for root.',schema(path=('string','Relative directory')),False,self.list_files),
            'read_file':('Read a small UTF-8 text file inside the workspace.',schema(path=('string','Relative file path')),False,self.read_file),
            'write_file':('Create a new UTF-8 text file; never overwrite.',schema(path=('string','Relative file path'),content=('string','File content')),True,self.write_file),
            'open_app':('Launch a supported Windows application: notepad, calculator, explorer, paint.',schema(app=('string','Application name')),True,self.open_app),
            'open_website':('Open an HTTPS website in the system browser.',schema(url=('string','HTTPS URL')),True,self.open_website),
            'search_web':('Search public websites using configured Brave Search API; returns snippets and URLs, not page contents.',schema(query=('string','Search query')),False,self.search_web),
            'recall_memory':('Search personal memories saved by the user.',schema(query=('string','Search terms')),False,self.recall_memory),
            'remember':('Save a user-requested memory.',schema(text=('string','Fact to save')),True,self.remember),
            'set_reminder':('Create a local dashboard reminder.',schema(text=('string','Reminder text'),due=('string','ISO 8601 timestamp with timezone')),True,self.set_reminder),
        }
    def specs(self):
        return [{'type':'function','function':{'name':n,'description':v[0],'parameters':v[1]}} for n,v in self.registry.items()]
    def validate(self,name,args):
        if name not in self.registry: raise ToolError('Unknown tool')
        props=self.registry[name][1]['properties']
        if not isinstance(args,dict) or set(args)!=set(props): raise ToolError('Invalid tool arguments')
        for k,v in args.items():
            if not isinstance(v,str) or len(v)>(100000 if k=='content' else 4000): raise ToolError('Invalid argument: '+k)
        return self.registry[name][2]
    def run(self,name,args):
        self.validate(name,args)
        return self.registry[name][3](**args)
    def safe_path(self,path):
        p=Path(path)
        if p.is_absolute() or p.drive or '..' in p.parts or any(x.startswith('.') and x!='.' for x in p.parts): raise ToolError('Use a relative workspace path without traversal.')
        candidate=self.workspace/p
        if os.name == 'nt' and any(':' in part or part.endswith((' ','.')) or re.match(r'^(con|prn|aux|nul|com[1-9¹²³]|lpt[1-9¹²³]|conin\$|conout\$)(?:\.|$)', part, re.I) for part in p.parts):
            raise ToolError('Reserved Windows path')
        if any(linked_path(self.workspace.joinpath(*p.parts[:i])) for i in range(1,len(p.parts)+1)):raise ToolError('Linked paths are not permitted')
        target=candidate.resolve()
        if not target.is_relative_to(self.workspace): raise ToolError('Path outside workspace')
        return target
    def editable(self,path):
        from .advanced import TEXT_EXT
        p=self.safe_path(path)
        if not p.is_file() or not allowed_document(p.relative_to(self.workspace)) or p.suffix.lower() not in TEXT_EXT or p.stat().st_size>100000:raise ToolError('Not an editable UTF-8 workspace file under 100 KB')
        return p
    def file_revision(self,path):
        p=self.editable(path);raw=p.read_bytes()
        try:text=raw.decode('utf-8')
        except UnicodeError:raise ToolError('Not UTF-8')
        return {'path':path,'sha256':hashlib.sha256(raw).hexdigest(),'content':text}
    def atomic_replace(self,p,raw,expected):
        fd,tmp=tempfile.mkstemp(prefix='.jarvis-',dir=p.parent)
        try:
            with os.fdopen(fd,'wb') as f:f.write(raw);f.flush();os.fsync(f.fileno())
            if hashlib.sha256(p.read_bytes()).hexdigest()!=expected:raise ToolError('File changed; retry using a fresh revision')
            os.chmod(tmp,p.stat().st_mode & 0o777)
            os.replace(tmp,p)
        finally:
            if os.path.exists(tmp):os.unlink(tmp)
    def edit_file(self,path,expected_sha256,content):
        raw=content.encode('utf-8')
        if len(raw)>100000:raise ToolError('New content exceeds 100 KB')
        with self.edit_lock:
            p=self.editable(path);old=self.file_revision(path)
            if old['sha256']!=expected_sha256:raise ToolError('File changed; retrieve a fresh revision')
            rid=uid();newhash=hashlib.sha256(raw).hexdigest()
            self.store.execute('INSERT INTO revisions(id,path,old_text,new_hash,created) VALUES(?,?,?,?,?)',(rid,str(p.relative_to(self.workspace)),old['content'],newhash,now()))
            self.atomic_replace(p,raw,expected_sha256)
            return {'revision_id':rid,'path':path,'sha256':newhash,'verified':hashlib.sha256(p.read_bytes()).hexdigest()==newhash}
    def undo_edit(self,revision_id):
        with self.edit_lock:
            rows=self.store.rows('SELECT * FROM revisions WHERE id=? AND restored=0',(revision_id,))
            if not rows:raise ToolError('Revision not found or already restored')
            r=rows[0];p=self.editable(r['path']);raw=r['old_text'].encode('utf-8');self.atomic_replace(p,raw,r['new_hash'])
            self.store.execute('UPDATE revisions SET restored=1 WHERE id=?',(revision_id,));return {'restored':r['path'],'verified':p.read_bytes()==raw}
    def search_documents(self,query):return search_documents(self.workspace,query)
    def read_document(self,path):
        p=self.safe_path(path)
        if not p.is_file() or not allowed_document(p.relative_to(self.workspace)):raise ToolError('Unsupported or protected document')
        return {'path':path,'content':extract_document(p)[:10000]}
    def make_directory(self,path):
        p=self.safe_path(path)
        if not p.parent.is_dir() or p==self.workspace:raise ToolError('Parent must exist; use a new folder name')
        p.mkdir();return {'created':path,'verified':p.is_dir()}
    def system_info(self):
        d=shutil.disk_usage(self.workspace)
        return {'os':platform.system(),'release':platform.release(),'architecture':platform.machine(),'disk_free_gb':round(d.free/1e9,2)}
    def current_time(self): return {'time':datetime.now().astimezone().isoformat()}
    def list_files(self,path):
        p=self.safe_path(path)
        if not p.is_dir(): raise ToolError('Directory not found')
        return [{'name':x.name,'type':'directory' if x.is_dir() else 'file'} for x in sorted(p.iterdir(),key=lambda x:x.name.lower())[:100] if not linked_path(x)]
    def read_file(self,path):
        p=self.safe_path(path)
        if not p.is_file() or not allowed_document(p.relative_to(self.workspace)) or p.stat().st_size>100000: raise ToolError('File missing or exceeds 100 KB')
        try: return {'path':path,'content':p.read_text(encoding='utf-8')}
        except UnicodeError: raise ToolError('Only UTF-8 text files are supported')
    def write_file(self,path,content):
        p=self.safe_path(path)
        if not p.parent.is_dir(): raise ToolError('Parent folder must already exist')
        if not allowed_document(p.relative_to(self.workspace)) or p.suffix.lower() not in {'.txt','.md','.json','.csv','.log'}: raise ToolError('Only non-executable text formats are supported')
        with p.open('x',encoding='utf-8') as f: f.write(content)
        return {'created':path,'verified':p.read_text(encoding='utf-8')==content}
    def open_app(self,app):
        allowed={'notepad':'notepad.exe','calculator':'calc.exe','explorer':'explorer.exe','paint':'mspaint.exe'}
        if platform.system()!='Windows': raise ToolError('This tool is Windows-only')
        if app.lower() not in allowed: raise ToolError('Application is not allowlisted')
        import ctypes
        directory = ctypes.create_unicode_buffer(32768)
        length = ctypes.windll.kernel32.GetWindowsDirectoryW(directory, len(directory))
        if not 0 < length < len(directory):
            raise ToolError('Windows installation directory unavailable')
        root = Path(directory.value)
        folder = root if app.lower() == 'explorer' else root / 'System32'
        subprocess.Popen([str(folder / allowed[app.lower()])], shell=False)
        return {'launch_requested':app,'verified':False}
    def open_website(self,url):
        u=urlsplit(url)
        if u.scheme!='https' or not u.hostname or u.username or u.password: raise ToolError('Only valid HTTPS URLs without credentials are accepted')
        return {'browser_launch_requested':webbrowser.open(url),'url':url,'verified':False}
    def search_web(self,query):
        if not self.cfg.brave_key: raise ToolError('Set BRAVE_SEARCH_API_KEY in .env to enable web search')
        r=httpx.get('https://api.search.brave.com/res/v1/web/search',params={'q':query,'count':6},headers={'X-Subscription-Token':self.cfg.brave_key,'Accept':'application/json'},timeout=20)
        r.raise_for_status()
        return [{'title':x.get('title'),'url':x.get('url'),'snippet':x.get('description')} for x in r.json().get('web',{}).get('results',[])]
    def recall_memory(self,query): return self.store.memory_search(query)
    def remember(self,text): return {'memory_id':self.store.memory_add(text)}
    def set_reminder(self,text,due):
        dt=datetime.fromisoformat(due.replace('Z','+00:00'))
        if dt.tzinfo is None: raise ToolError('Timestamp needs a timezone')
        return {'reminder_id':self.store.reminder_add(text,dt.astimezone(timezone.utc).isoformat())}
