'use strict';
const $ = selector => document.querySelector(selector);
const data = JSON.parse($('#lesson').textContent);
const {history: changes, flows, tracks, meta} = data;
let map=data.system || data.map;
const pad = n => String(n).padStart(2, '0');
const esc = value => String(value).replace(/[&<>"']/g, c => ({
  '&':'&amp;', '<':'&lt;', '>':'&gt;', '"':'&quot;', "'":'&#39;'
})[c]);
const paths = {
  book:'M12 6C9 4 6 4 2 5v14c4-1 7-1 10 1 3-2 6-2 10-1V5c-4-1-7-1-10 1v14',
  git:'M6 3v12m0 0a3 3 0 1 1 0 6 3 3 0 1 1 0-6Zm0 0c0-5 12 0 12-7m0 0a3 3 0 1 1 0-6 3 3 0 1 1 0 6Z',
  map:'M9 2h6v6H9zM2 16h6v6H2zM16 16h6v6h-6zM12 8v4m-7 4v-4h14v4',
  history:'M3 4v5h5M3 9a9 9 0 1 1 1 9M12 7v5l3 2',
  run:'M6 4l14 8-14 8Z',right:'M4 12h16m-6-6 6 6-6 6',left:'M20 12H4m6-6-6 6 6 6',
  quiz:'M7 3H4v18h16V3h-3M8 2h8v4H8zM8 13l3 3 5-6',
  clock:'M22 12a10 10 0 1 1-20 0 10 10 0 1 1 20 0M12 6v6l4 2',
  filter:'M3 4h18l-7 8v6l-4 2v-8Z',
  file:'M5 3h9l5 5v13H5zM13 3v6h6M9 13h6m-6 4h4',
  lock:'M5 10h14v11H5zM8 10V7a4 4 0 0 1 8 0v3m-4 4v3',
  store:'M3 6a9 3 0 1 1 18 0 9 3 0 1 1-18 0V18a9 3 0 0 0 18 0V6M3 12a9 3 0 0 0 18 0',
  info:'M22 12a10 10 0 1 1-20 0 10 10 0 1 1 20 0M12 11v5m0-9v.5',
  code:'m8 6-6 6 6 6m8-12 6 6-6 6M14 4l-4 16', check:'m5 12 4 4L19 6',
  close:'m6 6 12 12m0-12L6 18'
};
function icon(name, size=17) {
  return `<svg aria-hidden="true" width="${size}" height="${size}" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="${Object.hasOwn(paths,name) ? paths[name] : paths.code}"/></svg>`;
}
function btn(action, label, cls='', active, disabled=false) {
  return `<button data-do="${action}" class="${cls}" ${active===undefined?'':'aria-current="'+active+'"'} ${disabled?'disabled':''}>${label}</button>`;
}
function link(url, text) {
  return `<a href="${esc(url)}" target="_blank" rel="noreferrer noopener">${esc(text)} ↗</a>`;
}
function highlight(line) {
  const parts = line.split(/(#[^\n]*|"[^"]*"|'[^']*'|\b(?:if|elif|else|for|while|return|break|raise|try|except|finally|True|False|None|def|or|and|in|with|not|as|is|const|let|function|await|async|yield|import|from|continue|class)\b)/g);
  return parts.map((part,i) => {
    const s = esc(part);
    if (i%2 === 0) return s;
    if (part[0]==='#') return '<span class="comment">'+s+'</span>';
    return /^['"]/.test(part) ? '<em>'+s+'</em>' : '<b>'+s+'</b>';
  }).join('');
}
function editor(c, observed=false) {
  const sha = c.rev;
  const url = meta.github && sha && !c.changed ?
    meta.github+'/blob/'+sha+'/'+c.path.split('/').map(encodeURIComponent).join('/')+'#L'+c.line : '';
  const range = 'L'+c.line+(c.lines.length>1?'–'+(c.line+c.lines.length-1):'');
  return `<section class="editor"><header><span>${esc(c.path)}${c.changed?' · 작업 중':''}</span>
    ${url?link(url,range):range}</header><div class="source" tabindex="0">${c.lines.map((s,i)=>
    `<div class="line${observed && !i?' observed':''}"><i>${c.line+i}</i><span>${highlight(s)}</span></div>`).join('')}</div></section>`;
}
/*ATLAS*/
const tabs = [['map','구조 지도',map],['history','변경 이력',changes],['run','실행 추적',flows],['quiz','이해 점검',tracks]];
if(data.atlas) {
  document.body.classList.add('has-atlas');
  tabs.push(['code','서비스 연결',components],['file','화면 찾기',screens]);
  tabs[0]=['map','전체 지도',routes];
  tabs[2][1]='데이터 추적';
}
let tab=0, node=0, change=changes.length-1, flow=0, step=0, track=0;
const key='trillion-coach-'+data.id;
const blank = t => ({pos:t.levels.length-1, mode:'check', log:[], draft:''});
let progress=tracks.map(blank), saved=true;
function persist() {
  try { localStorage.setItem(key,JSON.stringify(progress)); }
  catch { saved=false; }
  $('footer').innerHTML=icon(saved?'lock':'info',14)+(saved?'학습 기록은 이 브라우저에 저장됩니다.':'브라우저가 저장을 차단했습니다. 닫기 전에 코칭 기록을 복사하세요.');
}
try {
  const existing=JSON.parse(localStorage.getItem(key));
  if (Array.isArray(existing) && existing.length===tracks.length) progress=existing;
} catch { saved=false; }
persist();
function structure() {
  const n=map[node];
  const selector=data.system?'<div class="selector">'+btn('scope:0','시스템 전체','',map===data.system)+btn('scope:1','구현 단계','',map===data.map)+'</div>':'<h3>전체 흐름</h3>';
  return `<section class="panel board">
    <div class="row">${selector}<span class="subtle">단계를 선택해 담당 코드와 분기 조건을 확인하세요.</span></div>
    <div class="nodes">${map.map((m,i)=>`<div class="node">
      ${btn('node:'+i,`<span class="num">${pad(i+1)}</span><span class="glyph">${icon(m.icon,24)}</span>${esc(m.title)}<code>${esc(m.unit)}</code>`,'',i===node)}
      ${m.branch?'<span class="branch">'+esc(m.branch)+'</span>':''}</div>`).join('')}</div></section>
    <section class="panel split"><div class="explanation">
    <div class="eyebrow">STEP ${pad(node+1)} / ${pad(map.length)}</div>
    <h2>${esc(n.title)}<code>${esc(n.unit)}</code></h2><p>${esc(n.detail)}</p>
    <div class="row">${btn('node:'+(node-1),icon('left')+'이전','plain',undefined,!node)}
    ${node<map.length-1?btn('node:'+(node+1),'다음 단계'+icon('right')):map===data.system?btn('scope:1','구현 단계'+icon('right')):btn(data.atlas?'walk:'+routes[0].flow:'tab:2','실행 따라가기'+icon('right'))}</div>
    </div>${editor(n.code)}</section>
    <div class="aside">${icon('info')}<span>${esc(data.context)}</span></div>`;
}
function timeline() {
  if (!changes.length) return '<p class="panel">이 범위에서 확인한 커밋이 없습니다. 현재 코드와 실행 경로를 살펴보세요.</p>';
  const c=changes[change];
  const kinds={record:'기록에 명시',change:'코드 변경',inference:'설계 의도 추정'};
  const prior=changes[change-1];
  const sha=c.rev.slice(0,8);
  return `<div class="layout"><div class="list">${changes.map((x,i)=>
    btn('change:'+i,`<span class="mono">${esc(x.date)} · ${x.rev.slice(0,8)}</span>${esc(x.title)}`,'',i===change)).join('')}</div>
    <section class="panel detail"><div class="row"><span class="pill ${c.kind==='inference'?'gold':'blue'}">${kinds[c.kind]}</span>
    <span class="stamp">${esc(c.date)} ${meta.github && c.code.rev?link(meta.github+'/commit/'+c.rev,sha):sha+' · 로컬 Git'}</span></div>
    <h2>${esc(c.title)}</h2><p>${esc(c.why)}</p><div class="notice mono">${icon('git')} ${esc(c.subject)}</div>
    ${editor(c.code)}
    ${prior?`<details><summary>이전 단계와 비교 · ${esc(prior.title)}</summary>${editor(prior.code)}</details>`:''}
    <div class="row">${btn('change:'+(change-1),icon('left')+'이전 변경','',undefined,!change)}
    ${change<changes.length-1?btn('change:'+(change+1),'다음 변경'+icon('right')):btn('tab:2','실행 추적'+icon('right'),'primary')}</div></section></div>`;
}
function trace() {
  const f=flows[flow], s=f.steps[step];
  return `<div class="chips">${flows.map((x,i)=>btn('flow:'+i,esc(x.name),'',i===flow)).join('')}</div>
    <section class="flowTop"><span class="pill ${f.test?'green':'gold'}">${f.test?'테스트에서 관찰':'코드 기반 예상'}</span>
    <p>${esc(f.setup)}</p>${f.test?'<div class="mono">'+esc(f.test)+'</div>':''}</section>
    <div class="layout"><div class="list steps">${f.steps.map((x,i)=>btn('step:'+i,
      '<span class="point">'+pad(i+1)+'</span>'+esc(x.title),'',i===step)).join('')}</div>
    <section class="panel detail"><div class="row"><h2>${esc(s.title)}</h2><span class="subtle">${step+1} / ${f.steps.length}${s.event?' · 실행 순번 '+Number(s.event):''}</span></div>
    <div class="io"><div><small>입력과 상태</small><strong>${esc(s.input)}</strong></div>${icon('right',22)}
    <div><small>결과</small><strong>${esc(s.output)}</strong></div></div>
    <p>${esc(s.detail)}</p>${editor(s.code,!!s.event)}
    ${s.event?'<small>강조한 행은 테스트에서 실행됐습니다. 값은 테스트 입력과 검증 조건, 코드에서 읽었습니다.</small>':''}
    <div class="row">${btn('step:'+(step-1),icon('left')+'이전','',undefined,!step)}
    ${step<f.steps.length-1?btn('step:'+(step+1),'다음 단계'+icon('right'),'primary'):
      btn('tab:3','이해 점검'+icon('right'),'primary')}</div></section></div>`;
}
function answer(choice) {
  const st=progress[track], levels=tracks[track].levels;
  const ok=choice===1, retry=st.mode==='retry';
  st.log.push({pos:st.pos,mode:st.mode,choice,ok});
  if (ok) {
    if (st.pos===levels.length-1) st.mode='done';
    else { st.pos++; st.mode='learn'; }
  } else if (retry || !st.pos) st.mode='learn';
  else st.pos--;
  persist();
}
function options(q) {
  const list=q.slice(1).map((_,i)=>i+1);
  for (let i=list.length-1;i>0;i--) {
    const j=Math.floor(Math.random()*(i+1));
    [list[j],list[i]]=[list[i],list[j]];
  }
  return list.map((k,i)=>btn('answer:'+k,'<span class="point">'+String.fromCharCode(65+i)+'</span>'+esc(q[k]),'option')).join('');
}
function feedback(st,t) {
  if (!st.log.length) return '';
  const a=st.log[st.log.length-1];
  const name=esc(t.levels[a.pos].name);
  if (a.ok) return '<div class="notice">'+icon('check')+' '+name+' 문제를 맞혔습니다. '+(st.mode==='done'?'이번에는 판단 근거를 직접 설명해 보세요.':'이제 그 위 단계로 돌아갑니다.')+'</div>';
  const prefix = a.choice?'선택한 답을 다시 살펴볼게요. ':'모르는 지점을 표시했습니다. ';
  return '<div class="notice">'+prefix+(st.mode==='check'?'먼저 선행 개념을 확인합니다.':(a.mode==='retry'?'코드와 조건을 다시 대조해 보세요.':'여기서부터 시작합니다.'))+'</div>';
}
function reading(l) {
  return `<p>${esc(l.lesson)}</p>${editor(l.code)}<span>더 읽기 · ${link(l.read[1],l.read[0])}</span>`;
}
function quiz() {
  const t=tracks[track], st=progress[track], l=t.levels[st.pos];
  const status={check:'진단 중',learn:'개념 학습',retry:'다시 적용',done:'설명 연습'};
  const items=tracks.map((x,i)=>btn('track:'+i,`<small>${pad(i+1)} · ${progress[i].log.length?status[progress[i].mode]:'시작 전'}</small>${esc(x.name)}`,'',i===track)).join('');
  let body;
  if (st.mode==='done') {
    body=`${feedback(st,t)}<h2>${esc(t.explain)}</h2><label for="draft">내 설명과 남은 질문</label>
      <textarea id="draft" placeholder="어떤 조건이 달라지고, 어디에서 결과가 갈릴까요?">${esc(st.draft)}</textarea>
      <small>직접 쓴 설명은 코칭 기록에 포함됩니다. 대화에 붙여 넣으면 근거를 함께 검토할 수 있어요.</small>
      <details><summary>해설과 근거 확인</summary>${reading(l)}</details>
      <div class="row">${btn('notes','코칭 기록 보기')}${track<tracks.length-1?btn('track:'+(track+1),'다음 주제'+icon('right'),'primary'):''}</div>`;
  } else if (st.mode==='learn') {
    const latest=st.log.filter(a=>a.pos===st.pos).at(-1);
    const q=l[latest.mode];
    body=`${feedback(st,t)}<h2>${esc(l.name)}</h2>
      <div class="notice">${esc(q[0])}<br>${latest.choice?'내 답 · '+esc(q[latest.choice])+'<br>':''}<strong>정답 · ${esc(q[1])}</strong></div>
      ${reading(l)}${btn('retry','다른 입력으로 다시 풀기'+icon('right'),'primary')}`;
  } else {
    const q=l[st.mode];
    body=`${st.mode==='check'?feedback(st,t):''}<h2 class="question">${esc(q[0])}</h2>
      ${options(q)}${btn('answer:0','잘 모르겠어요 · 개념 확인','plain')}
      <small>${st.mode==='check'?'응용부터 시작합니다. 막히면 한 단계씩 내려가서 어디부터 배울지 찾습니다.':'앞에서 확인한 원리를 새 조건에 적용해 보세요.'}</small>`;
  }
  return `<div class="layout"><div class="list">${items}</div><section class="panel detail">
    <div class="row"><span class="pill blue">${status[st.mode]} · ${esc(l.name)}</span><small>개념 단계 ${st.pos+1} / ${t.levels.length}</small></div>
    ${body}${st.log.length?'<div>'+btn('reset','이 주제 다시 시작','plain')+'</div>':''}</section></div>`;
}
function journal() {
  let text='trillion코치로 이어서 코칭해 줘.\n'+meta.repo+' · '+(meta.head||'작업 트리').slice(0,8)+' · '+data.title+'\n';
  let html='<div class="row"><h2 id="journalTitle">학습 기록</h2>'+btn('close',icon('close')+'닫기','plain')+'</div>';
  tracks.forEach((t,i)=>{
    const st=progress[i], gaps=new Set(st.log.filter(a=>!a.ok).map(a=>a.pos));
    html+='<h3>'+esc(t.name)+'</h3>';
    text+='\n'+t.name+'\n';
    if (!st.log.length) {html+='<small>시작 전</small>';text+='시작 전\n';return;}
    html+='<ul>';
    t.levels.forEach((l,j)=>{
      const pass=st.log.some(a=>a.pos===j && a.ok);
      const label=pass?(gaps.has(j)?'재도전 정답':'진단 정답'):gaps.has(j)?'복습 필요':'미진단';
      text+=label+' · '+l.name+' ('+l.source+')\n';
      html+='<li>'+esc(label)+' · '+esc(l.name)+(gaps.has(j)?' · '+link(l.read[1],l.read[0]):'')+'</li>';
    });
    html+='</ul>';
    const last=st.log.at(-1), q=t.levels[last.pos][last.mode];
    text+='최근 질문 · '+q[0]+'\n내 선택 · '+(q[last.choice] && last.choice?q[last.choice]:'모르겠음')+'\n';
    if (st.mode==='done') text+='설명할 문제 · '+t.explain+'\n내 설명 · '+(st.draft||'아직 작성 전')+'\n';
    else text+='다음 개념 · '+t.levels[st.pos].name+'\n';
  });
  text+='\n내가 설명한 근거를 확인하고, 첫 공백부터 한 문제씩 진행해 줘.';
  $('#journal').innerHTML=html+'<textarea aria-label="대화에 전달할 기록" readonly>'+esc(text)+'</textarea><div class="tools">'+btn('copy','코칭 기록 복사','primary')+'<small>원하는 대화에 직접 붙여 넣으세요.</small></div>';
  $('#journal').showModal();
}
function draw() {
  if(!data.atlas) tabs[0][2]=map;
  const order=data.atlas?[0,4,5,2,1,3]:[0,1,2,3];
  $('nav').innerHTML=order.map(i=>{
    const [sym,name,items]=tabs[i];
    return btn('tab:'+i,icon(sym,18)+name+'<span class="count">'+items.length+'</span>','',i===tab);
  }).join('');
  const views=data.atlas?[atlasMap,timeline,trace,quiz,directory,menuView]:[structure,timeline,trace,quiz];
  $('#page').innerHTML=views[tab]();
  if (data.atlas) positionRoute();
}
document.addEventListener('input',e=>{
  if(e.target.id==='draft') {progress[track].draft=e.target.value;persist();}
});
document.addEventListener('click',async e=>{
  const target=e.target.closest('[data-do]');
  if (!target) return;
  const [cmd,value]=target.dataset.do.split(':'), i=Number(value);
  switch(cmd) {
    default:if(data.atlas) atlasAction(cmd,i);break;
    case 'tab':tab=i;break;
    case 'scope':map=i?data.map:data.system;node=0;if(data.atlas) overviewMode=i+1;break;
    case 'node':node=i;break;
    case 'change':change=i;break;
    case 'flow':flow=i;step=0;break;
    case 'step':step=i;break;
    case 'track':track=i;break;
    case 'answer':answer(i);break;
    case 'retry':progress[track].mode='retry';persist();break;
    case 'reset':
      if(!confirm('이 주제의 답변과 작성한 설명을 지우고 다시 시작할까요?')) return;
      progress[track]=blank(tracks[track]);persist();break;
    case 'notes':journal();return;
    case 'close':$('#journal').close();return;
    case 'copy':
      try {await navigator.clipboard.writeText($('#journal textarea').value);target.textContent='복사 완료';}
      catch {$('#journal textarea').select();target.textContent='선택됨 · 직접 복사하세요';}
      return;
  }
  draw();
  const section=$('#page .detail, #page .split');
  if (cmd==='road') {
    $('.route-info').scrollIntoView({block:'nearest'});
    $('[data-do="road:'+i+'"]').focus({preventScroll:true});
    return;
  }
  if (cmd==='component' || cmd==='menu' || cmd==='group') {
    const list=$('.catalog');
    const selected=$('.catalog [aria-current=true]');
    if(selected) list.scrollTop=selected.getBoundingClientRect().top-list.getBoundingClientRect().top-60;
    if(innerWidth>760) $('nav').scrollIntoView({block:'nearest'});
  }
  if (cmd==='walk' || cmd==='overview') $('nav').scrollIntoView({block:'start'});
  else if (cmd==='scope') $('.board').scrollIntoView({block:'nearest'});
  else if (section && (section.getBoundingClientRect().top<0 || innerWidth<=760 || section.getBoundingClientRect().top>innerHeight*.73) && cmd!=='tab') {
    section.scrollIntoView({block:'start'});
  } else if (cmd==='tab' && $('nav').getBoundingClientRect().top<0) $('nav').scrollIntoView();
  const focus=section||$('#page');
  focus.tabIndex=-1;focus.focus({preventScroll:true});
});
document.title=data.title+' · trillion코치';
$('#repo').innerHTML=icon('git')+'<span>'+esc(meta.repo)+' / '+esc(meta.branch||'HEAD')+'</span><code>'+meta.head.slice(0,8)+'</code>';
$('#notes').dataset.do='notes';
$('#notes').innerHTML=icon('book',18)+'학습 기록';
$('#intro').innerHTML=`<div><div class="eyebrow">${esc(meta.repo)} · ${data.atlas?"SYSTEM MAP":"CODE WALKTHROUGH"}</div><h1>${esc(data.title)}</h1><p>${esc(data.summary)}</p></div>
  ${data.atlas?btn('walk:'+routes[0].flow,esc(routes[0].name)+' 따라가기'+icon('right'),'primary'):btn('tab:3','이해 점검 시작'+icon('right'),'primary')}`;
draw();
