'use strict';
const $=id=>document.getElementById(id); let config, page='overview', selected=null, recognition=null, busy=false, timer=null, lastData='';
const launchToken = new URLSearchParams(location.hash.slice(1)).get('session');
if (launchToken) {
  sessionStorage.setItem('jarvis-session', launchToken);
  history.replaceState(null, '', location.pathname);
}
config = {token: sessionStorage.getItem('jarvis-session') || ''};
const titles={overview:'Command center',missions:'Mission control',memory:'Memory core',skills:'Skill library',reminders:'Reminders',schedules:'Automation center',vision:'Vision lab',revisions:'File history',tools:'Tool registry',settings:'Configuration'};
function el(tag,cls,text){const e=document.createElement(tag);if(cls)e.className=cls;if(text!==undefined)e.textContent=text;return e;}
function button(text,fn,cls='secondary'){const b=el('button',cls,text);b.type='button';b.addEventListener('click',async()=>{if(b.getAttribute('aria-disabled')==='true')return;b.setAttribute('aria-disabled','true');try{await fn();}catch(e){notice(e.message);}finally{b.removeAttribute('aria-disabled');}});return b;}
function notice(t=''){$('notice').textContent=t;}
async function api(path,method='GET',body){const r=await fetch('/api/'+path,{method,headers:{'Content-Type':'application/json','X-Jarvis-Token':config?.token||''},...(body===undefined?{}:{body:JSON.stringify(body)})});const data=await r.json();if(!r.ok)throw Error(typeof data.detail==='string'?data.detail:'Request failed: '+r.status);return data;}
function panel(title){const p=el('div','panel');const h=el('div','section-title');h.append(el('h3','',title));p.append(h);return p;}
function item(title,sub,actions=[]){const r=el('div','item'), b=el('div','item-body');b.append(el('strong','',title));if(sub)b.append(el('small','',sub));r.append(b,...actions);return r;}
function empty(p,text){p.append(el('div','empty',text));}
function tag(status){return el('span','tag '+status,status.toUpperCase());}
function stamp(d){return new Date(d).toLocaleString();}
async function launch(objective){if(!objective.trim())return;const r=await api('missions','POST',{objective:objective.trim()});selected=r.id;await navigate('missions',false);}
function missionRow(m){return item(m.objective,stamp(m.updated),[tag(m.status),button('Inspect',async()=>{selected=m.id;await navigate('missions',false);})]);}
function labelled(control, text, id){
  const label=el('label','',text);
  control.id=id;
  label.htmlFor=id;
  return [label,control];
}
async function navigate(p,reset=true,focusHeading=true){
  if(recognition){recognition.abort();recognition=null;}
  page=p;
  if(reset)selected=null;
  lastData='';
  const heading=$('page-title');
  heading.textContent=titles[p];
  for(const entry of document.querySelectorAll('#nav button')){
    const active=entry.dataset.page===p;
    entry.classList.toggle('active',active);
    if(active)entry.setAttribute('aria-current','page');
    else entry.removeAttribute('aria-current');
  }
  notice();
  $('page').replaceChildren();
  await render();
  if(focusHeading && page===p)heading.focus();
}
async function render(){const target=$('page');if(page==='overview'){
 target.replaceChildren($('overview').content.cloneNode(true));$('mode-help').textContent=config.provider==='local'?'Built-in command mode is ready. Set an AI provider in .env to unlock natural-language planning.':(config.provider==='gemini'&&!config.credential_configured ? 'Add GEMINI_API_KEY to .env and restart to use Gemini.' : 'Model configured. Cloud missions share objectives and relevant tool results with your provider.');
 $('mission-form').addEventListener('submit',async e=>{e.preventDefault();const b=e.submitter || e.currentTarget.querySelector('button[type=submit]');b.disabled=true;try{await launch($('objective').value);}catch(err){notice(err.message);}finally{b.disabled=false;}});
 const samples=['system info','list files','find files project','time','remember I prefer TypeScript','open calculator','workflow:\nsystem info\nlist files\ntime'];samples.forEach(s=>$('examples').append(button(s,()=>{$('objective').value=s;$('objective').focus();},'secondary')));
 $('mic').onclick=startVoice;$('stop-voice').onclick=()=>{recognition?.abort();recognition=null;window.speechSynthesis?.cancel();};target.querySelector('[data-goto]').onclick=()=>navigate('missions');await refreshOverview();return;
 }if(page==='missions'){await refreshMissions(true);return;}
 if(page==='memory'){const p=panel('Persistent memory');const f=el('form');const input=el('textarea');input.placeholder='Add a fact or preference you want JARVIS to remember';input.maxLength=4000;input.required=true;const b=button('Save memory',async()=>{if(!input.value.trim())return;await api('memories','POST',{text:input.value.trim()});await render();},'primary');f.append(...labelled(input,'Memory text','memory-text'),b);f.onsubmit=e=>e.preventDefault();p.append(f);const list=panel('Saved facts');const data=await api('memories');data.forEach(m=>list.append(item(m.text,stamp(m.created),[button('Delete',async()=>{if(confirm('Delete this memory entry? Mission logs may still contain it.')){await api('memories/'+m.id,'DELETE');await render();}},'secondary danger')])));if(!data.length)empty(list,'No saved memories.');target.replaceChildren(p,list);return;}
 if(page==='skills'){const p=panel('Save a reusable objective');const name=el('input');name.placeholder='Skill name';name.maxLength=100;const objective=el('textarea');objective.placeholder='Describe the workflow in natural language';objective.maxLength=12000;p.append(...labelled(name,'Skill name','skill-name'),...labelled(objective,'Skill objective','skill-objective'),button('Save skill',async()=>{if(!name.value.trim()||!objective.value.trim())return;await api('skills','POST',{name:name.value.trim(),objective:objective.value.trim()});await render();},'primary'),el('p','muted','Skills are user-authored reusable prompts, not automatically learned executable plugins.'));const list=panel('Saved workflows');const data=await api('skills');data.forEach(s=>list.append(item(s.name,s.objective,[button('Run',()=>launch(s.objective)),button('Delete',async()=>{await api('skills/'+s.id,'DELETE');await render();},'secondary danger')])));if(!data.length)empty(list,'No skills yet.');target.replaceChildren(p,list);return;}
 if(page==='reminders'){const p=panel('Schedule a dashboard reminder');const text=el('input');text.placeholder='Reminder description';text.maxLength=4000;const date=el('input');date.type='datetime-local';p.append(...labelled(text,'Reminder description','reminder-text'),...labelled(date,'Due date and time','reminder-date'),button('Schedule',async()=>{if(!text.value.trim()||!date.value)throw Error('Enter reminder and time.');await api('reminders','POST',{text:text.value.trim(),due:new Date(date.value).toISOString()});await render();},'primary'),el('p','muted','Due reminders appear in this dashboard. Keep JARVIS running to see them; no OS push notifications.'));const list=panel('Scheduled reminders');list.id='reminder-list';target.replaceChildren(p,list);await refreshReminders();return;}
 if(page==='schedules'){const p=panel('Create recurring mission');const name=el('input');name.placeholder='Automation name';name.maxLength=100;const objective=el('textarea');objective.placeholder='Mission objective (or workflow: followed by one command per line)';objective.maxLength=12000;const interval=el('input');interval.type='number';interval.min=5;interval.max=43200;interval.value=60;const start=el('input');start.type='datetime-local';p.append(...labelled(name,'Name','schedule-name'),...labelled(objective,'Objective','schedule-objective'),...labelled(interval,'Repeat every (minutes; 5–43200)','schedule-interval'),...labelled(start,'First run (local time)','schedule-start'),button('Create automation',async()=>{if(!name.value.trim()||!objective.value.trim()||!start.value)throw Error('Enter name, objective and first run.');await api('schedules','POST',{name:name.value.trim(),objective:objective.value.trim(),interval_minutes:Number(interval.value),start:new Date(start.value).toISOString()});await render();},'primary'),el('p','muted','Runs while JARVIS is running. Missed occurrences are coalesced into one run. Sensitive actions still require approval. Pausing a schedule does not cancel already-created missions.'));const list=panel('Automations');const data=await api('schedules');data.forEach(s=>list.append(item(s.name,`${s.objective} · Every ${s.interval_minutes} min · Next ${stamp(s.next_run)}`,[tag(s.enabled?'complete':'cancelled'),button(s.enabled?'Pause':'Enable',async()=>{await api('schedules/'+s.id,'PATCH',{enabled:!s.enabled});await render();}),...(s.last_mission?[button('Last run',async()=>{selected=s.last_mission;await navigate('missions',false);})]:[]),button('Delete',async()=>{if(confirm('Delete this schedule? Existing missions remain.')){await api('schedules/'+s.id,'DELETE');await render();}},'secondary danger')])));if(!data.length)empty(list,'No automations.');target.replaceChildren(p,list);return;}
 if(page==='vision'){const p=panel('Explicit image analysis');let image=null;const preview=el('img','vision-preview');preview.alt='Selected image preview';preview.hidden=true;const input=el('input');input.type='file';input.accept='image/png,image/jpeg';const answer=el('pre','result');answer.hidden=true;const question=el('textarea');question.value='Explain what is visible and identify any relevant problems.';question.maxLength=4000;function setImage(value){image=value;preview.src=value;preview.hidden=false;answer.hidden=true;}input.onchange=()=>{const file=input.files[0];if(!file)return;if(!['image/png','image/jpeg'].includes(file.type)||file.size>2000000){notice('Select a PNG or JPEG under 2 MB.');return;}const reader=new FileReader();reader.onload=()=>setImage(reader.result);reader.readAsDataURL(file);};const check=el('input');check.type='checkbox';const label=el('label','consent');label.append(check,document.createTextNode(' I authorize sending this selected image and question to my configured AI provider.'));p.append(el('p','muted','Capture is manual, never continuous. Close sensitive windows first. Preview before sending. Optional Pillow required; image-capable provider must be configured.'),...labelled(input,'Choose a PNG or JPEG','vision-file'),button('Capture current desktop',async()=>{if(confirm('Capture your current desktop? Close any sensitive information first.'))setImage((await api('vision/capture','POST')).image);}),preview,...labelled(question,'Question about this image','vision-question'),label,button('Analyze image',async()=>{if(!image||!check.checked)throw Error('Select an image and give consent.');if(!config.vision_enabled)throw Error('Set JARVIS_VISION_MODEL in .env and restart.');const res=await api('vision/analyze','POST',{image,question:question.value,consent:true});answer.textContent=res.answer;answer.hidden=false;check.checked=false;},'primary'),button('Clear image',()=>{image=null;preview.removeAttribute('src');preview.hidden=true;answer.hidden=true;answer.textContent='';input.value='';check.checked=false;}),answer);target.replaceChildren(p);return;}
 if(page==='revisions'){const p=panel('Reversible file changes');const data=await api('revisions');p.append(el('p','muted','Backups are created for AI edit_file actions. Undo requires approval and only works if the current file still matches the edited revision. Original content is retained in local SQLite.'));data.forEach(r=>p.append(item(r.path,stamp(r.created)+' · '+r.id,[tag(r.restored?'complete':'queued'),...(!r.restored?[button('Request undo',async()=>{const result=await api('revisions/'+r.id+'/undo','POST');selected=result.id;await navigate('missions',false);})]:[])])));if(!data.length)empty(p,'No file edits recorded.');target.replaceChildren(p);return;}
 if(page==='tools'){const p=panel('Registered capabilities');const data=await api('tools');data.forEach(t=>p.append(item(t.name,t.description,[tag(t.approval?'waiting':'complete'),el('span','muted',t.approval?'Approval required':'Read-only')])));target.replaceChildren(p);return;}
 if(page==='settings'){const p=panel('Runtime configuration');Object.entries({'Provider':config.provider,'Model':config.model,'Workspace':config.workspace,'Web search':config.search_enabled?'Configured':'API key required','Available tools':config.tool_count,'Vision model':config.vision_enabled?'Configured':'Not configured','Connection':'Localhost only'}).forEach(([k,v])=>{const row=el('div','configrow');row.append(el('span','',k),el('strong','',String(v)));p.append(row);});const languages=el('select');
 languages.id='voice-language';
 for(const [code,name] of [['en-IN','English (India)'],['hi-IN','Hindi (India)']]){
   const option=el('option','',name);option.value=code;languages.append(option);
 }
 languages.value=config.voice_language;
 const label=el('label','','Voice input language');label.htmlFor=languages.id;
 p.append(label,languages,button('Save language',async()=>{
   const saved=await api('preferences','PUT',{voice_language:languages.value});
   config.voice_language=saved.voice_language;notice('Voice language saved.');
 }));
 p.append(el('p','muted','Edit .env and restart to change providers. API keys are not displayed. Cloud models receive mission text and relevant tool results, including retrieved memories or file contents. Browser voice input may use the browser vendor’s cloud service.'));target.replaceChildren(p);}
}
async function refreshOverview(){const [missions,mem,rem]=await Promise.all([api('missions'),api('memories'),api('reminders')]);if(page!=='overview'||!$('stats'))return;const stats=[['Active missions',missions.filter(m=>['queued','running','waiting'].includes(m.status)).length],['Completed',missions.filter(m=>m.status==='complete').length],['Saved memories',mem.length],['Due reminders',rem.filter(r=>!r.done&&Date.parse(r.due)<=Date.now()).length]];$('stats').replaceChildren(...stats.map(([k,v])=>{const d=el('div','stat');d.append(el('strong','',v),el('span','',k));return d;}));const r=$('recent');r.replaceChildren(...missions.slice(0,4).map(missionRow));if(!missions.length)empty(r,'No missions yet. Launch your first objective.');}
async function refreshMissions(force=false){const current=selected;const [ms,m]=await Promise.all([api('missions'),current?api('missions/'+current):Promise.resolve(null)]);if(page!=='missions'||selected!==current)return;const sig=JSON.stringify([ms,m]);if(!force&&sig===lastData)return;lastData=sig;const list=panel('Mission history');list.querySelector('.section-title').append(button('Stop active missions',async()=>{if(confirm('Cancel all active missions? Running tools may still finish, and scheduled missions can start later.')){await api('missions/stop-all','POST');await refreshMissions(true);}},'secondary danger'),button('New mission',()=>navigate('overview')));ms.forEach(x=>list.append(missionRow(x)));if(!ms.length)empty(list,'No missions yet.');const nodes=[];if(m){const p=panel('Active mission / '+m.id.slice(0,8));p.append(item(m.objective,stamp(m.updated),[tag(m.status)]));if(['queued','running','waiting'].includes(m.status))p.append(button('Cancel mission',async()=>{await api('missions/'+m.id+'/cancel','POST');await refreshMissions(true);},'secondary danger'));if(m.pending){const a=panel('Action requires permission');a.classList.add('approval');a.append(el('p','',m.pending.name),el('pre','result',JSON.stringify(m.pending.args,null,2)));const row=el('div','actions');row.append(button('Deny',async()=>{await api('missions/'+m.id+'/approval','POST',{allow:false,call_id:m.pending.id});await refreshMissions(true);}),button('Approve exact action',async()=>{await api('missions/'+m.id+'/approval','POST',{allow:true,call_id:m.pending.id});await refreshMissions(true);},'primary'));a.append(row);p.append(a);}if(m.answer||m.error){p.append(el('pre','result',m.answer||m.error));if(m.answer)p.append(button('Speak response',()=>{if(!window.speechSynthesis)throw Error('Speech synthesis unavailable');window.speechSynthesis.cancel();const u=new SpeechSynthesisUtterance(m.answer);window.speechSynthesis.speak(u);}));}if(m.status==='complete'&&config.provider!=='local'){p.append(button('Continue conversation',async()=>{const objective=prompt('What should JARVIS do next?');if(!objective?.trim())return;const r=await api('missions/'+m.id+'/followup','POST',{objective});selected=r.id;await refreshMissions(true);},'primary'));}const logs=el('div','log');m.events.forEach(e=>{const row=el('div','event');row.append(el('small','',e.kind+' · '+stamp(e.time)),el('div','',e.detail));logs.append(row);});p.append(el('h3','','Execution log'),logs);nodes.push(p);}nodes.push(list);$('page').replaceChildren(...nodes);}
async function refreshReminders(){const data=await api('reminders');const list=$('reminder-list');if(page!=='reminders'||!list)return;const title=list.firstElementChild;list.replaceChildren(title);data.forEach(r=>{const due=!r.done&&Date.parse(r.due)<=Date.now();list.append(item(r.text,stamp(r.due),[tag(r.done?'complete':due?'waiting':'queued'),...(!r.done?[button(due?'Dismiss':'Mark done',async()=>{await api('reminders/'+r.id+'/done','POST');await refreshReminders();})]:[])]));});if(!data.length)empty(list,'No reminders scheduled.');}
function startVoice(){const SR=window.SpeechRecognition||window.webkitSpeechRecognition;if(!SR){notice('Voice input is unavailable in this browser. Use Chrome or Edge, or type your objective.');return;}if(recognition)recognition.abort();recognition=new SR();recognition.lang=config.voice_language;recognition.interimResults=false;recognition.onresult=e=>{if($('objective'))$('objective').value=e.results[0][0].transcript;notice('Voice captured. Review your objective before launching.');};recognition.onerror=e=>notice('Voice input: '+e.error);recognition.onend=()=>{recognition=null;};try{recognition.start();notice('Listening. Speech recognition may use your browser provider’s cloud service.');}catch(e){notice(e.message);}}
async function boot(){try{config=await api('bootstrap');$('provider').textContent=config.provider==='local'?'Local command mode':config.provider+' / '+config.model;document.querySelectorAll('#nav button').forEach(b=>b.onclick=()=>navigate(b.dataset.page).catch(e=>notice(e.message)));await navigate('overview',true,false);timer=setInterval(async()=>{if(busy)return;busy=true;try{if(page==='overview')await refreshOverview();else if(page==='missions')await refreshMissions();else if(page==='reminders')await refreshReminders();}catch(e){notice(e.message);}finally{busy=false;}},2000);}catch(e){notice('Connection failed: '+e.message);}}
function installCommandPalette(){
  const dialog = el('dialog');
  dialog.setAttribute('aria-label','Go to page');
  const search = el('input');
  search.type = 'search';
  search.setAttribute('aria-label','Find a page');
  search.placeholder = 'Find a page';
  const results = el('div');
  function matchPages(){
    results.replaceChildren();
    for(const [key,title] of Object.entries(titles)){
      if(title.toLowerCase().includes(search.value.toLowerCase())){
        results.append(button(title,async()=>{dialog.close();await navigate(key);}));
      }
    }
  }
  search.oninput = matchPages;
  search.onkeydown = e=>{if(e.key==='Enter')results.querySelector('button')?.click();};
  dialog.append(search,results,button('Close',()=>dialog.close()));
  document.body.append(dialog);
  function open(){
    search.value='';matchPages();dialog.showModal();search.focus();
  }
  $('nav').after(button('Go to page (Ctrl+K)',open));
  document.addEventListener('keydown',e=>{
    if((e.ctrlKey||e.metaKey)&&e.key.toLowerCase()==='k'){
      e.preventDefault();if(!dialog.open)open();
    }
  });
}
installCommandPalette();
boot();
