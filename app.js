const $=s=>document.querySelector(s),all=s=>[...document.querySelectorAll(s)]
const view=$('main').dataset.view, old=location.hash.slice(1)
if(view==='home'&&['ranking','search','favorites','stock','groups'].includes(old))location.replace('/'+old+'/')
const key='picks-v1', cards=all('article'), input=$('input'), sort=$('select')
let order='pct',period='',saved=new Set(),limit=9,topic='',timer
function notify(s){$('#toast').textContent=s;clearTimeout(timer);timer=setTimeout(()=>$('#toast').textContent='',2300)}
function read(){try{saved=new Set(JSON.parse(localStorage.getItem(key)||'[]'))}catch{notify('저장소를 사용할 수 없습니다.')}}
function menu(open){$('nav').classList.toggle('open',open);$('#menu').setAttribute('aria-expanded',open)}
$('#menu').onclick=()=>menu(!$('nav').classList.contains('open'))
all('nav a,.filters a').forEach(a=>{a.classList.toggle('active',!a.hash&&a.pathname===location.pathname);a.onclick=()=>menu(false)})
document.addEventListener('error',e=>{if(e.target.matches?.('.avatar img'))e.target.remove()},true)
all('.profile img').forEach(img=>{if(img.complete&&!img.naturalWidth)img.remove()})
const clean=s=>s.toLowerCase().replace(/https?:\/\/|t\.me\/|[\s@#·/]/g,'')
read()
$('#count').textContent=saved.size
if(view!=='guide'){
const groupNav=$('.group-topics')
const groupOf=a=>a.dataset.groupTopic||'기타'
const params=new URLSearchParams(location.search)
const queryText=s=>s.trim().replace(/^(?:https?:\/\/)?(?:www\.)?(?:t\.me|telegram\.me)\/(?:s\/)?([\w]+).*$/i,'$1')
const terms=new Map(cards.map(a=>[a,clean(a.dataset.id+' '+(a.dataset.groupTopic||'')+' '+a.textContent+' '+a.dataset.label+' '+a.dataset.topic+' '+(view==='stock'?'주식':''))]))
const originalRank=new Map(cards.map((a,i)=>[a,i+1]))
function render(){
 const q=clean(queryText(input?.value||'')),fav=view==='favorites'
 const delta='delta'+period.slice(1),metric=order==='pct'?period:delta
 const ranked=period?cards.filter(a=>Number(a.dataset[delta])>0).sort((a,b)=>Number(b.dataset[metric])-Number(a.dataset[metric])||Number(b.dataset.users)-Number(a.dataset.users)):cards
 const results=ranked.filter(a=>(!fav||saved.has(a.dataset.id))&&(!topic||(groupNav?groupOf(a):a.dataset.topic)===topic)&&(groupNav?queryText(input.value).trim().split(/\s+/).every(word=>terms.get(a).includes(clean(word))):terms.get(a).includes(q)))
 if(sort?.value==='size')results.sort((a,b)=>b.dataset.users-a.dataset.users)
 if(sort?.value==='name')results.sort((a,b)=>a.querySelector('h3').textContent.localeCompare(b.querySelector('h3').textContent,'ko'))
 cards.forEach(a=>a.hidden=true)
 results.slice(0,limit).forEach(a=>{
 if(!a.querySelector('.save')){
 const controls=$('#controls').content.cloneNode(true),link=a.querySelector('h3 a')
 const star=controls.querySelector('.save')
 star.setAttribute('aria-label',link.textContent+' 즐겨찾기')
 a.querySelector('.row').append(star)
 controls.querySelector('.detail').href=link.href
 controls.querySelector('.out').href='https://t.me/'+a.dataset.id
 a.append(controls)
 bind(a)
 }
 if((view==='ranking'||view==='members')){
   const info=a.querySelector('.growth')
   a.querySelector('.kind').textContent=(period?ranked.indexOf(a)+1:originalRank.get(a))+'위'
   info.hidden=!period
   if(period){
    const n=period.slice(1)
    info.textContent='+'+a.dataset[period]+'% · +'+Number(a.dataset['delta'+n]).toLocaleString('ko-KR')+'명 · '+a.dataset['date'+n]+' 기준'
   }
 }
 a.hidden=false;$('#grid').append(a)
 let im=a.querySelector('img[data-src]');if(im){im.src=im.dataset.src;im.removeAttribute('data-src')}
 })
 all('[data-id] .save').forEach(btn=>{const a=btn.closest('[data-id]');btn.setAttribute('aria-pressed',saved.has(a.dataset.id))})
 $('#count').textContent=saved.size
 if($('#total'))$('#total').textContent=results.length
 $('#empty').hidden=results.length>0
 $('#empty p').textContent=period&&!ranked.length?(cards.some(a=>a.dataset[period])?'비교 가능한 항목 중 증가한 곳이 없습니다.':'비교 자료가 부족합니다. 두 날짜의 인원이 확인되면 순위를 표시합니다.'):fav?'현재 목록에 저장된 채널이 없습니다. 카드의 별을 눌러 추가하세요.':'일치하는 결과가 없습니다. 다른 검색어를 입력해 보세요.'
 $('#more').hidden=results.length<=limit
 $('#more').textContent='더 보기  ('+limit+' / '+results.length+')'
}
function refresh(){
 limit=9
 if(groupNav){
  for(const [k,v] of [['q',input.value.trim()],['topic',topic],['sort',sort&&sort.value!=='pick'?sort.value:'']]){
   if(v)params.set(k,v);else params.delete(k)
  }
  history.replaceState(null,'',location.pathname+(params.size?'?'+params:'')+(period?"#"+period:""))
  groupNav.querySelectorAll('button').forEach(b=>b.setAttribute('aria-pressed',b.dataset.topic===topic))
 }
 render()
}
if(input){
 input.value=new URLSearchParams(location.search).get('q')||''
 input.oninput=refresh
 $('form').onsubmit=e=>{e.preventDefault();input.blur();refresh();$('.heading').scrollIntoView()}
 all('.quick button').forEach(b=>b.onclick=()=>{input.value=b.textContent;$('form').requestSubmit()})
}
if(groupNav){
 const counts=new Map([['',cards.length]])
 cards.forEach(a=>counts.set(groupOf(a),(counts.get(groupOf(a))||0)+1))
 topic=counts.has(params.get('topic'))?params.get('topic'):''
 if(sort&&['size','name'].includes(params.get('sort')))sort.value=params.get('sort')
 for(const [key,n] of [...counts].sort((a,b)=>b[1]-a[1])){
  const b=document.createElement('button')
  b.type='button';b.dataset.topic=key;b.textContent=(key||'전체')+' '+n
  b.setAttribute('aria-pressed',key===topic)
  b.onclick=()=>{topic=key;refresh()}
  groupNav.append(b)
 }
 $('#clear-groups').onclick=()=>{input.value='';topic='';if(sort)sort.value='pick';refresh();input.focus()}
}
all('.stocknav:not(.rates):not(.group-topics):not(.growth-order) button').forEach((b,i)=>b.onclick=()=>{topic=i?b.textContent:'';all('.stocknav:not(.rates) button').forEach(x=>x.setAttribute('aria-pressed',x===b));refresh()})
if((view==='ranking'||view==='members')){
 const tabs=all('.rates button')
 const byGroup=view==='members'
 const orderBtns=all('.growth-order button')
 orderBtns.forEach(btn=>btn.onclick=()=>{order=btn.dataset.order;selectPeriod(period)})
 function selectPeriod(next){
   period=next
   $('.growth-order').style.display=period?'flex':'none'
   $('.growth-order').hidden=!period
   orderBtns.forEach(btn=>btn.setAttribute('aria-pressed',btn.dataset.order===order))
   tabs.forEach(t=>t.setAttribute('aria-pressed',t.dataset.period===period))
   $('#title').textContent=period?(period==='d1'?'일간 급상승':period==='d7'?'주간 급상승':'월간 급상승(30일)'):(byGroup?'멤버 수 순위':'구독자 순위')
   const valid=cards.filter(a=>a.dataset[period]).length
   $('#explain').textContent=period?'전체 '+cards.length+'개 중 '+valid+'개 비교 가능 · '+period.slice(1)+'일 전보다 인원이 늘어난 '+(byGroup?'그룹방':'채널')+'을 '+(order==='pct'?'증가율':'증가 인원')+' 순으로 표시합니다.':'마지막으로 확인한 인원이 많은 순서입니다. 확인일은 항목마다 다를 수 있습니다.'
   refresh()
 }
 tabs.forEach(t=>t.onclick=()=>{history.replaceState(null,'',location.pathname+location.search+(t.dataset.period?'#'+t.dataset.period:''));selectPeriod(t.dataset.period)})
 function sync(){if(['#rising','#d1','#d7','#d30'].includes(location.hash)){selectPeriod(location.hash==='#d30'?'d30':location.hash==='#d7'?'d7':'d1');$('#rising').scrollIntoView()}else selectPeriod('')}
 window.addEventListener('hashchange',sync)
 sync()
}
if(sort)sort.onchange=refresh
$('#more').onclick=()=>{limit+=9;render()}
function bind(a){
 const id=a.dataset.id
 a.querySelector('.save').onclick=()=>{
 saved.has(id)?saved.delete(id):saved.add(id)
 try{localStorage.setItem(key,JSON.stringify([...saved]));notify(saved.has(id)?'즐겨찾기에 저장했습니다.':'즐겨찾기에서 삭제했습니다.')}catch{notify('이 창에서만 변경됩니다.')}
 render()
 }
 a.querySelector('.copy').onclick=async()=>{const url=a.querySelector('.out').href;try{await navigator.clipboard.writeText(url);notify('링크를 복사했습니다.')}catch{prompt('링크를 복사하세요.',url)}}
}
if($('.profile'))bind($('.profile'))
window.onstorage=()=>{read();render()}
window.onpageshow=e=>{if(e.persisted){read();render()}}
render()
}
