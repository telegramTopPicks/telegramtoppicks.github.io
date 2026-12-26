const $=s=>document.querySelector(s), all=s=>[...document.querySelectorAll(s)]
const cards=all('article'), input=$('input'), sort=$('select'), key='picks-v1'
let saved=new Set(), cat='전체', limit=9, view='home', timer
function notify(s){$('#toast').textContent=s;clearTimeout(timer);timer=setTimeout(()=>$('#toast').textContent='',2300)}
function read(){try{saved=new Set(JSON.parse(localStorage.getItem(key)||'[]'))}catch{notify('저장소를 사용할 수 없습니다.')}}
read()
const clean=s=>s.toLowerCase().replace(/https?:\/\/|t\.me\/|[\s@#·/]/g,'')
function render(){
 const q=clean(input.value)
 const rank=view==='ranking',fav=view==='favorites'
 const filtered=cards.filter(a=>{
 const d=a.dataset,g=d.group==='1'
 a.querySelector('.save').setAttribute('aria-pressed',saved.has(d.id))
 return (!rank||!g)&&(!fav||saved.has(d.id))&&(cat==='전체'||(cat==='그룹방'?g:d.topic===cat))&&clean([d.name,d.id,d.topic,a.querySelector('h3').textContent,a.querySelector('p').textContent,g?'그룹방 텔레방':'채널',d.topic==='코인'?'가상자산':''].join(' ')).includes(q)
 })
 if(sort.value==='size')filtered.sort((a,b)=>b.dataset.users-a.dataset.users)
 if(sort.value==='name')filtered.sort((a,b)=>a.querySelector('h3').textContent.localeCompare(b.querySelector('h3').textContent,'ko'))
 cards.forEach(a=>a.hidden=true)
 filtered.slice(0,limit).forEach((a,i)=>{a.hidden=false;$('#grid').append(a);a.querySelector('.kind').textContent=rank?(i+1)+'위':a.dataset.group==='1'?'그룹방':'채널'})
 $('#count').textContent=saved.size
 $('#total').textContent=filtered.length
 $('#title').textContent=rank?'채널 순위':fav?'즐겨찾기':q?'검색 결과':cat==='전체'?'추천 채널':cat==='그룹방'?'그룹방 추천':cat+' 채널'
 $('#empty').hidden=!!filtered.length
 $('#empty p').textContent=fav&&!saved.size?'별을 눌러 관심 채널을 저장해 보세요.':'일치하는 결과가 없습니다. 다른 검색어를 입력해 보세요.'
 $('#more').hidden=filtered.length<=limit
 $('#more').textContent='더 보기  ('+limit+' / '+filtered.length+')'
 all('[data-cat]').forEach(b=>{const on=b.dataset.cat===cat;b.classList.toggle('active',on);b.setAttribute('aria-pressed',on);b.hidden=rank&&b.dataset.cat==='그룹방'})
}
function menu(open){$('nav').classList.toggle('open',open);$('#menu').setAttribute('aria-expanded',open)}
$('#menu').onclick=()=>menu(!$('nav').classList.contains('open'))
function go(v,scroll=true){
 menu(false)
 view=v;cat=v==='groups'?'그룹방':v==='stock'?'주식':'전체';limit=9
 sort.disabled=v==='ranking';sort.value=sort.disabled?'size':'pick';input.value=''
 all('nav a').forEach(a=>a.classList.toggle('active',a.hash==='#'+v))
 render()
 if(!scroll)return
 if(['home','search'].includes(v)){window.scrollTo(0,0);if(v==='search')input.focus({preventScroll:true})}
 else $(v==='guide'?'#guide':'#list').scrollIntoView()
}
function route(v){if(location.hash!=='#'+v)history.pushState(null,'','#'+v);go(v)}
all('a[href^="#"]').forEach(a=>a.onclick=e=>{e.preventDefault();route(a.hash.slice(1))})
window.onpopstate=()=>go(location.hash.slice(1)||'home')
all('[data-cat]').forEach(b=>b.onclick=()=>{
 let c=b.dataset.cat
 if(['stock','groups'].includes(view)) {view='home';history.replaceState(null,'','#home');all('nav a').forEach(a=>a.classList.toggle('active',a.hash==='#home'))}
 cat=c;limit=9;render()
})
function search(){if(view!=='search'){history.pushState(null,'','#search');view='search';cat='전체';sort.disabled=false;sort.value='pick';all('nav a').forEach(a=>a.classList.toggle('active',a.hash==='#search'))}limit=9;render()}
input.oninput=search
$('form').onsubmit=e=>{e.preventDefault();search();input.blur();$('#list').scrollIntoView()}
all('.quick button').forEach(b=>b.onclick=()=>{input.value=b.textContent;$('form').requestSubmit()})
sort.onchange=()=>{limit=9;render()}
$('#more').onclick=()=>{limit+=9;render()}
cards.forEach(a=>{
 const id=a.dataset.id
 a.querySelector('.save').onclick=()=>{
 saved.has(id)?saved.delete(id):saved.add(id)
 try{localStorage.setItem(key,JSON.stringify([...saved]));notify(saved.has(id)?'즐겨찾기에 저장했습니다.':'즐겨찾기에서 삭제했습니다.')}catch{notify('이 창에서만 변경됩니다.')}
 render()
 }
 a.querySelector('.copy').onclick=async()=>{const url=a.querySelector('a').href;try{await navigator.clipboard.writeText(url);notify('링크를 복사했습니다.')}catch{prompt('링크를 복사하세요.',url)}}
})
window.onstorage=()=>{read();render()}
go(location.hash.slice(1)||'home',!!location.hash)
