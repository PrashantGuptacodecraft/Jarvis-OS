import sqlite3, json, uuid
from datetime import datetime, timezone
from contextlib import contextmanager

def now(): return datetime.now(timezone.utc).isoformat()
def uid(): return uuid.uuid4().hex

class MissionLimit(Exception):
    pass

class Store:
    def __init__(self, path):
        self.path = str(path)
        with self.connect() as c:
            c.executescript('''
            CREATE TABLE IF NOT EXISTS missions(id TEXT PRIMARY KEY, objective TEXT NOT NULL, status TEXT NOT NULL, created TEXT, updated TEXT, state TEXT NOT NULL, answer TEXT DEFAULT '', error TEXT DEFAULT '');
            CREATE TABLE IF NOT EXISTS events(seq INTEGER PRIMARY KEY AUTOINCREMENT, mission_id TEXT, time TEXT, kind TEXT, detail TEXT);
            CREATE TABLE IF NOT EXISTS memories(id TEXT PRIMARY KEY, text TEXT, created TEXT);
            CREATE TABLE IF NOT EXISTS preferences(name TEXT PRIMARY KEY, value TEXT NOT NULL);
            CREATE TABLE IF NOT EXISTS reminders(id TEXT PRIMARY KEY, text TEXT, due TEXT, done INTEGER DEFAULT 0);
            CREATE TABLE IF NOT EXISTS revisions(id TEXT PRIMARY KEY, path TEXT NOT NULL, old_text TEXT NOT NULL, new_hash TEXT NOT NULL, created TEXT NOT NULL, restored INTEGER NOT NULL DEFAULT 0);
            CREATE TABLE IF NOT EXISTS schedules(id TEXT PRIMARY KEY, name TEXT NOT NULL, objective TEXT NOT NULL, interval_minutes INTEGER NOT NULL, next_run TEXT NOT NULL, enabled INTEGER NOT NULL DEFAULT 1, last_mission TEXT);
            CREATE TABLE IF NOT EXISTS skills(id TEXT PRIMARY KEY, name TEXT, objective TEXT, created TEXT);
            ''')
    @contextmanager
    def connect(self):
        c = sqlite3.connect(self.path, timeout=10)
        c.row_factory = sqlite3.Row
        try:
            c.execute('PRAGMA busy_timeout=10000')
            yield c
            c.commit()
        except Exception:
            c.rollback(); raise
        finally: c.close()
    def rows(self, sql, params=()):
        with self.connect() as c: return [dict(r) for r in c.execute(sql, params).fetchall()]
    def execute(self, sql, params=()):
        with self.connect() as c: return c.execute(sql, params).rowcount
    def create(self, objective, state):
        mid=uid(); t=now()
        with self.connect() as c:
            c.execute('BEGIN IMMEDIATE')
            if c.execute("SELECT count(*) FROM missions WHERE status IN ('queued','running','waiting')").fetchone()[0]>=20:
                raise MissionLimit('Too many active missions')
            c.execute('INSERT INTO missions(id,objective,status,created,updated,state) VALUES(?,?,?,?,?,?)',(mid,objective,'queued',t,t,json.dumps(state,ensure_ascii=False)))
        return mid
    def get(self, mid):
        rows=self.rows('SELECT * FROM missions WHERE id=?',(mid,))
        if not rows: return None
        r=rows[0]; r['state']=json.loads(r['state']); return r
    def list(self): return self.rows('SELECT id,objective,status,created,updated,answer,error FROM missions ORDER BY created DESC LIMIT 100')
    def update(self, mid, status, state=None, answer=None, error=None, expected=None):
        vals=[status,now()]; fields=['status=?','updated=?']
        for k,v in [('state',json.dumps(state,ensure_ascii=False) if state is not None else None),('answer',answer),('error',error)]:
            if v is not None: fields.append(k+'=?'); vals.append(v)
        vals.append(mid); where='id=?'
        if expected: where+=' AND status=?'; vals.append(expected)
        return self.execute('UPDATE missions SET '+','.join(fields)+' WHERE '+where, vals)==1
    def event(self, mid, kind, detail): self.execute('INSERT INTO events(mission_id,time,kind,detail) VALUES(?,?,?,?)',(mid,now(),kind,str(detail)[:12000]))
    def events(self, mid): return self.rows('SELECT seq,time,kind,detail FROM events WHERE mission_id=? ORDER BY seq',(mid,))
    def recover(self): self.execute("UPDATE missions SET status='interrupted',error='Process restarted. Start a new mission after checking previous actions.',updated=? WHERE status IN ('queued','running')",(now(),))
    def memory_add(self, text):
        mid=uid(); self.execute('INSERT INTO memories VALUES(?,?,?)',(mid,text,now())); return mid
    def memories(self): return self.rows('SELECT * FROM memories ORDER BY created DESC LIMIT 200')
    def memory_search(self, query):
        words=[w.lower() for w in query.split() if len(w)>2][:20]
        rows=self.memories(); ranked=sorted(rows,key=lambda r:sum(w in r['text'].lower() for w in words),reverse=True)
        return [r for r in ranked if any(w in r['text'].lower() for w in words)][:8] if words else rows[:8]
    def reminder_add(self, text, due):
        rid=uid(); self.execute('INSERT INTO reminders(id,text,due) VALUES(?,?,?)',(rid,text,due)); return rid
    def reminders(self): return self.rows('SELECT * FROM reminders ORDER BY done,due LIMIT 200')

    def voice_language(self):
        rows = self.rows("SELECT value FROM preferences WHERE name='voice_language'")
        return rows[0]['value'] if rows else 'en-IN'
    def skill_add(self,name,objective):
        sid=uid(); self.execute('INSERT INTO skills VALUES(?,?,?,?)',(sid,name,objective,now())); return sid

    def add_schedule(self,name,objective,interval_minutes,next_run):
        sid=uid();self.execute('INSERT INTO schedules(id,name,objective,interval_minutes,next_run) VALUES(?,?,?,?,?)',(sid,name,objective,interval_minutes,next_run));return sid
    def claim_schedule(self,state_factory):
        from datetime import timedelta
        with self.connect() as c:
            c.execute('BEGIN IMMEDIATE')
            t=now()
            if c.execute("SELECT count(*) FROM missions WHERE status IN ('queued','running','waiting')").fetchone()[0]>=20:return None
            row=c.execute('SELECT * FROM schedules WHERE enabled=1 AND next_run<=? ORDER BY next_run LIMIT 1',(t,)).fetchone()
            if not row:return None
            mid=uid(); state=state_factory(row['objective']); nxt=(datetime.now(timezone.utc)+timedelta(minutes=row['interval_minutes'])).isoformat()
            c.execute('INSERT INTO missions(id,objective,status,created,updated,state) VALUES(?,?,?,?,?,?)',(mid,row['objective'],'queued',t,t,json.dumps(state,ensure_ascii=False)))
            c.execute('UPDATE schedules SET next_run=?,last_mission=? WHERE id=?',(nxt,mid,row['id']))
            c.execute('INSERT INTO events(mission_id,time,kind,detail) VALUES(?,?,?,?)',(mid,t,'schedule','Scheduled mission: '+row['name']))
            return mid
