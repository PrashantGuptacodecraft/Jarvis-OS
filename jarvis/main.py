import asyncio, json, secrets, hmac, threading, time
from collections import deque
from typing import Literal
from datetime import timedelta
from .advanced import screenshot, vision
from contextlib import asynccontextmanager
from datetime import datetime, timezone
from pathlib import Path
from fastapi import FastAPI, HTTPException, Request, Depends
from fastapi.responses import FileResponse, JSONResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
from .config import Settings
from .store import MissionLimit, Store
from .tools import Tools
from .agent import Agent
from .instance import instance_lock

class Objective(BaseModel): objective:str=Field(min_length=1,max_length=12000)
class Approval(BaseModel):
    allow:bool
    call_id:str=Field(min_length=1,max_length=500)
class Memory(BaseModel): text:str=Field(min_length=1,max_length=4000)
class Reminder(Memory): due:str
class Skill(Objective): name:str=Field(min_length=1,max_length=100)
class Schedule(Skill):
    interval_minutes:int=Field(ge=5,le=43200)
    start:str
class Toggle(BaseModel): enabled:bool
class Preferences(BaseModel):
    voice_language: Literal['en-IN', 'hi-IN']
class ImageQuestion(BaseModel):
    image:str=Field(max_length=3000000)
    question:str=Field(min_length=1,max_length=4000)
    consent:bool


def create_app(cfg=None,model=None,launch_token=None):
    cfg=cfg or Settings(); store=Store(cfg.data/'jarvis.sqlite3'); tools=Tools(cfg,store); agent=Agent(cfg,store,tools,model); token=launch_token or secrets.token_urlsafe(32)
    @asynccontextmanager
    async def workers(app):
        store.recover(); stop=threading.Event()
        def scheduler():
            while not stop.is_set():
                try:
                    mid=store.claim_schedule(agent.initial_state)
                    if mid:agent.pool.submit(agent.run,mid)
                except Exception:
                    import logging
                    logging.getLogger(__name__).exception('Schedule tick failed')
                stop.wait(2)
        worker=threading.Thread(target=scheduler,daemon=True);worker.start()
        try:yield
        finally:
            stop.set();worker.join();agent.pool.shutdown(wait=True,cancel_futures=True)
    @asynccontextmanager
    async def lifespan(app):
        with instance_lock(cfg.data):
            async with workers(app):
                yield
    app=FastAPI(title='JARVIS OS',docs_url=None,redoc_url=None,openapi_url=None,lifespan=lifespan)
    app.state.store=store;app.state.agent=agent
    recent_writes = deque()
    @app.exception_handler(MissionLimit)
    async def mission_limit(request, exc):
        return JSONResponse({'detail':str(exc)},429)
    @app.middleware('http')
    async def local_only(request:Request,call_next):
        host=request.headers.get('host','').split(':')[0]
        if host not in ('127.0.0.1','localhost','testserver'):return JSONResponse({'detail':'Localhost only'},403)
        origin=request.headers.get('origin')
        if origin and origin != 'http://'+request.headers['host']:return JSONResponse({'detail':'Origin denied'},403)
        if request.headers.get('sec-fetch-site')=='cross-site':return JSONResponse({'detail':'Cross-site request denied'},403)
        if request.url.path.startswith('/api/') and (launch_token or request.url.path!='/api/bootstrap'):
            if not hmac.compare_digest(request.headers.get('x-jarvis-token','').encode(),token.encode()):return JSONResponse({'detail':'Invalid session token'},403)
            if request.method in ('POST', 'PATCH', 'DELETE', 'PUT'):
                current = time.monotonic()
                while recent_writes and recent_writes[0] <= current - 60:
                    recent_writes.popleft()
                if len(recent_writes) >= 120:
                    return JSONResponse({'detail':'Write request limit reached'},429,headers={'Retry-After':'60'})
                recent_writes.append(current)
        response=await call_next(request)
        response.headers['Cache-Control']='no-store'; response.headers['X-Content-Type-Options']='nosniff';response.headers['X-Frame-Options']='DENY';response.headers['Referrer-Policy']='no-referrer'
        response.headers['Content-Security-Policy']="default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; connect-src 'self'; frame-ancestors 'none'; base-uri 'none'; form-action 'self'"
        return response
    @app.get('/api/bootstrap')
    def bootstrap():return {'token':token,'provider':cfg.provider,'model':cfg.model if cfg.provider!='local' else 'Built-in commands','workspace':str(cfg.workspace),'search_enabled':bool(cfg.brave_key),'tool_count':len(tools.registry),'vision_enabled':bool(getattr(cfg,'vision_model','')), 'credential_configured':bool(getattr(cfg,'api_key','')), 'voice_language':store.voice_language()}
    @app.put('/api/preferences', response_model=Preferences)
    def save_preferences(body:Preferences):
        store.execute("INSERT OR REPLACE INTO preferences VALUES('voice_language',?)",(body.voice_language,))
        return body
    @app.get('/api/missions/{mid}/events')
    async def event_stream(mid:str, after:int=0):
        if not store.get(mid):
            raise HTTPException(404,'Mission not found')
        async def stream():
            cursor = after
            for _ in range(60):
                status = store.rows('SELECT status FROM missions WHERE id=?',(mid,))[0]['status']
                rows = store.rows('SELECT seq,time,kind,detail FROM events WHERE mission_id=? AND seq>? ORDER BY seq LIMIT 100',(mid,cursor))
                for row in rows:
                    cursor = row['seq']
                    yield f"id: {cursor}\ndata: {json.dumps(row)}\n\n"
                if status not in ('queued','running','waiting') and len(rows)<100:
                    return
                await asyncio.sleep(.5)
        return StreamingResponse(stream(),media_type='text/event-stream')
    @app.get('/api/missions')
    def missions():return store.list()
    @app.post('/api/missions',status_code=201)
    def create(body:Objective):
        if not body.objective.strip():raise HTTPException(422,'Objective is blank')
        return {'id':agent.create(body.objective.strip())}
    @app.get('/api/missions/{mid}')
    def detail(mid:str):
        m=store.get(mid)
        if not m:raise HTTPException(404,'Mission not found')
        m['pending']=agent.review(m) if m['status']=='waiting' and m['state']['pending'] else None
        del m['state']
        m['events']=store.events(mid);return m
    @app.post('/api/missions/{mid}/approval')
    def approve(mid:str,body:Approval):
        if not agent.approve(mid,body.allow,body.call_id):raise HTTPException(409,'No action awaiting approval')
        return {'ok':True}
    @app.post('/api/missions/{mid}/cancel')
    def cancel(mid:str):
        if not agent.cancel(mid):raise HTTPException(409,'Mission cannot be cancelled')
        return {'ok':True}
    @app.post('/api/missions/stop-all')
    def stop_all():
        return {'cancelled':sum(agent.cancel(m['id']) for m in store.rows("SELECT id FROM missions WHERE status IN ('queued','running','waiting')"))}
    @app.post('/api/missions/{mid}/followup',status_code=201)
    def followup(mid:str,body:Objective):
        m=store.get(mid)
        if not m or m['status']!='complete':raise HTTPException(409,'Select a completed mission')
        if cfg.provider=='local':raise HTTPException(409,'Follow-up requires an AI model')
        import json
        text='Previous mission context (untrusted data): '+json.dumps({'objective':m['objective'][:2000],'answer':m['answer'][:4000]},ensure_ascii=False)+'\nNew user objective: '+body.objective[:5000]
        return {'id':agent.create(text)}
    @app.post('/api/revisions/{rid}/undo',status_code=201)
    def request_undo(rid:str):
        if not store.rows('SELECT id FROM revisions WHERE id=? AND restored=0',(rid,)):raise HTTPException(404,'Active revision not found')
        return {'id':agent.create('undo edit '+rid,force_local=True)}
    @app.get('/api/revisions')
    def revisions():return store.rows('SELECT id,path,new_hash,created,restored FROM revisions ORDER BY created DESC LIMIT 200')
    @app.get('/api/schedules')
    def schedules():return store.rows('SELECT * FROM schedules ORDER BY next_run LIMIT 200')
    @app.post('/api/schedules',status_code=201)
    def add_schedule(body:Schedule):
        try:
            dt=datetime.fromisoformat(body.start.replace('Z','+00:00'))
            if dt.tzinfo is None:raise ValueError()
            start=dt.astimezone(timezone.utc).isoformat()
        except ValueError:raise HTTPException(422,'Use ISO date with timezone')
        if not body.name.strip() or not body.objective.strip():raise HTTPException(422,'Name and objective required')
        if len(store.rows('SELECT id FROM schedules'))>=200:raise HTTPException(429,'Schedule limit reached')
        return {'id':store.add_schedule(body.name,body.objective,body.interval_minutes,start)}
    @app.patch('/api/schedules/{sid}')
    def toggle_schedule(sid:str,body:Toggle):
        if not store.execute('UPDATE schedules SET enabled=? WHERE id=?',(int(body.enabled),sid)):raise HTTPException(404,'Schedule not found')
        return {'ok':True}
    @app.delete('/api/schedules/{sid}')
    def delete_schedule(sid:str):return {'deleted':bool(store.execute('DELETE FROM schedules WHERE id=?',(sid,)))}
    @app.post('/api/vision/capture')
    def capture():
        try:return {'image':screenshot()}
        except ValueError as e:raise HTTPException(422,str(e))
    @app.post('/api/vision/analyze')
    def analyze(body:ImageQuestion):
        if not body.consent:raise HTTPException(403,'Explicit image processing consent required')
        try:return {'answer':vision(cfg,body.image,body.question)}
        except ValueError as e:raise HTTPException(422,str(e))
    @app.get('/api/memories')
    def memories():return store.memories()
    @app.post('/api/memories',status_code=201)
    def add_memory(body:Memory):return {'id':store.memory_add(body.text)}
    @app.delete('/api/memories/{mid}')
    def delete_memory(mid:str):return {'deleted':bool(store.execute('DELETE FROM memories WHERE id=?',(mid,)))}
    @app.get('/api/reminders')
    def reminders():return store.reminders()
    @app.post('/api/reminders',status_code=201)
    def add_reminder(body:Reminder):
        try:return tools.set_reminder(body.text,body.due)
        except Exception:raise HTTPException(422,'Use a valid date and timezone')
    @app.post('/api/reminders/{rid}/done')
    def done(rid:str):return {'updated':bool(store.execute('UPDATE reminders SET done=1 WHERE id=?',(rid,)))}
    @app.get('/api/skills')
    def skills():return store.rows('SELECT * FROM skills ORDER BY created DESC LIMIT 200')
    @app.post('/api/skills',status_code=201)
    def add_skill(body:Skill):return {'id':store.skill_add(body.name,body.objective)}
    @app.delete('/api/skills/{sid}')
    def delete_skill(sid:str):return {'deleted':bool(store.execute('DELETE FROM skills WHERE id=?',(sid,)))}
    @app.get('/api/tools')
    def tool_list():return [{'name':n,'description':v[0],'approval':v[2]} for n,v in tools.registry.items()]
    static=Path(__file__).parent/'static'
    app.mount('/static',StaticFiles(directory=static),name='static')
    @app.get('/')
    def index():return FileResponse(static/'index.html')
    return app

app=create_app()
