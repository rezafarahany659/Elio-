const $ = (id) => document.getElementById(id);
const DAYS = [['sat','شنبه'],['sun','یکشنبه'],['mon','دوشنبه'],['tue','سه‌شنبه'],['wed','چهارشنبه'],['thu','پنجشنبه'],['fri','جمعه']];
let SETTINGS_KEY = 'sddesk.display.v1';
let DIAG_KEY = 'sddesk.activeDiagnostic';
let DIAG_SUBJECT_KEY = 'sddesk.activeDiagnosticSubject';
let SUBJECT_KEY = 'sddesk.activeSubject';
let taskFilter = 'all';
let tasksCache = [];
let scheduleCache = [];
let diagnosticId = localStorage.getItem(DIAG_KEY) || null;
let diagnosticSubject = localStorage.getItem(DIAG_SUBJECT_KEY) || null;
let diagnosticReportText = '';
let diagnosticCourseList = [];
let selectedCourses = [];
let subjectsCache = [];
let activeSubject = localStorage.getItem(SUBJECT_KEY) || 'math';
let activeSubjectMeta = null;
let MAX_BOOKS = 3;
let toastTimer = null;
let displaySettings = {mode:'light', calendar:'persian'};

function esc(v){return String(v??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));}
function richText(v){
  let s=esc(v);
  s=s.replace(/\*\*(.+?)\*\*/g,'<strong>$1</strong>');
  s=s.replace(/\\\[([\s\S]*?)\\\]/g,'<div class="math-block">\\[$1\\]</div>');
  s=s.replace(/\\\((.+?)\\\)/g,'<span>\\($1\\)</span>');
  return s.replace(/\n/g,'<br>');
}
async function typeset(el){if(window.MathJax?.typesetPromise){try{await window.MathJax.typesetPromise([el]);}catch(_){}}}
async function api(url, options={}){
  const method=options.method||'GET';
  const init={method,headers:{...(options.body?{'Content-Type':'application/json'}:{}),...(options.headers||{})}};
  if(options.body)init.body=JSON.stringify(options.body);
  const res=await fetch(url,init);let data;
  try{data=await res.json()}catch(_){throw new Error('پاسخ سرور قابل خواندن نبود. سرور را دوباره بررسی کن.')}
  if(!res.ok||data.error)throw new Error(data.error||`درخواست ناموفق بود (${res.status}).`);
  return data;
}
function notify(message,error=false){const el=$('toast');el.textContent=message;el.style.background=error?'#8d332e':'var(--toast-bg)';el.classList.add('show');clearTimeout(toastTimer);toastTimer=setTimeout(()=>el.classList.remove('show'),4200);}
function status(elId,message,error=false){const el=$(elId);if(!el)return;el.textContent=message;el.classList.remove('hidden','error','ok');el.classList.add('status-box',error?'error':'ok');}
function setTop(text){$('topStatus').textContent=text;}
const PAGE_TITLES={home:'خانه',tasks:'وظایف',schedule:'برنامهٔ هفتگی',math:'دستیار ریاضی',adabiat:'دستیار ادبیات علوم انسانی',admin:'پنل مدیریت',settings:'تنظیمات'};
// Every subject assistant shares ONE diagnostic page; only the subject changes.
const SUBJECT_PAGES={math:'diagnostic',adabiat:'diagnostic'};
let currentUser=null;
let adminDiagnosticsCache=[];
function isSubjectPage(name){return Object.prototype.hasOwnProperty.call(SUBJECT_PAGES,name);}
function goPage(name){
  const switched=isSubjectPage(name)&&name!==activeSubject;
  if(isSubjectPage(name))setActiveSubject(name);
  const page=SUBJECT_PAGES[name]||name;
  document.querySelectorAll('.page').forEach(x=>x.classList.toggle('active',x.id===`page-${page}`));
  document.querySelectorAll('.nav[data-page]').forEach(x=>x.classList.toggle('active',x.dataset.page===name));
  $('pageTitle').textContent=PAGE_TITLES[name]||'ELIO';
  if(isSubjectPage(name))renderSubjectHeader();
  // Switching assistant MUST reload ITS own book list. Without this the
  // previously loaded books (math) stay on screen for every subject.
  if(switched)loadSubjectCourses();
  if(page==='home')renderHome();
}
function bindNav(){
  document.querySelectorAll('.nav[data-page]').forEach(b=>{if(b.dataset.bound)return;b.dataset.bound='1';b.addEventListener('click',()=>goPage(b.dataset.page));});
  document.querySelectorAll('[data-home-page]').forEach(b=>{if(b.dataset.bound)return;b.dataset.bound='1';b.addEventListener('click',()=>goPage(b.dataset.homePage));});
}
bindNav();

function getDisplaySettings(){try{const raw=JSON.parse(localStorage.getItem(SETTINGS_KEY)||'{}');const pub=localStorage.getItem('sddesk.mode');if(!raw.mode&&pub)raw.mode=pub;return {...displaySettings,...raw}}catch(_){return displaySettings}}
function applyDisplaySettings(){
  displaySettings=getDisplaySettings();
  document.documentElement.dataset.mode=displaySettings.mode==='dark'?'dark':'light';
  $('themeMode').value=displaySettings.mode;
  $('calendarSystem').value=['gregorian','persian','hijri'].includes(displaySettings.calendar)?displaySettings.calendar:'persian';
  const themeBtn=$('themeToggle');if(themeBtn)themeBtn.textContent=displaySettings.mode==='dark'?'☾':'☀';
  document.querySelector('meta[name="theme-color"]')?.setAttribute('content',displaySettings.mode==='dark'?'#0a1220':'#f4f7fc');
}
function saveDisplaySettings(){displaySettings={mode:$('themeMode').value,calendar:$('calendarSystem').value};localStorage.setItem(SETTINGS_KEY,JSON.stringify(displaySettings));try{localStorage.setItem('sddesk.mode',displaySettings.mode)}catch(_){}applyDisplaySettings();renderTasks();renderSchedule();renderHome();if(!$('taskDateMenu').classList.contains('hidden'))renderTaskDateMenu($('taskDate').value);else syncTaskDateButton();}
$('themeMode').addEventListener('change',saveDisplaySettings);
$('calendarSystem').addEventListener('change',saveDisplaySettings);
$('themeToggle')?.addEventListener('click',()=>{$('themeMode').value=(getDisplaySettings().mode==='dark')?'light':'dark';saveDisplaySettings();});
$('taskDateButton').addEventListener('click',()=>{const menu=$('taskDateMenu');const opening=menu.classList.contains('hidden');if(opening)renderTaskDateMenu($('taskDate').value);menu.classList.toggle('hidden',!opening);$('taskDateButton').setAttribute('aria-expanded',String(opening));});
document.addEventListener('click',e=>{if(!e.target.closest('.task-date-picker')){$('taskDateMenu').classList.add('hidden');$('taskDateButton').setAttribute('aria-expanded','false');}});

function dateFromIso(iso){const [y,m,d]=String(iso).split('-').map(Number);return new Date(y,m-1,d,12,0,0)}
function fmtDate(date, options={}){
  const cal=displaySettings.calendar||'persian';
  const locale=cal==='persian'?'fa-IR-u-ca-persian':cal==='hijri'?'fa-IR-u-ca-islamic':'fa-IR-u-ca-gregory';
  return new Intl.DateTimeFormat(locale,{day:'numeric',month:options.month||'short',...(options.year?{year:'numeric'}:{})}).format(date);
}
function fmtDateLong(date){
  const cal=displaySettings.calendar||'persian';
  const locale=cal==='persian'?'fa-IR-u-ca-persian':cal==='hijri'?'fa-IR-u-ca-islamic':'fa-IR-u-ca-gregory';
  return new Intl.DateTimeFormat(locale,{weekday:'long',day:'numeric',month:'long',year:'numeric'}).format(date);
}
function fmtIso(iso){if(!iso)return 'بدون موعد';try{return fmtDateLong(dateFromIso(iso))}catch(_){return iso}}
function dateKey(d){const y=d.getFullYear(),m=String(d.getMonth()+1).padStart(2,'0'),day=String(d.getDate()).padStart(2,'0');return `${y}-${m}-${day}`}
function weekDates(){const now=new Date();now.setHours(12,0,0,0);const sinceSat=(now.getDay()+1)%7;const sat=new Date(now);sat.setDate(now.getDate()-sinceSat);return Array.from({length:7},(_,i)=>{const d=new Date(sat);d.setDate(sat.getDate()+i);return d})}
function renderHome(){
  const now=new Date();
  $('homeDate').textContent=fmtDateLong(now);
  $('homeOpenTasks').textContent=tasksCache.filter(t=>!t.done).length.toLocaleString('fa-IR');
  $('homeScheduleCount').textContent=scheduleCache.length.toLocaleString('fa-IR');
}

async function refreshHealth(){
  try{const d=await api('/api/health');
    setTop(d.api_key_configured?`${d.provider} · ${d.model}`:'کلید API تنظیم نشده');
    if($('keyState')) $('keyState').textContent=d.any_api_key_configured?'حداقل یک کلید ذخیره شده':'بدون کلید';
  }catch(e){setTop('ارتباط با سرور برقرار نیست');notify(e.message,true)}
}

// Tasks
function syncTaskDateButton(){const iso=$('taskDate').value;$('taskDateButton').innerHTML=iso?`${esc(fmtIso(iso))} <span>⌄</span>`:'بدون موعد <span>⌄</span>'; }
function renderTaskDateMenu(selected='') {
  const menu=$('taskDateMenu');const base=new Date();base.setHours(12,0,0,0);const list=[];
  for(let i=0;i<61;i++){const d=new Date(base);d.setDate(base.getDate()+i);list.push({iso:dateKey(d),date:d});}
  if(selected&&!list.some(x=>x.iso===selected)){try{list.unshift({iso:selected,date:dateFromIso(selected)});}catch(_){}}
  const label=x=>`${new Intl.DateTimeFormat('fa-IR',{weekday:'long'}).format(x.date)} · ${fmtDate(x.date,{year:true})}`;
  menu.innerHTML=`<button type="button" class="date-option ${selected?'':'active'}" data-date="">بدون موعد</button>`+list.map(x=>`<button type="button" class="date-option ${x.iso===selected?'active':''}" data-date="${x.iso}">${esc(label(x))}</button>`).join('');
  menu.querySelectorAll('[data-date]').forEach(b=>b.addEventListener('click',()=>{$('taskDate').value=b.dataset.date;syncTaskDateButton();menu.classList.add('hidden');$('taskDateButton').setAttribute('aria-expanded','false');}));
}
function resetTaskForm(){ $('taskId').value='';$('taskTitle').value='';$('taskDate').value='';syncTaskDateButton();$('taskPriority').value='normal';$('taskFormTitle').textContent='افزودن وظیفه';$('taskSave').textContent='افزودن وظیفه';$('taskCancel').classList.add('hidden'); }
function renderTasks(){
  const rows=tasksCache.filter(t=>taskFilter==='all'||(taskFilter==='open'?!t.done:!!t.done));
  $('openCount').textContent=tasksCache.filter(t=>!t.done).length.toLocaleString('fa-IR');
  if(!rows.length){$('taskList').innerHTML='<div class="empty">'+(taskFilter==='done'?'هنوز وظیفهٔ انجام‌شده‌ای ثبت نشده است.':'موردی برای نمایش وجود ندارد.')+'</div>';renderHome();return;}
  $('taskList').innerHTML=rows.map(t=>`<div class="task-item ${t.done?'done':''}" data-id="${esc(t.id)}"><button class="task-check" data-action="toggle" title="تغییر وضعیت">${t.done?'✓':''}</button><div class="task-main"><div class="task-title">${esc(t.title)}</div><div class="task-meta">${t.due_date?'موعد: '+esc(fmtIso(t.due_date)):'بدون موعد'} · ${t.priority==='high'?'اولویت زیاد':t.priority==='low'?'اولویت کم':'اولویت معمولی'}</div></div><span class="priority ${esc(t.priority)}">${t.priority==='high'?'زیاد':t.priority==='low'?'کم':'معمولی'}</span><button class="icon-btn" data-action="edit" title="ویرایش">✎</button><button class="icon-btn" data-action="delete" title="حذف">×</button></div>`).join('');
  renderHome();
}
async function loadTasks(){tasksCache=await api('/api/tasks');renderTasks()}
$('taskForm').addEventListener('submit',async e=>{e.preventDefault();const title=$('taskTitle').value.trim();if(!title)return;const id=$('taskId').value;const body={title,due_date:$('taskDate').value,priority:$('taskPriority').value};try{await api(id?`/api/tasks/${id}`:'/api/tasks',{method:id?'PATCH':'POST',body});resetTaskForm();await loadTasks();notify(id?'تغییرات وظیفه ذخیره شد.':'وظیفه ثبت شد.')}catch(e){notify(e.message,true)}});
$('taskCancel').addEventListener('click',resetTaskForm);
document.querySelectorAll('.filter').forEach(b=>b.addEventListener('click',()=>{taskFilter=b.dataset.filter;document.querySelectorAll('.filter').forEach(x=>x.classList.toggle('active',x===b));renderTasks()}));
$('taskList').addEventListener('click',async e=>{const btn=e.target.closest('[data-action]');if(!btn)return;const row=btn.closest('.task-item');const task=tasksCache.find(t=>t.id===row.dataset.id);if(!task)return;try{
  if(btn.dataset.action==='toggle')await api(`/api/tasks/${task.id}`,{method:'PATCH',body:{done:!task.done}});
  if(btn.dataset.action==='delete'){if(!confirm('این وظیفه حذف شود؟'))return;await api(`/api/tasks/${task.id}`,{method:'DELETE'});}
  if(btn.dataset.action==='edit'){$('taskId').value=task.id;$('taskTitle').value=task.title;$('taskDate').value=task.due_date||'';syncTaskDateButton();$('taskPriority').value=task.priority;$('taskFormTitle').textContent='ویرایش وظیفه';$('taskSave').textContent='ذخیرهٔ تغییرات';$('taskCancel').classList.remove('hidden');$('taskTitle').focus();window.scrollTo({top:0,behavior:'smooth'});return;}
  await loadTasks();
}catch(err){notify(err.message,true)}});

// Weekly schedule: fixed Saturday-to-Friday week, dates displayed in the selected calendar.
function renderSchedule(){
  const week=weekDates();$('scheduleCount').textContent=scheduleCache.length.toLocaleString('fa-IR');
  $('scheduleWeekLabel').textContent=`${fmtDate(week[0],{year:true})} تا ${fmtDate(week[6],{year:true})}`;
  $('scheduleGrid').innerHTML=DAYS.map(([key,label],i)=>{const rows=scheduleCache.filter(x=>x.day===key);const d=week[i];const today=dateKey(d)===dateKey(new Date());return `<div class="day-card ${today?'today':''}"><div class="day-title"><strong>${label}</strong><small>${fmtDate(d,{year:false})}</small></div>${rows.length?rows.map(x=>`<div class="day-entry" data-id="${esc(x.id)}"><strong>${esc(x.title)}</strong><small>${esc(x.start_time||'--:--')}${x.end_time?' تا '+esc(x.end_time):''}${x.location?' · '+esc(x.location):''}</small><div class="entry-actions"><button data-action="edit">ویرایش</button><button data-action="delete">حذف</button></div></div>`).join(''):'<div class="muted tiny">بدون فعالیت</div>'}</div>`}).join('');
  renderHome();
}
async function loadSchedule(){scheduleCache=await api('/api/schedule');renderSchedule()}
function resetScheduleForm(){$('scheduleId').value='';$('scheduleTitle').value='';$('scheduleStart').value='';$('scheduleEnd').value='';$('scheduleLocation').value='';$('scheduleFormTitle').textContent='افزودن فعالیت به برنامه';$('scheduleSave').textContent='ثبت در برنامه';$('scheduleCancel').classList.add('hidden')}
$('scheduleForm').addEventListener('submit',async e=>{e.preventDefault();const id=$('scheduleId').value;const body={day:$('scheduleDay').value,title:$('scheduleTitle').value.trim(),start_time:$('scheduleStart').value,end_time:$('scheduleEnd').value,location:$('scheduleLocation').value};try{await api(id?`/api/schedule/${id}`:'/api/schedule',{method:id?'PATCH':'POST',body});resetScheduleForm();await loadSchedule();notify(id?'تغییرات برنامه ذخیره شد.':'فعالیت به برنامه اضافه شد.')}catch(err){notify(err.message,true)}});
$('scheduleCancel').addEventListener('click',resetScheduleForm);
$('scheduleGrid').addEventListener('click',async e=>{const btn=e.target.closest('[data-action]');if(!btn)return;const entry=btn.closest('.day-entry');const item=scheduleCache.find(x=>x.id===entry?.dataset.id);if(!item)return;
  if(btn.dataset.action==='edit'){$('scheduleId').value=item.id;$('scheduleDay').value=item.day;$('scheduleTitle').value=item.title;$('scheduleStart').value=item.start_time;$('scheduleEnd').value=item.end_time;$('scheduleLocation').value=item.location;$('scheduleFormTitle').textContent='ویرایش فعالیت';$('scheduleSave').textContent='ذخیرهٔ تغییرات';$('scheduleCancel').classList.remove('hidden');$('scheduleTitle').focus();window.scrollTo({top:0,behavior:'smooth'});}
  if(btn.dataset.action==='delete'&&confirm('این فعالیت از برنامه حذف شود؟')){try{await api(`/api/schedule/${item.id}`,{method:'DELETE'});await loadSchedule();notify('فعالیت حذف شد.')}catch(err){notify(err.message,true)}}
});

// ---------------------------------------------------------------------------
// Diagnostic assistants
//
// One engine, one page. The active subject decides which books are offered, which
// system prompt the server uses, and how the labels read. The 7-answer ladder,
// the JSON contract and the stop conditions live in the server prompt and are
// identical for every subject.
// ---------------------------------------------------------------------------
function subjectMeta(){
  return activeSubjectMeta||{subject_id:activeSubject,label:PAGE_TITLES[activeSubject]||'دستیار',icon:'∑',description:'',scope_hint:'',report_label:PAGE_TITLES[activeSubject]||'درس'};
}
function renderSubjectHeader(){
  const meta=subjectMeta();
  if($('diagPageTitle'))$('diagPageTitle').textContent=meta.label;
  if($('diagPageSubtitle'))$('diagPageSubtitle').textContent=meta.description||'تشخیص ریشه‌ای دشواری‌ها بر اساس کتاب‌های انتخاب‌شده و شواهد پاسخ‌ها.';
  if($('diagPageIcon'))$('diagPageIcon').textContent=meta.icon||'∑';
}
function setActiveSubject(id,{keepSession=false}={}){
  if(!id)return;
  const changed=id!==activeSubject;
  activeSubject=id;localStorage.setItem(SUBJECT_KEY,id);
  activeSubjectMeta=subjectsCache.find(s=>s.subject_id===id)||null;
  if(changed&&!keepSession){
    selectedCourses=[];diagnosticId=null;diagnosticSubject=null;
    localStorage.removeItem(DIAG_KEY);localStorage.removeItem(DIAG_SUBJECT_KEY);
    clearDiagnosticState();
  }
  renderSubjectHeader();
}
function setDiagnosticView(view){['diagSetup','diagActive','diagReport'].forEach(id=>$(id).classList.toggle('hidden',id!==view));}
function showDiagnosticError(message){const el=$('diagError');if(!el)return;el.textContent='خطا: '+String(message||'خطای نامشخص');el.classList.remove('hidden');}
function clearDiagnosticError(){const el=$('diagError');if(el){el.textContent='';el.classList.add('hidden');}}
function clearDiagnosticState(){diagnosticId=null;diagnosticSubject=null;localStorage.removeItem(DIAG_KEY);localStorage.removeItem(DIAG_SUBJECT_KEY);diagnosticReportText='';$('diagAnswer').value='';$('diagResumeHint').textContent='';clearDiagnosticError();setDiagnosticView('diagSetup');}
function renderDiagnosticQuestion(data){
  clearDiagnosticError();
  diagnosticId=data.session_id||diagnosticId;
  if(diagnosticId){localStorage.setItem(DIAG_KEY,diagnosticId);localStorage.setItem(DIAG_SUBJECT_KEY,activeSubject);}
  $('diagCounter').textContent=`${Number(data.answered_turns||0).toLocaleString('fa-IR')} از ۷ پاسخ`;
  $('diagProgress').style.width=`${Math.min(100,(Number(data.answered_turns||0)/7)*100)}%`;
  $('diagQuestion').innerHTML=richText(data.next_question||'سؤال بعدی از مدل دریافت نشد.');
  $('diagGuide').innerHTML=richText(data.answer_format||'پاسخت را همراه با مراحل کار بنویس.');
  $('diagNeutral').textContent=data.neutral_message||'';
  $('diagAnswer').value='';
  $('diagSubmit').disabled=false;setDiagnosticView('diagActive');typeset($('diagQuestion'));typeset($('diagGuide'));
}
function reportPlain(report){
  const meta=subjectMeta();
  const head=[report.book||meta.report_label,report.grade,report.track].filter(Boolean).join(' · ');
  const lines=[`گزارش عیب‌یابی — ${head}`,`خلاصه: ${report.summary||''}`,`تعداد پاسخ‌ها: ${report.turns??''}`];
  lines.push('', 'یافته‌ها');
  (Array.isArray(report.findings)?report.findings:[]).forEach((x,i)=>{lines.push(`${i+1}. ${x.skill||x.title||x.name||'یافتهٔ تشخیصی'}${x.topic?` (${x.topic})`:''} — اطمینان: ${x.confidence||'نامشخص'}`);for(const [label,key] of [['شواهد','evidence'],['شواهد مخالف','counterevidence'],['توضیح‌های جایگزین','alternatives']]){const vals=Array.isArray(x[key])?x[key]:x[key]?[x[key]]:[];if(vals.length)lines.push(`   ${label}: ${vals.join('؛ ')}`);}});
  const arr=(label,values)=>{lines.push('',label);(Array.isArray(values)?values:[]).forEach((x,i)=>lines.push(`${i+1}. ${typeof x==='string'?x:(x.title||x.skill||x.name||x.finding||JSON.stringify(x))}`))};
  arr('فصل‌های بررسی‌شده',report.covered_topics);arr('موارد نامشخص',report.unresolved);arr('مباحث بررسی‌نشده',report.not_tested);lines.push('',`محدودیت‌ها: ${report.limitations||''}`);
  const imp=report.improvement;
  if(imp&&typeof imp==='object'){
    lines.push('','حالا برای بهتر شدن:');
    if(imp.headline)lines.push(imp.headline);
    (Array.isArray(imp.targets)?imp.targets:[]).forEach((t,i)=>{
      lines.push('',`${i+1}) ${t.skill||''}`);
      if(t.root_cause)lines.push(`ریشه: ${t.root_cause}`);
      if(t.why)lines.push(`چرا: ${t.why}`);
      const src=[t.book,t.lesson].filter(Boolean).join(' · ');if(src)lines.push(`منبع: ${src}`);
      (Array.isArray(t.steps)?t.steps:[]).forEach((s,j)=>{const a=typeof s==='string'?s:(s.action||'');const m=s&&s.minutes?` (${s.minutes} دقیقه)`:'';lines.push(`  ${j+1}. ${a}${m}`)});
      if(t.success_criterion)lines.push(`معیار موفقیت: ${t.success_criterion}`);
      if(t.next_if_mastered)lines.push(`اگر مسلط شدی: ${t.next_if_mastered}`);
      const nf=t.next_if_failed||t.next_if_not;if(nf)lines.push(`اگر نشد: ${nf}`);
    });
    if(imp.sequence)lines.push('',`ترتیب پیشنهادی: ${imp.sequence}`);
    if(imp.note)lines.push(`یادداشت: ${imp.note}`);
  }
  return lines.join('\n');
}
// --- Learning Improvement Engine (the "حالا برای بهتر شدن" section) ----------
// The server builds this plan once per finished report and caches it inside the
// report itself, so this is only a fetch-and-render when the report is new.
let lastReport=null,lastReportSubject=null;
function renderImprovement(imp){
  const box=$('diagImprovement');if(!box)return;
  if(!imp){box.innerHTML='<h4>حالا برای بهتر شدن</h4><p class="muted">در حال ساخت برنامهٔ تقویت…</p>';return;}
  const targets=Array.isArray(imp.targets)?imp.targets:[];
  if(imp.empty||!targets.length){
    box.innerHTML=`<h4>حالا برای بهتر شدن</h4><p class="muted">${richText(imp.headline||'ضعف تأییدشده‌ای ثبت نشد.')}</p>${imp.note?`<p class="muted tiny">${richText(imp.note)}</p>`:''}`;
    return;
  }
  const cards=targets.map((t,i)=>{
    const steps=(Array.isArray(t.steps)?t.steps:[]).map((s,j)=>{const a=typeof s==='string'?s:(s.action||'');const m=s&&s.minutes?` <span class="muted tiny">${Number(s.minutes).toLocaleString('fa-IR')} دقیقه</span>`:'';return `<li>${richText(a)}${m}</li>`}).join('');
    const src=[t.book,t.lesson].filter(Boolean).map(esc).join(' · ');
    const nf=t.next_if_failed||t.next_if_not;
    const alts=(Array.isArray(t.alternatives)?t.alternatives:[]).map(a=>{const chosen=a.verdict==='انتخاب‌شده';const mins=a.minutes?` <span class="muted tiny">${Number(a.minutes).toLocaleString('fa-IR')} دقیقه</span>`:'';return `<li class="alt-path ${chosen?'chosen':'rejected'}"><span class="alt-verdict">${chosen?'✓ انتخاب‌شده':'✗ رد‌شده'}</span> ${richText(a.path||'')}${mins}${a.reason?`<div class="alt-reason">${richText(a.reason)}</div>`:''}</li>`}).join('');
    const altBlock=alts?`<div class="improvement-alternatives"><strong>مسیرهای بررسی‌شده:</strong><ul class="alt-list">${alts}</ul></div>`:'';
    return `<article class="improvement-card"><div class="finding-heading"><strong>${Number(i+1).toLocaleString('fa-IR')}. ${richText(t.skill||'')}</strong></div>${t.root_cause?`<div class="report-evidence"><strong>ریشه:</strong> ${richText(t.root_cause)}</div>`:''}${t.why?`<div class="report-evidence"><strong>چرا:</strong> ${richText(t.why)}</div>`:''}${src?`<div class="report-evidence"><strong>منبع:</strong> ${src}</div>`:''}${altBlock}${steps?`<ol class="improvement-steps">${steps}</ol>`:''}${t.success_criterion?`<div class="report-evidence"><strong>معیار موفقیت:</strong> ${richText(t.success_criterion)}</div>`:''}${t.next_if_mastered?`<div class="report-evidence"><strong>اگر مسلط شدی:</strong> ${richText(t.next_if_mastered)}</div>`:''}${nf?`<div class="report-evidence"><strong>اگر نشد:</strong> ${richText(nf)}</div>`:''}</article>`;
  }).join('');
  box.innerHTML=`<h4>حالا برای بهتر شدن</h4>${imp.headline?`<p class="improvement-headline">${richText(imp.headline)}</p>`:''}<div class="improvement-list">${cards}</div>${imp.sequence?`<p class="report-evidence"><strong>ترتیب پیشنهادی:</strong> ${richText(imp.sequence)}</p>`:''}${imp.note?`<p class="muted tiny">${richText(imp.note)}</p>`:''}`;
  typeset(box);
}
async function loadImprovement(sessionId,subject){
  if(!sessionId){renderImprovement({empty:true,headline:'برای ساخت برنامهٔ تقویت، ابتدا یک آزمون کامل بده.'});return;}
  renderImprovement(null);
  try{
    const data=await api(`/api/${subject||activeSubject}/diagnostic/${sessionId}/improvement`,{method:'POST',body:{}});
    const imp=data.improvement||(data.report&&data.report.improvement)||null;
    renderImprovement(imp);
    if(imp&&lastReport){lastReport={...lastReport,improvement:imp};diagnosticReportText=reportPlain(lastReport);}
  }catch(err){
    const box=$('diagImprovement');
    if(box)box.innerHTML=`<h4>حالا برای بهتر شدن</h4><p class="muted">ساخت برنامهٔ تقویت ناموفق بود: ${esc(err.message)}</p><button class="btn light" type="button" id="diagImproveRetry">تلاش دوباره</button>`;
    const btn=$('diagImproveRetry');if(btn)btn.addEventListener('click',()=>loadImprovement(sessionId,subject));
  }
}
function renderDiagnosticReport(report){
  clearDiagnosticError();
  const meta=subjectMeta();
  const sessionId=diagnosticId;
  const sessionSubject=activeSubject;
  const findings=Array.isArray(report.findings)?report.findings:[];
  const plainList=(items)=>Array.isArray(items)&&items.length?`<ul>${items.map(x=>`<li>${typeof x==='string'?richText(x):richText(x.title||x.skill||x.name||x.finding||JSON.stringify(x))}</li>`).join('')}</ul>`:'<p class="muted">موردی ثبت نشده است.</p>';
  const evidenceLine=(label,values)=>Array.isArray(values)&&values.length?`<div class="report-evidence"><strong>${label}:</strong> ${richText(values.join('؛ '))}</div>`:'';
  const findingList=findings.length?`<div class="finding-list">${findings.map(x=>`<article class="finding-card"><div class="finding-heading"><strong>${richText(x.skill||x.title||x.name||'یافتهٔ تشخیصی')}</strong><span>${richText(x.confidence||'اطمینان نامشخص')}</span></div>${x.topic?`<div class="report-evidence"><strong>مبحث:</strong> ${richText(x.topic)}</div>`:''}${evidenceLine('شواهد',x.evidence)}${evidenceLine('شواهد مخالف',x.counterevidence)}${evidenceLine('توضیح‌های جایگزین',x.alternatives)}</article>`).join('')}</div>`:'<p class="muted">یافته‌ای با شواهد کافی ثبت نشد.</p>';
  const bookTitles=Array.isArray(report.books)&&report.books.length?report.books.map(b=>b.title).join(' · '):report.book;
  const metaLine=[bookTitles||meta.report_label,report.grade,report.track].filter(Boolean).map(esc).join(' · ');
  $('diagReportBody').innerHTML=`<div class="report-summary">${richText(report.summary||'گزارش آماده شد.')}</div><div class="report-meta">تعداد پاسخ‌ها: ${Number(report.turns||0).toLocaleString('fa-IR')}${metaLine?` · ${metaLine}`:''}</div><h4>یافته‌های تشخیصی</h4>${findingList}<h4>فصل‌های بررسی‌شده</h4>${plainList(report.covered_topics)}<h4>موارد نامشخص</h4>${plainList(report.unresolved)}<h4>مباحث بررسی‌نشده</h4>${plainList(report.not_tested)}<div class="report-limit"><strong>محدودیت گزارش:</strong> ${richText(report.limitations||'این گزارش فقط بر پایهٔ شواهد همین آزمون است.')}</div>`;
  diagnosticReportText=reportPlain(report);
  lastReport=report;lastReportSubject=sessionSubject;
  if(report&&report.improvement)renderImprovement(report.improvement);else renderImprovement(null);
  diagnosticId=null;diagnosticSubject=null;localStorage.removeItem(DIAG_KEY);localStorage.removeItem(DIAG_SUBJECT_KEY);setDiagnosticView('diagReport');typeset($('diagReportBody'));
  if(!(report&&report.improvement))loadImprovement(sessionId,sessionSubject);
}
function syncStartButton(){const btn=$('diagStart');if(btn)btn.disabled=!selectedCourses.length||selectedCourses.length>MAX_BOOKS;}
function renderCourseCount(){
  if($('coursePickCount'))$('coursePickCount').textContent=`${selectedCourses.length.toLocaleString('fa-IR')} از ${MAX_BOOKS.toLocaleString('fa-IR')} کتاب انتخاب شده`;
  document.querySelectorAll('#courseSelect input[data-course]').forEach(input=>{
    const box=input.closest('.course-option');
    if(box)box.classList.toggle('selected',input.checked);
    input.disabled=!input.checked&&selectedCourses.length>=MAX_BOOKS;
  });
  syncStartButton();
}
function onCourseToggle(e){
  const id=e.target.dataset.course;
  const course=diagnosticCourseList.find(c=>c.course_id===id);
  if(!course){e.target.checked=false;return;}
  if(e.target.checked){
    if(selectedCourses.length>=MAX_BOOKS){e.target.checked=false;notify(`حداکثر ${MAX_BOOKS} کتاب را می‌توانی در یک آزمون انتخاب کنی.`,true);return;}
    if(!selectedCourses.some(x=>x.course_id===id))selectedCourses.push(course);
  }else{
    selectedCourses=selectedCourses.filter(x=>x.course_id!==id);
  }
  renderCourseCount();
}
async function startDiagnostic(){
  $('diagStart').disabled=true;
  try{
    if(!selectedCourses.length)throw new Error('حداقل یک کتاب را برای آزمون انتخاب کن.');
    const course_ids=selectedCourses.map(c=>c.course_id);
    const data=await api(`/api/${activeSubject}/diagnostic/start`,{method:'POST',body:{course_ids,excluded_topics:$('excludedTopics').value.trim()}});
    diagnosticId=data.session_id||null;
    if(data.status==='complete')renderDiagnosticReport(data.report||{});else renderDiagnosticQuestion(data);
    notify('آزمون تشخیصی آغاز شد.');
  }
  catch(e){showDiagnosticError(e.message)}finally{syncStartButton()}
}
$('diagStart').addEventListener('click',startDiagnostic);
$('diagAnswerForm').addEventListener('submit',async e=>{
  e.preventDefault();if(!diagnosticId){notify('نشست آزمون پیدا نشد؛ آزمون تازه‌ای شروع کن.',true);return;}
  const answer=$('diagAnswer').value.trim();if(!answer){notify('پاسخت را بنویس.',true);return;}
  $('diagSubmit').disabled=true;
  try{const data=await api(`/api/${activeSubject}/diagnostic/${diagnosticId}/answer`,{method:'POST',body:{answer}});if(data.status==='complete')renderDiagnosticReport(data.report||{});else renderDiagnosticQuestion(data);}
  catch(err){showDiagnosticError(err.message)}finally{$('diagSubmit').disabled=false}
});
$('diagStop').addEventListener('click',async()=>{if(!diagnosticId)return;if(!confirm('آزمون اکنون پایان یابد و بر اساس شواهد فعلی گزارش ساخته شود؟'))return;$('diagStop').disabled=true;try{const data=await api(`/api/${activeSubject}/diagnostic/${diagnosticId}/stop`,{method:'POST',body:{}});renderDiagnosticReport(data.report||{});}catch(e){showDiagnosticError(e.message)}finally{$('diagStop').disabled=false}});
$('diagNew').addEventListener('click',()=>{clearDiagnosticState();$('excludedTopics').focus()});
$('diagCopy').addEventListener('click',async()=>{try{await navigator.clipboard.writeText(diagnosticReportText);notify('گزارش کپی شد.')}catch(_){notify('دسترسی به کلیپ‌بورد ممکن نیست؛ متن گزارش را انتخاب و کپی کن.',true)}});
async function resumeDiagnostic(){
  if(!diagnosticId)return;
  const subject=diagnosticSubject||activeSubject;
  try{
    const data=await api(`/api/${subject}/diagnostic/${diagnosticId}`);
    if(subject!==activeSubject){setActiveSubject(subject,{keepSession:true});renderSubjectHeader();await loadSubjectCourses();}
    if(data.status==='complete')renderDiagnosticReport(data.report||{});
    else{renderDiagnosticQuestion(data);$('diagResumeHint').textContent='یک آزمون ناتمام پیدا شد و می‌توانی ادامه‌اش بدهی.';}
  }
  catch(err){clearDiagnosticState();}
}

async function loadSubjects(){
  try{
    const data=await api('/api/subjects');
    subjectsCache=Array.isArray(data.subjects)?data.subjects:[];
    MAX_BOOKS=Number(data.max_books)||3;
    subjectsCache.forEach(s=>{SUBJECT_PAGES[s.subject_id]='diagnostic';PAGE_TITLES[s.subject_id]=s.label;});
    if(!subjectsCache.some(s=>s.subject_id===activeSubject))activeSubject=data.default||'math';
    activeSubjectMeta=subjectsCache.find(s=>s.subject_id===activeSubject)||null;
    renderSubjectNav();
  }catch(_){}
}
function renderSubjectNav(){
  const nav=$('subjectNav');
  if(nav){
    const existing=new Set([...nav.querySelectorAll('[data-page]')].map(b=>b.dataset.page));
    subjectsCache.forEach(s=>{
      if(existing.has(s.subject_id))return;
      const b=document.createElement('button');
      b.className='nav';b.dataset.page=s.subject_id;
      b.innerHTML=`<span>${esc(s.icon||'•')}</span> ${esc(s.label)}`;
      nav.appendChild(b);
    });
  }
  const grid=document.querySelector('.home-grid');
  if(grid){
    const have=new Set([...grid.querySelectorAll('[data-home-page]')].map(b=>b.dataset.homePage));
    subjectsCache.forEach(s=>{
      if(have.has(s.subject_id))return;
      const b=document.createElement('button');
      b.className='home-card';b.dataset.homePage=s.subject_id;
      b.innerHTML=`<span class="home-icon">${esc(s.icon||'•')}</span><strong>${esc(s.label)}</strong><small>${esc(s.description||'')}</small><span class="home-metric"><b>۷</b><small>پاسخ در هر آزمون</small></span>`;
      grid.appendChild(b);
    });
  }
  bindNav();
}
async function loadSubjectCourses(){
  const box=$('courseSelect');
  if(!box)return;
  box.innerHTML='<p class="muted tiny">در حال دریافت فهرست کتاب‌ها…</p>';
  $('diagStart').disabled=true;
  try{
    const data=await api(`/api/${activeSubject}/courses`);
    MAX_BOOKS=Number(data.max_books)||MAX_BOOKS;
    if(data.subject)activeSubjectMeta=data.subject;
    diagnosticCourseList=Array.isArray(data.courses)?data.courses:[];
    // Drop any remembered selection that no longer belongs to this subject.
    const allowed=new Set(diagnosticCourseList.map(c=>c.course_id));
    selectedCourses=selectedCourses.filter(c=>allowed.has(c.course_id));
    const isAdmin=currentUser?.role==='admin';
    const meta=subjectMeta();
    $('studentPathBadge').textContent=isAdmin?'همهٔ کتاب‌ها':`${data.grade_label} · ${data.track_label}`;
    $('studentPathText').textContent=isAdmin?`مدیر · دسترسی کامل به ${diagnosticCourseList.length.toLocaleString('fa-IR')} کتاب`:`${data.grade_label} · ${data.track_label}`;
    $('studentPathHeading').textContent=isAdmin?'دسترسی مدیر به موتور عیب‌یاب':'مسیر آموزشی شما';
    if(!diagnosticCourseList.length){
      box.innerHTML='<p class="muted tiny">هنوز درسی برای پایه و رشتهٔ تو در دسترس نیست. اگر پایه یا رشته‌ات تعیین نشده، آن را در صفحهٔ خانه کامل کن.</p>';
      $('diagStart').disabled=true;
      $('studentPathHint').textContent='فهرست کتاب‌ها بارگذاری نشد.';
      renderCourseCount();
      return;
    }
    box.innerHTML=diagnosticCourseList.map(c=>{
      const on=selectedCourses.some(x=>x.course_id===c.course_id);
      const label=`${c.grade_label} · ${c.title} · کد ${c.book_code}${c.track_label?` · ${c.track_label}`:''}`;
      return `<label class="course-option${on?' selected':''}"><input type="checkbox" data-course="${esc(c.course_id)}"${on?' checked':''}><span>${esc(label)}</span></label>`;
    }).join('');
    box.querySelectorAll('input[data-course]').forEach(input=>input.addEventListener('change',onCourseToggle));
    $('courseSelectHint').textContent=isAdmin
      ?`می‌توانی تا ${MAX_BOOKS.toLocaleString('fa-IR')} کتاب را با هم انتخاب کنی؛ محدودهٔ سؤال‌ها همان مجموعه است.`
      :`کتاب‌های رشتهٔ تو تا پایه‌ات نمایش داده می‌شوند — پایه‌های پایین‌تر همان رشته هم شامل می‌شود؛ تا ${MAX_BOOKS.toLocaleString('fa-IR')} کتاب قابل انتخاب است.`;
    $('studentPathHint').textContent=isAdmin?`${diagnosticCourseList.length.toLocaleString('fa-IR')} کتاب قابل انتخاب برای مدیر.`:`${diagnosticCourseList.length.toLocaleString('fa-IR')} کتاب از رشتهٔ شما تا پایهٔ شما.`;
    renderCourseCount();
  }catch(e){
    box.innerHTML='<p class="muted tiny">خطا در دریافت فهرست کتاب‌ها</p>';
    $('diagStart').disabled=true;
    $('studentPathHint').textContent=e.message;
  }
}

// Shared AI provider settings (admin only)
async function loadSettings(){
  try{
    const d=await api('/api/settings');
    $('primaryProvider').value=d.primary_provider||'openrouter';
    $('openrouterModel').value=d.openrouter_model_is_default?'':(d.openrouter_model||'');
    $('deepseekModel').value=d.deepseek_model_is_default?'':(d.deepseek_model||'');
    $('keyState').textContent=d.any_api_key_configured?'حداقل یک کلید ذخیره شده':'بدون کلید';
    $('openrouterKeyState').textContent=d.openrouter_api_key_configured?'وضعیت: کلید ذخیره شده':'وضعیت: بدون کلید';
    $('deepseekKeyState').textContent=d.deepseek_api_key_configured?'وضعیت: کلید ذخیره شده':'وضعیت: بدون کلید';
  }catch(e){status('settingsStatus',e.message,true)}
}
$('settingsForm').addEventListener('submit',async e=>{
  e.preventDefault();
  try{
    const d=await api('/api/settings',{method:'POST',body:{
      primary_provider:$('primaryProvider').value,
      openrouter_api_key:$('openrouterApiKey').value.trim(),
      deepseek_api_key:$('deepseekApiKey').value.trim(),
      openrouter_model:$('openrouterModel').value.trim(),
      deepseek_model:$('deepseekModel').value.trim(),
      clear_openrouter_key:$('clearOpenRouterKey').checked,
      clear_deepseek_key:$('clearDeepSeekKey').checked
    }});
    $('openrouterApiKey').value='';$('deepseekApiKey').value='';
    $('clearOpenRouterKey').checked=false;$('clearDeepSeekKey').checked=false;
    $('keyState').textContent=d.any_api_key_configured?'حداقل یک کلید ذخیره شده':'بدون کلید';
    await loadSettings();
    status('settingsStatus',`تنظیمات سراسری ذخیره شد. سرویس فعال برای همه: ${d.provider} · مدل: ${d.model}`);
    await refreshHealth();
  }catch(err){status('settingsStatus',err.message,true)}
});
$('testConnection').addEventListener('click',async()=>{
  $('testConnection').disabled=true;status('settingsStatus','در حال آزمایش اتصال سرویس فعال…');
  try{const d=await api('/api/test',{method:'POST',body:{}});status('settingsStatus',`${d.message} مدل پاسخ‌دهنده: ${d.model} · پاسخ: ${d.response}`);await refreshHealth();}
  catch(e){status('settingsStatus',e.message,true)}
  finally{$('testConnection').disabled=false}
});

// پایه/رشتهٔ دانش‌آموز: پنل خانه برای تکمیل (کاربران قدیمی بدون پایه/رشته)
// و ویرایش حساب خودشان. مدیر (VIP) این پنل را نمی‌بیند.
let profileOptions=null;
function fillProfileTracks(grade,keep){
  const sel=$('profileTrack');if(!sel)return;
  sel.innerHTML='';
  if(!profileOptions||!grade){sel.disabled=true;sel.innerHTML='<option value="">ابتدا پایه را انتخاب کن</option>';return;}
  sel.innerHTML='<option value="">رشته را انتخاب کن</option>'+profileOptions.tracks.map(t=>`<option value="${esc(t.value)}">${esc(t.label)}</option>`).join('');
  sel.disabled=false;
  sel.value=(keep&&profileOptions.tracks.some(t=>t.value===keep))?keep:'';
}
async function loadProfilePanel(){
  const panel=$('profilePanel');if(!panel||!currentUser)return;
  if(currentUser.role==='admin'){panel.classList.add('hidden');return;}
  try{
    if(!profileOptions)profileOptions=await api('/api/auth/options');
    const gradeSel=$('profileGrade'),trackSel=$('profileTrack');
    gradeSel.innerHTML='<option value="">پایه را انتخاب کن</option>'+profileOptions.grades.map(g=>`<option value="${esc(g.value)}">${esc(g.label)}</option>`).join('');
    gradeSel.value=currentUser.grade||'';
    fillProfileTracks(gradeSel.value,currentUser.track||'');
    const needed=!!currentUser.profile_needed||!currentUser.grade||!currentUser.track;
    $('profileHeading').textContent=needed?'پایه و رشته‌ات را کامل کن':'پایه و رشتهٔ تحصیلی';
    $('profileIntro').textContent=needed
      ?'برای ساخت آزمون، ابتدا پایه و رشتهٔ تحصیلی‌ات را انتخاب کن. کتاب‌های مناسب خودت — و پایه‌های پایین‌تر همان رشته — برایت نمایش داده می‌شود.'
      :'پایه و رشتهٔ تحصیلی‌ات روی حساب ذخیره می‌شود و کتاب‌های مجاز بر اساس آن نمایش داده می‌شود — رشتهٔ خودت تا پایه‌ات، شامل پایه‌های پایین‌تر همان رشته.';
    panel.classList.remove('hidden');
  }catch(e){/* panel stays hidden on error; diagnostic start still guards server-side */}
}
$('profileGrade')?.addEventListener('change',e=>{fillProfileTracks(e.target.value,null);$('profileStatus').classList.add('hidden');});
$('profileTrack')?.addEventListener('change',()=>$('profileStatus').classList.add('hidden'));
$('profileForm')?.addEventListener('submit',async e=>{
  e.preventDefault();
  const grade=$('profileGrade').value,track=$('profileTrack').value;
  if(!grade||!track){status('profileStatus','پایه و رشتهٔ تحصیلی را انتخاب کن.',true);return;}
  try{
    const saved=await api('/api/auth/profile',{method:'POST',body:{grade,track}});
    currentUser.grade=saved.grade;currentUser.track=saved.track;currentUser.profile_needed=false;
    status('profileStatus','پایه و رشته ذخیره شد. حالا کتاب‌های مجازت نمایش داده می‌شود.');
    await loadSubjectCourses();
  }catch(err){status('profileStatus',err.message,true);}
});

async function showLoggedIn(user){
  currentUser=user;
  SETTINGS_KEY='sddesk.display.v1.'+user.id;
  DIAG_KEY='sddesk.activeDiagnostic.'+user.id;
  DIAG_SUBJECT_KEY='sddesk.activeDiagnosticSubject.'+user.id;
  SUBJECT_KEY='sddesk.activeSubject.'+user.id;
  activeSubject=localStorage.getItem(SUBJECT_KEY)||'math';
  diagnosticId=localStorage.getItem(DIAG_KEY)||null;
  diagnosticSubject=localStorage.getItem(DIAG_SUBJECT_KEY)||null;
  selectedCourses=[];
  applyDisplaySettings();
  $('providerSettingsPanel').classList.toggle('hidden',user.role!=='admin');
  $('loginScreen').classList.add('hidden');
  $('userChip').textContent=`${user.display_name} · ${user.email}`;
  $('adminNav').classList.toggle('hidden',user.role!=='admin');
  if(user.role==='admin')$('userChip').title='مدیر سیستم';
  await Promise.all([loadTasks(),loadSchedule(),refreshHealth()]);
  await loadProfilePanel();
  await loadSubjects();
  if(user.role==='admin'){await loadSettings();await loadAdminUsers();}
  renderSubjectHeader();
  await loadSubjectCourses();
  if(user.role==='admin')await loadAdminDiagnostics();
  renderHome();
  await resumeDiagnostic();
}
$('loginForm').addEventListener('submit',async e=>{e.preventDefault();$('loginSubmit').disabled=true;$('loginError').classList.add('hidden');try{const d=await api('/api/auth/login',{method:'POST',body:{email:$('loginEmail').value.trim(),password:$('loginPassword').value}});$('loginPassword').value='';await showLoggedIn(d.user);}catch(err){$('loginError').textContent=err.message;$('loginError').classList.remove('hidden');}finally{$('loginSubmit').disabled=false;}});
$('logoutBtn').addEventListener('click',async()=>{try{await api('/api/auth/logout',{method:'POST',body:{}});}catch(_){}currentUser=null;diagnosticId=null;diagnosticSubject=null;selectedCourses=[];localStorage.removeItem(DIAG_KEY);localStorage.removeItem(DIAG_SUBJECT_KEY);$('loginScreen').classList.remove('hidden');$('loginEmail').value='';$('loginPassword').value='';$('adminNav').classList.add('hidden');});
// ثبت‌نام: دکمهٔ ثبت‌نام در کارت ورود، کاربر را به صفحهٔ ثبت‌نام می‌فرستد.
const registerBtn=document.getElementById('registerBtn');
if(registerBtn){registerBtn.addEventListener('click',()=>{window.location.href='/register';});}
async function loadAdminUsers(){
  try{
    const users=await api('/api/admin/users');
    $('adminUserCount').textContent=users.length.toLocaleString('fa-IR');
    const gradeOptions=(selected)=>[['10','دهم'],['11','یازدهم'],['12','دوازدهم']].map(([v,l])=>`<option value="${v}" ${String(selected)===v?'selected':''}>${l}</option>`).join('');
    const trackOptions=(selected)=>[['humanities','علوم انسانی'],['experimental','علوم تجربی'],['math_physics','ریاضی‌فیزیک']].map(([v,l])=>`<option value="${v}" ${selected===v?'selected':''}>${l}</option>`).join('');
    $('adminUsersList').innerHTML=users.map(u=>`<div class="admin-user" data-user-id="${esc(u.id)}"><div class="admin-user-main"><strong>${esc(u.display_name)}</strong><small>${esc(u.email)} · ${u.role==='admin'?'مدیر':'دانش‌آموز'} · ایجاد ${esc(String(u.created_at||'').slice(0,10))}</small></div>${u.role!=='admin'?`<div class="admin-user-path"><div><label>پایه</label><select data-path-grade>${gradeOptions(u.grade||'10')}</select></div><div><label>رشته</label><select data-path-track>${trackOptions(u.track||'humanities')}</select></div><button class="btn primary" data-user-action="save-path" type="button">ذخیرهٔ مسیر</button></div>`:''}<div class="admin-user-actions"><span class="user-state ${u.active?'':'off'}">${u.active?'فعال':'غیرفعال'}</span>${u.role!=='admin'?`<button class="btn light" data-user-action="toggle" type="button">${u.active?'غیرفعال‌کردن':'فعال‌کردن'}</button><button class="btn light" data-user-action="password" type="button">تغییر گذرواژه</button>`:''}</div></div>`).join('')||'<div class="empty">کاربری ثبت نشده است.</div>';
  }catch(e){$('adminUsersList').textContent=e.message;}
}

const ADMIN_EVENT_LABELS={question:'سؤال',answer:'پاسخ دانش‌آموز',report:'گزارش نهایی',improvement:'برنامهٔ بهبود'};
function adminSubjectLabel(id){
  const found=subjectsCache.find(s=>s.subject_id===id);
  return found?.label||id||'درس نامشخص';
}
function adminDateLabel(value){
  return String(value||'').replace('T',' ').replace(/[+]00:00$/,' UTC').slice(0,23);
}
function renderAdminDiagnostics(){
  const query=($('adminDiagnosticsSearch').value||'').trim().toLowerCase();
  const rows=adminDiagnosticsCache.filter(d=>{
    const haystack=[d.student_name,d.student_email,adminSubjectLabel(d.subject_id),d.status].join(' ').toLowerCase();
    return !query||haystack.includes(query);
  });
  $('adminDiagnosticsCount').textContent=`نمایش ${rows.length.toLocaleString('fa-IR')} آزمون از ${adminDiagnosticsCache.length.toLocaleString('fa-IR')} آزمون اخیر`;
  $('adminDiagnosticsList').innerHTML=rows.map(d=>{
    const grade=({'10':'دهم','11':'یازدهم','12':'دوازدهم'})[String(d.grade)]||'—';
    const track=({humanities:'علوم انسانی',experimental:'علوم تجربی',math_physics:'ریاضی‌فیزیک'})[d.track]||'—';
    const state=d.status==='complete'?'پایان‌یافته':'در حال اجرا';
    return `<div class="admin-user">
      <div class="admin-user-main">
        <strong>${esc(d.student_name||'کاربر حذف‌شده')} · ${esc(adminSubjectLabel(d.subject_id))}</strong>
        <small>${esc(d.student_email||'')} · ${esc(grade)} · ${esc(track)} · ${esc(state)} · ${Number(d.turns||0).toLocaleString('fa-IR')} پاسخ · ${esc(adminDateLabel(d.created_at))}</small>
      </div>
      <div class="admin-user-actions">
        <button class="btn primary" type="button" data-open-diagnostic="${esc(d.id)}">مشاهدهٔ سؤال‌ها و پاسخ‌ها</button>
      </div>
    </div>`;
  }).join('')||'<div class="empty">آزمونی مطابق جست‌وجو پیدا نشد.</div>';
}
async function loadAdminDiagnostics(){
  try{
    const rows=await api('/api/admin/diagnostics');
    adminDiagnosticsCache=Array.isArray(rows)?rows:[];
    renderAdminDiagnostics();
  }catch(e){
    $('adminDiagnosticsList').textContent=e.message;
    $('adminDiagnosticsCount').textContent='دریافت سوابق ناموفق بود';
  }
}
function renderAdminEvent(event){
  const payload=event.payload||{};
  const label=ADMIN_EVENT_LABELS[event.event_type]||'رویداد آزمون';
  const turn=event.turn_index?` · نوبت ${Number(event.turn_index).toLocaleString('fa-IR')}`:'';
  let primary='';
  if(event.event_type==='question')primary=payload.question||'';
  else if(event.event_type==='answer')primary=payload.answer||'';
  else if(event.event_type==='report')primary=payload.report?.summary||'گزارش نهایی ثبت‌شده.';
  else if(event.event_type==='improvement')primary=payload.improvement?.summary||'برنامهٔ تقویت ثبت‌شده.';
  const fullPayload=esc(JSON.stringify(payload,null,2));
  return `<article class="admin-event">
    <div class="admin-event-head"><strong>${esc(label+turn)}</strong><small>${esc(adminDateLabel(event.created_at))}</small></div>
    ${primary? `<div class="admin-event-content">${richText(primary)}</div>`:''}
    <details><summary>نمایش داده‌های کامل این رویداد</summary><pre>${fullPayload}</pre></details>
  </article>`;
}
async function openAdminDiagnostic(diagnosticId){
  const panel=$('adminDiagnosticHistoryPanel');
  panel.classList.remove('hidden');
  $('adminDiagnosticHistoryTitle').textContent='در حال دریافت سابقه…';
  $('adminDiagnosticHistoryMeta').textContent='';
  $('adminDiagnosticHistoryBody').innerHTML='<div class="empty">در حال دریافت رویدادهای آزمون…</div>';
  try{
    const data=await api(`/api/admin/diagnostics/${encodeURIComponent(diagnosticId)}/history`);
    $('adminDiagnosticHistoryTitle').textContent=`سابقهٔ ${data.student_name} · ${adminSubjectLabel(data.subject_id)}`;
    const grade=({'10':'دهم','11':'یازدهم','12':'دوازدهم'})[String(data.grade)]||'—';
    const track=({humanities:'علوم انسانی',experimental:'علوم تجربی',math_physics:'ریاضی‌فیزیک'})[data.track]||'—';
    const state=data.status==='complete'?'پایان‌یافته':'در حال اجرا';
    $('adminDiagnosticHistoryMeta').textContent=`${data.student_email} · ${grade} · ${track} · ${state} · ${Number(data.answered_turns||0).toLocaleString('fa-IR')} پاسخ · شروع: ${adminDateLabel(data.created_at)}`;
    const events=Array.isArray(data.events)?data.events:[];
    $('adminDiagnosticHistoryBody').innerHTML=events.map(renderAdminEvent).join('')||'<div class="empty">برای این آزمون رویدادی ثبت نشده است.</div>';
  }catch(e){
    $('adminDiagnosticHistoryTitle').textContent='دریافت سابقه ناموفق بود';
    $('adminDiagnosticHistoryBody').textContent=e.message;
  }
  panel.scrollIntoView({behavior:'smooth',block:'start'});
}
$('adminDiagnosticsSearch').addEventListener('input',renderAdminDiagnostics);
$('refreshDiagnostics').addEventListener('click',loadAdminDiagnostics);
$('adminDiagnosticsList').addEventListener('click',e=>{
  const button=e.target.closest('[data-open-diagnostic]');
  if(button)openAdminDiagnostic(button.dataset.openDiagnostic);
});
$('closeAdminDiagnosticHistory').addEventListener('click',()=>$('adminDiagnosticHistoryPanel').classList.add('hidden'));

$('adminCreateForm').addEventListener('submit',async e=>{
  e.preventDefault();
  try{
    await api('/api/admin/users',{method:'POST',body:{display_name:$('newUserName').value.trim(),email:$('newUserEmail').value.trim(),password:$('newUserPassword').value,grade:$('newUserGrade').value,track:$('newUserTrack').value}});
    $('newUserName').value='';$('newUserEmail').value='';$('newUserPassword').value='Danesh@1405';
    $('adminCreateStatus').textContent='حساب ساخته شد و مسیر آموزشی برای آن ثبت شد.';await loadAdminUsers();
  }catch(err){$('adminCreateStatus').textContent=err.message;}
});
$('refreshUsers').addEventListener('click',loadAdminUsers);
$('adminUsersList').addEventListener('click',async e=>{
  const b=e.target.closest('[data-user-action]');if(!b)return;
  const row=b.closest('.admin-user'),id=row.dataset.userId;
  try{
    if(b.dataset.userAction==='toggle'){
      const active=row.querySelector('.user-state').textContent.trim()==='غیرفعال';
      await api(`/api/admin/users/${id}`,{method:'PATCH',body:{active}});
    }else if(b.dataset.userAction==='save-path'){
      const grade=row.querySelector('[data-path-grade]').value,track=row.querySelector('[data-path-track]').value;
      await api(`/api/admin/users/${id}`,{method:'PATCH',body:{grade,track}});
      notify('مسیر آموزشی دانش‌آموز ذخیره شد.');
    }else{
      const password=prompt('گذرواژهٔ جدید (حداقل ۸ نویسه):');if(password===null)return;
      if(password.length<8){notify('گذرواژه باید حداقل ۸ نویسه باشد.',true);return;}
      await api(`/api/admin/users/${id}`,{method:'PATCH',body:{password}});
    }
    await loadAdminUsers();
  }catch(err){notify(err.message,true);}
});
async function init(){
  applyDisplaySettings();
  $('homeDate').textContent=fmtDateLong(new Date());
  try{const auth=await api('/api/auth/me');if(auth.authenticated){await showLoggedIn(auth.user);}else{$('loginScreen').classList.remove('hidden');}}catch(e){$('loginError').textContent=e.message;$('loginError').classList.remove('hidden');}
}
init();
