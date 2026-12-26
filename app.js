const $=s=>document.querySelector(s),all=s=>[...document.querySelectorAll(s)]
const view=$('main').dataset.view, old=location.hash.slice(1)
if(view==='home'&&['ranking','search','favorites','stock','groups'].includes(old))location.replace('/'+old+'/')
const key='picks-v1', cards=all('article'), input=$('input'), sort=$('select')
let saved=new Set(),limit=9,topic='',timer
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
const terms=new Map(cards.map(a=>[a,clean(a.textContent+' '+a.dataset.label+' '+a.dataset.topic+' '+(view==='stock'?'주식':''))]))
function render(){
 const q=clean(input?.value||''),fav=view==='favorites'
 const results=cards.filter(a=>(!fav||saved.has(a.dataset.id))&&(!topic||a.dataset.topic===topic)&&terms.get(a).includes(q))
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
 a.hidden=false;$('#grid').append(a)
 let im=a.querySelector('img[data-src]');if(im){im.src=im.dataset.src;im.removeAttribute('data-src')}
 })
 all('[data-id] .save').forEach(btn=>{const a=btn.closest('[data-id]');btn.setAttribute('aria-pressed',saved.has(a.dataset.id))})
 $('#count').textContent=saved.size
 if($('#total'))$('#total').textContent=results.length
 $('#empty').hidden=results.length>0
 $('#empty p').textContent=fav?'현재 목록에 저장된 채널이 없습니다. 카드의 별을 눌러 추가하세요.':'일치하는 결과가 없습니다. 다른 검색어를 입력해 보세요.'
 $('#more').hidden=results.length<=limit
 $('#more').textContent='더 보기  ('+limit+' / '+results.length+')'
}
function refresh(){limit=9;render()}
if(input){
 input.value=new URLSearchParams(location.search).get('q')||''
 input.oninput=refresh
 $('form').onsubmit=e=>{e.preventDefault();input.blur();refresh();$('.heading').scrollIntoView()}
 all('.quick button').forEach(b=>b.onclick=()=>{input.value=b.textContent;$('form').requestSubmit()})
}
all('.stocknav button').forEach((b,i)=>b.onclick=()=>{topic=i?b.textContent:'';all('.stocknav button').forEach(x=>x.setAttribute('aria-pressed',x===b));refresh()})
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
