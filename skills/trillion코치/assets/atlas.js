/* Optional architecture view. Node IDs never enter selectors or the DOM. */
const atlas=data.atlas;
let component=0, selectedRoute=0, menuIndex=0, overviewMode=atlas.layers?3:0, groupName=0;
const components=atlas?.components||[], routes=atlas?.routes||[], screens=atlas?.screens||[];
const componentNumber=id=>components.findIndex(c=>c.id===id);
const groups=['전체',...new Set(components.map(c=>c.group))];
const byId=id=>components[componentNumber(id)];
function jump(id,label,cls='') {
  return btn('component:'+componentNumber(id),esc(label||byId(id).name)+icon('right',14),cls);
}
function flowButton(i, text='코드로 따라가기') {
  return btn('walk:'+i,text+icon('right',15),'primary');
}
function layerMap() {
  const box=(g,i)=>{
    const items=g.items.map(([id,name,role])=>btn('component:'+componentNumber(id),
      '<strong>'+esc(name)+'</strong><small>'+esc(role)+'</small>','unit')).join('');
    return '<section class="layer"><h3><span>'+pad(i+1)+'</span>'+esc(g.title)+'</h3><div>'+items+'</div></section>';
  };
  return '<div class="layers">'+atlas.layers.map(box).join('')+'</div>'+
    '<div class="key"><span>마우스를 올려 연결 확인</span><b>보내는 곳</b> <b>선택한 항목</b> <b>받는 곳</b>'+
    btn('overview:0','자료별 경로 비교'+icon('right'),'primary')+'</div>'+
    '<div class="aside">'+icon('info')+'<span>'+esc(data.context)+'</span></div>';
}
function highlightLinks(e) {
  const unit=e.target.closest('.unit');
  if(!unit) return;
  const i=Number(unit.dataset.do.split(':')[1]), id=components[i].id;
  const before=new Set(), after=new Set();
  for (const [from,to] of atlas.links) {
    if(to===id) before.add(from);
    if(from===id) after.add(to);
  }
  for (const el of document.querySelectorAll('.layers .unit')) {
    const key=components[Number(el.dataset.do.split(':')[1])].id;
    el.classList.toggle('incoming',before.has(key));
    el.classList.toggle('outgoing',after.has(key));
    el.classList.toggle('selected',key===id);
  }
}
function clearLinks(e) {
  if(e.target.closest('.unit')) document.querySelectorAll('.layers .unit').forEach(el=>el.classList.remove('incoming','outgoing','selected'));
}
document.addEventListener('pointerover',highlightLinks);
document.addEventListener('focusin',highlightLinks);
document.addEventListener('pointerout',clearLinks);
document.addEventListener('focusout',clearLinks);
function atlasMap(){
  const modes=['자료별 경로',atlas.systemLabel||'수집과 조회',atlas.mapLabel||'대표 구현','역할별 구조'];
  const order=atlas.layers?[3,0,1,2]:[0,1,2];
  const caption=overviewMode===3?'항목을 눌러 실제 연결과 근거 코드를 확인하세요.':overviewMode?'큰 흐름부터 단계별 구현까지 따라가 보세요.':atlas.caption;
  const switcher='<div class="atlas-switch row"><div class="selector">'+order.map(i=>btn('overview:'+i,esc(modes[i]),'',i===overviewMode)).join('')+'</div>'+
    '<small>'+esc(caption)+'</small></div>';
  if (overviewMode===3) return switcher+layerMap();
  if (overviewMode) return switcher+structure();
  const r=routes[selectedRoute];
  return switcher+`<section class="roads panel">
    <div class="band"><strong>${icon('clock',16)} ${esc(atlas.before)}</strong><strong>${icon('run',16)} ${esc(atlas.after)}</strong></div>
    <div class="road-heading">${atlas.columns.map((name,i)=>`<span>${pad(i+1)} &nbsp; ${esc(name)}</span>`).join('')}</div>
    <div class="road-list">${routes.map((row,i)=>btn('road:'+i,row.cells.map(([label,desc],n)=>
      `<span class="stop"><span class="mini">${n===0?icon(row.icon,20):icon('right',14)}</span><span><strong>${esc(label)}</strong><small>${esc(desc)}</small></span></span>`).join(''),'road',selectedRoute===i)).join('')}</div>
    <div class="route-info"><div><div class="eyebrow">선택한 경로 · ${esc(r.name)}</div><h3>${esc(r.point)}</h3><p>${esc(r.detail)}</p>
      <div class="neighbors">${r.related.map(id=>jump(id)).join('')}</div></div>${flowButton(r.flow)}</div>
    </section>
    <div class="shelf">${atlas.shortcuts.map(([id,q])=>btn('component:'+componentNumber(id),'<span>'+esc(q)+'</span><strong>'+esc(byId(id).name)+' '+icon('right',15)+'</strong>')).join('')}</div>
    <div class="aside">${icon('info')}<span>${esc(data.context)}</span></div>`;
}
function positionRoute(){
  const info=$('.route-info');
  if (!info) return;
  $('.road[aria-current=true]').after(info);
}
function directory(){
  const c=components[component];
  const nearby=atlas.links.filter(([from,to])=>from===c.id||to===c.id);
  function side(before) {
    const rows=nearby.filter(([from,to])=>(before?to:from)===c.id);
    return rows.length?rows.map(([from,to,what])=>{
      const other=byId(before?from:to);
      return btn('component:'+componentNumber(other.id),'<strong>'+esc(other.name)+'</strong><small>'+esc(what)+'</small>','neighbor');
    }).join(''):'<small>'+esc(before?c.input:c.output)+'</small>';
  }
  const visible=components.map((x,i)=>({x,i})).filter(({x})=>!groupName||x.group===groups[groupName]);
  const related=routes.filter(r=>r.related.includes(c.id));
  return `<div class="chips">${groups.map((g,i)=>btn('group:'+i,esc(g),'',i===groupName)).join('')}</div>
    <div class="layout component-layout"><div class="catalog" aria-label="구성 요소">
    ${visible.map(({x,i})=>btn('component:'+i,`<span>${esc(x.name)}</span><code>${esc(x.id)}</code>`,'',component===i)).join('')}</div>
    <section class="panel detail"><div class="row"><span class="pill blue">${esc(c.group)}</span><span class="mono subtle">${esc(c.location)}</span></div>
    <h2>${esc(c.name)}</h2><p>${esc(c.purpose)}</p>
    <div class="io"><div><small>받는 자료</small><b>${esc(c.input)}</b></div>${icon('right')}<div><small>만드는 결과</small><b>${esc(c.output)}</b></div></div>
    <div class="rel"><div><h3>어디서 오나</h3>${side(true)}</div><div class="pivot">${icon('right')}<strong>${esc(c.id)}</strong>${icon('right')}</div><div><h3>어디로 가나</h3>${side(false)}</div></div>
    <p class="notice">${esc(c.note)}</p>
    ${related.length?'<div class="neighbors">'+related.map(r=>btn('walk:'+r.flow,esc(r.name)+' 추적 '+icon('right',14))).join('')+'</div>':''}
    ${c.proofs.map((s,i)=>`<details><summary>${esc(s.title)} · ${esc(s.code.path.split('/').pop())} L${s.code.line}</summary>${editor(s.code)}</details>`).join('')}
    </section></div>`;
}
function menuView(){
  const m=screens[menuIndex], owner=byId(m.owner);
  return `<div class="layout"><div class="catalog">${screens.map((s,i)=>btn('menu:'+i,
    '<span>'+esc(s.title)+'</span><code>'+esc(s.owner)+'</code>','',menuIndex===i)).join('')}</div>
    <section class="panel detail"><span class="eyebrow">화면에서 거꾸로 찾기</span><h2>${esc(m.title)}</h2>
    <div class="io"><div><small>포털 경로</small><strong>${esc(m.path)}</strong></div>${icon('right')}
    <div><small>담당 백엔드</small><strong>${esc(m.owner)}</strong></div>${icon('right')}
    <div><small>담당 화면</small><strong>${esc(m.dest)}</strong></div></div>
    <p>${esc(m.note)}</p><div class="neighbors">${jump(m.owner,owner.name+' 연결 보기')}${atlas.gateway && m.owner!==atlas.gateway?jump(atlas.gateway,'게이트웨이 보기'):''}</div>
    ${editor(m.code)}<small>${esc(atlas.screenNote)}</small></section></div>`;
}
function atlasAction(cmd,i) {
  switch(cmd) {
    case 'component':
      tab=4;component=i;
      if(groups[groupName]!==components[i].group)groupName=0;
      break;
    case 'group':groupName=i;component=i?components.findIndex(c=>c.group===groups[i]):0;break;
    case 'road':selectedRoute=i;break;
    case 'walk':tab=2;flow=i;step=0;break;
    case 'menu':menuIndex=i;break;
    case 'overview':overviewMode=i;map=i===1?data.system:data.map;node=0;break;
  }
}
