"""Second public preview check and reversible directory maintenance."""
import datetime as dt, json, re, time, unicodedata
from pathlib import Path
from collections import Counter
from check import field
from discover import classify,get,valid

def read(path,default=None):
    p=Path(path)
    return json.loads(p.read_text()) if p.exists() else default

def save(path,data):
    Path(path).write_text(json.dumps(data,ensure_ascii=False,indent=1)+'\n')

def norm(s):
    return re.sub(r'[\W_]+','',unicodedata.normalize('NFKC',s).casefold())

CATS={'코인':'crypto','주식':'stock','뉴스':'news','IT·AI':'tech','쇼핑':'shopping','경제':'economy','생활·문화':'life'}
BLOCK=r'해외선물|대여계좌|대여업체|토토|배팅|베팅|사설놀이터|카지노|바카라|홍보방|총판|수익인증|리딩|원금보장|무료픽|고액알바|유료회원|추천코드|레퍼럴|리퍼럴|출금대행|보증업체|대출상담|성인인증|공식인증|사칭계정|betting|betgotong|airdrop|에어드[롭랍]|가입보너스|선물거래'
def gate(old,new,bio,names):
    name=new.get('name','')
    if new.get('status')!='screened' or new.get('flags') or new.get('count',0)<100: return 'screen'
    if old['kind']!=new['kind'] or old['name']!=name or old['topic']!=new['topic']: return 'changed'
    if not norm(name) or norm(name) in names: return 'duplicate_name'
    if len(name)>90 or re.search(r'[<>\u202a-\u202e\u2066-\u2069]|https?://|t\.me/',name,re.I): return 'name'
    if re.search(BLOCK,norm(name+bio+old['id'])): return 'promotion'
    if re.search('공식|official|고객센터|관리자|상담원|support|admin|인증센터|사칭',norm(name+old['id'])): return 'identity'
    if new['topic'] not in CATS: return 'category'
    return 'pass'

def activity(page,today):
    stamps=re.findall(r'<time\b[^>]*datetime=["\x27](\d{4}-\d\d-\d\d)',page)
    if not stamps: return None
    try: return (today-dt.date.fromisoformat(max(stamps))).days
    except ValueError: return None

def manage(rec,result,day,age=None):
    if result.get('status')=='contact_only':
        if rec.get('last_contact')!=day:
            rec.update(last_contact=day,contacts=rec.get('contacts',0)+1)
        if rec['contacts']>=3: rec['hidden']=True
    elif result.get('kind'):
        rec['contacts']=0
        rec.pop('last_contact',None)
        if age is not None:
            rec['inactive']=age>=90
            rec['last_age']=age
            if age>=180: rec['hidden']=True
        if result.get('flags') and set(result['flags'])&{'risk','kind'}: rec['review']=True
    rec['checked']=day

def run():
    now=dt.datetime.now(dt.timezone.utc)
    today=now.astimezone(dt.timezone(dt.timedelta(hours=9))).date()
    day=str(today)
    live=read('_data/channels.json')
    queue=read('_intake/review-ready.json')
    topics=read('_data/group_topics.json')
    state=read('_intake/maintenance.json',{'health':{},'decisions':{}})
    health=state['health']
    decisions=state['decisions']
    names={norm(x['name']) for x in live}
    ids={x[k].lower() for x in live for k in ('id','slug')}
    order=max(x.get('order',0) for x in live)
    errors=Counter()
    def fetch(path):
        time.sleep(.35)
        try: return get('https://t.me/'+path)
        except OSError as e:
            code=str(getattr(e,'code','network'))
            errors[code]+=1
            if code in ('403','429') or errors['network']>=8: raise
            return ''
    manual=set(read('_intake/manual-holds.json',[]))
    checked=0
    for x in sorted(live,key=lambda x:health.get(x['id'],{}).get('checked',''))[:25]:
        uid=x['id']
        if not valid(uid.lower()): continue
        page=fetch(uid)
        if not page: continue
        result=classify(dict(id=uid,expected='group' if x['group'] else 'channel'),page)
        age=None
        if result.get('kind')=='channel':
            age=activity(fetch('s/'+uid),now.date())
        rec=health.setdefault(uid,{})
        manage(rec,result,day,age)
        if result.get('kind') and norm(result['name'])!=norm(x['name']): rec['review']=True
        if uid in manual: rec['hidden']=True
        if rec.get('hidden'): x['suspended']=True
        if 'inactive' in rec: x['inactive']=rec['inactive']
        checked+=1
    added=[]
    examined=0
    for x in queue:
        uid=x['id']
        if uid in manual or uid in ids or not valid(uid) or decisions.get(uid,{}).get('verified')==x['verified']: continue
        if not 0 <= (now-dt.datetime.fromisoformat(x['verified'])).days < 14: continue
        if examined>=40 or len(added)>=15: break
        examined+=1
        page=fetch(uid)
        if not page: continue
        new=classify(dict(id=uid,expected=x['kind']),page)
        reason=gate(x,new,field(page,'tgme_page_description'),names)
        profile=Path('channel')/uid/'index.html'
        if profile.exists(): reason='path_exists'
        if reason=='pass' and new['kind']=='channel':
            age=activity(fetch('s/'+uid),now.date())
            if age is not None and age>=90: reason='inactive'
        decisions[uid]=dict(verified=x['verified'],day=day,reason=reason)
        if reason!='pass': continue
        group=new['kind']=='group'
        topic='코인' if re.search('크로스체인|탈중앙화|디파이|웹3',field(page,'tgme_page_description')) else new['topic']
        label='그룹방' if group else topic
        name=new['name']
        if group: topics[uid]={'코인':'코인 토론','IT·AI':'IT·AI'}.get(topic,topic)
        order+=1
        live.append(dict(id=uid,slug=uid,name=name,group=group,topic=topic,label=label,
            cat='groups' if group else CATS[topic],num=new['count'],count=f"{new['count']:,}",photo='',
            desc=f"{name}에서 {topic} 관련 한국어 "+('대화에 참여할 수 있습니다.' if group else '소식을 확인할 수 있습니다.'),
            source='telegram_preview',order=order,missing=0,checked=day,observed=day,added=day,
            state='인원 확인',linkCheck=day,linkState='공개 링크 확인',d1=None,d7=None,d30=None))
        profile.parent.mkdir(parents=True,exist_ok=True)
        profile.write_text('---\nlayout: directory\n---\n')
        ids.add(uid)
        names.add(norm(name))
        added.append(uid)
    save('_data/channels.json',live)
    save('_data/group_topics.json',topics)
    save('_intake/maintenance.json',state)
    save('_intake/review-ready.json',[x for x in queue if x['id'] not in ids])
    report=dict(day=day,examined=examined,added=added,registered=len(live),health_checks=checked,
                visible=sum(not x.get('suspended') for x in live),
                suspended=sum(bool(x.get('suspended')) for x in live),errors=dict(errors))
    save('_intake/publication.json',report)
    print(report)
if __name__=='__main__': run()
