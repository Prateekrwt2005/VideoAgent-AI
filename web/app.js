const $ = id => document.getElementById(id);
let selectedId = null, current = null, mode = 'url', tab = 'summary', poll = null;
const titles = {summary:'Summary',action_items:'Action items',key_decisions:'Key decisions',open_questions:'Open questions',transcript:'Transcript'};
async function api(path, options) {
  const res = await fetch(path, options);
  const data = await res.json();
  if (!res.ok) throw new Error(typeof data.detail === 'string' ? data.detail : 'Request failed.');
  return data;
}
function show(id) {
  for (const name of ['landing','processing','result']) $(name).hidden = name !== id;
}
function startNew() {
  clearTimeout(poll); selectedId = null; current = null; show('landing');
  $('crumb').textContent = 'New analysis'; $('formerror').textContent='';
  refreshHistory();
}
async function refreshHistory() {
  try {
    const list = await api('/api/jobs');
    $('connection').classList.remove('off');
    $('connection').lastChild.textContent = 'Backend connected';
    $('history').replaceChildren();
    if (!list.length) {
      const p=document.createElement('p'); p.textContent='No analyses yet'; $('history').append(p);
    }
    for (const job of list) {
      const btn = document.createElement('button');
      btn.textContent = (job.status === 'complete' ? '▤  ' : job.status === 'error' ? '⚠  ' : '◷  ') + job.title.replace(/\*\*/g,'');
      btn.className = job.id === selectedId ? 'current' : '';
      btn.title = job.title;
      btn.onclick = () => openJob(job.id);
      $('history').append(btn);
    }
  } catch(e) {
    $('connection').classList.add('off'); $('connection').lastChild.textContent='Backend unavailable';
  }
}
function renderTab() {
  if (!current) return;
  $('section-title').textContent=titles[tab];
  $('insight-text').textContent=current[tab] || 'No information found.';
  document.querySelectorAll('#tabs button').forEach(btn=>btn.classList.toggle('selected',btn.dataset.tab===tab));
}
function addBubble(role,text) {
  const item=document.createElement('div'); item.className='bubble '+role;
  const label=document.createElement('span');label.className='role';label.textContent=role==='user'?'You':'VideoAgent';
  item.append(label,document.createTextNode(text));$('messages').append(item);$('messages').scrollTop=$('messages').scrollHeight;
  return item;
}
function renderChat() {
  const msgs = current.messages || [];
  $('messages').replaceChildren();
  if (!msgs.length) {
    const empty=document.createElement('div');empty.className='empty-chat';
    const title=document.createElement('h3');title.textContent='What would you like to know?';
    const p=document.createElement('p');p.textContent='Ask a question about the recording.';
    empty.append(title,p);
    for(const q of ['What are the main takeaways?','What decisions were made?','What should I follow up on?']) {
      const b=document.createElement('button');b.className='suggest';b.textContent=q;b.onclick=()=>{$('question').value=q;$('chat-form').requestSubmit();};empty.append(b);
    }
    $('messages').append(empty);
  } else for (const m of msgs) addBubble(m.role,m.text);
}
async function openJob(id) {
  clearTimeout(poll);
  if(selectedId!==id || !current) {
    current=null;show('processing');
    $('crumb').textContent='Analysis';$('stage').textContent='Loading';$('joberror').textContent='';
    $('process-title').textContent='Analyzing your video';$('progressbar').style.width='0%';$('progressvalue').textContent='';
    document.querySelector('.loader').hidden=false;
  }
  selectedId=id;
  try {
    const job=await api('/api/jobs/'+id);
    if(selectedId!==id)return;
    current=job;
    if(job.status==='complete'){
      $('title').textContent=job.title.replace(/\*\*/g,'');$('source').textContent=job.source;
      $('crumb').textContent='Analysis';tab='summary';renderTab();renderChat();show('result');
    } else {
      show('processing');$('stage').textContent=job.stage;
      $('progressbar').style.width=job.progress+'%';$('progressvalue').textContent=job.progress+'% · estimated workflow stage';
      if(job.status==='error') {
        $('process-title').textContent='Analysis failed';$('joberror').textContent=job.error||'Something went wrong.';
        document.querySelector('.loader').hidden=true;
      } else poll=setTimeout(()=>openJob(id),2400);
    }
    refreshHistory();
  }catch(e){
    if(selectedId!==id)return;
    $('process-title').textContent='Connection interrupted';$('joberror').textContent=e.message;document.querySelector('.loader').hidden=true;
  }
}
$('new').onclick=startNew;$('home').onclick=startNew;$('back').onclick=startNew;
document.querySelectorAll('.mode').forEach(btn=>btn.onclick=()=>{
  mode=btn.dataset.mode;document.querySelectorAll('.mode').forEach(b=>b.classList.toggle('selected',b===btn));
  $('urlbox').hidden=mode!=='url';$('filebox').hidden=mode!=='file';$('url').disabled=mode!=='url';$('file').disabled=mode!=='file';
});
$('file').onchange=()=>$('filename').textContent=$('file').files[0]?.name||'Choose an audio or video file';
$('import').onsubmit=async e=>{
  e.preventDefault();const button=$('import').querySelector('[type=submit]');$('formerror').textContent='';
  const data=new FormData();data.append('language',$('language').value);
  if(mode==='url'){const url=$('url').value.trim();if(!url){$('formerror').textContent='Enter a YouTube URL.';return;}data.append('url',url);}
  else {const file=$('file').files[0];if(!file){$('formerror').textContent='Choose a file.';return;}data.append('file',file);}
  button.disabled=true;button.textContent='Starting…';
  try{const job=await api('/api/jobs',{method:'POST',body:data});openJob(job.id);}
  catch(err){$('formerror').textContent=err.message;}
  finally{button.disabled=false;button.textContent='Analyze video ✳';}
};
$('tabs').onclick=e=>{if(e.target.dataset.tab){tab=e.target.dataset.tab;renderTab();}};
$('copy').onclick=async()=>{if(!current)return;try{await navigator.clipboard.writeText(current[tab]||'');$('copy').textContent='Copied';setTimeout(()=>$('copy').textContent='Copy',1500);}catch{ $('copy').textContent='Select text to copy';}};
$('export').onclick=()=>{
  if(!current)return;
  const text='# '+current.title.replace(/\*\*/g,'')+'\n\n'+Object.entries(titles).map(([key,title])=>'## '+title+'\n'+(current[key]||'')).join('\n\n');
  const url=URL.createObjectURL(new Blob([text],{type:'text/markdown'}));const a=document.createElement('a');a.href=url;a.download='videoagent-notes.md';a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);
};
$('chat-form').onsubmit=async e=>{
  e.preventDefault();if(!current||current.status!=='complete')return;
  const q=$('question').value.trim();if(!q)return;
  const id=current.id,button=$('chat-form').querySelector('button');if(button.disabled)return;
  $('question').value='';button.disabled=true;$('messages').querySelector('.empty-chat')?.remove();
  addBubble('user',q);const pending=addBubble('assistant','Thinking…');
  try{
    const result=await api('/api/jobs/'+id+'/chat',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({question:q})});
    if(selectedId===id){pending.remove();addBubble('assistant',result.answer);}
  }catch(err){if(selectedId===id){pending.remove();addBubble('assistant','Request failed: '+err.message);}}
  finally{button.disabled=false;}
};
$('question').addEventListener('keydown',e=>{if(e.key==='Enter'&&!e.shiftKey){e.preventDefault();$('chat-form').requestSubmit();}});
refreshHistory();
