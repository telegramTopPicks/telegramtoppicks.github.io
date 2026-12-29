"""Daily candidate discovery. Never writes to the public directory."""
import json, re, time, html, datetime as dt
from pathlib import Path
from collections import Counter
from urllib.request import Request, build_opener
from urllib.error import HTTPError
from check import NoRedirect, parse, field

ROOT=Path('_intake')
STATE=ROOT/'discovery.json'
USER=re.compile(r'[a-z][a-z0-9_]{3,31}')
DENY={'combot','telegram','share','joinchat','proxy','socks','login','stickers','boost','contact','addstickers','iv','settings'}
def valid(uid):
    return USER.fullmatch(uid) and uid not in DENY and not uid.endswith('bot')

def extract(page, directory=False):
    page=html.unescape(page)
    if directory:
        text=re.sub('<[^>]*>', ' ',re.sub(r'(?is)<(script|style)\b.*?</\1>', '',page))
        ids=re.findall(r'(?<!\w)@([\w]{4,32})\b',text)
    else:
        ids=re.findall(r'(?i)(?<![\w.])(?:https?://)?t\.me/(?:s/)?([a-z0-9_]+)(?=[/?#\s"\x27<]|$)',page)
    return sorted({v.lower() for v in ids if valid(v.lower())})

def get(url):
    req=Request(url,headers={'Accept-Language':'en','User-Agent':'TelegramTopPicks/1.0 directory check'})
    with build_opener(NoRedirect).open(req,timeout=8) as resp:
        return resp.read(2000000).decode('utf8','replace')

def classify(item,page):
    extra=field(page,'tgme_page_extra')
    expected=item.get('expected') or ('group' if 'member' in extra.lower() else 'channel')
    row=parse(dict(id=item['id'],kind=expected,category=item.get('category')),page)
    if 'count' in row:
        row['name']=' '.join(field(page,'tgme_page_title').split())[:120]
        if item.get('hold') or re.search('홍보방|홍보채널|총판|수익인증|환전|대리구매|성인인증',row['name']):
            row['status']='review'
            row['flags'].append('manual')
    return row

def plan(queue):
    fresh=sorted((x for x in queue.values() if not x.get('attempt')),key=lambda x:(x['first'],x['id']))
    old=sorted((x for x in queue.values() if x.get('attempt')),key=lambda x:(x['attempt'],x['id']))
    return (fresh[:30]+old[:70]+fresh[30:]+old[70:])[:100]

def run():
    now=dt.datetime.now(dt.timezone.utc).isoformat(timespec='seconds')
    live={x['id'].lower() for x in json.load(open('_data/channels.json'))}
    pending=json.loads((ROOT/'pending.json').read_text())['candidates']
    held=json.loads((ROOT/'phase3.json').read_text())['held']
    previous=json.loads(STATE.read_text()) if STATE.exists() else {}
    queue={x['id']:x for x in previous.get('queue',[]) if x['id'] not in live}
    baseline=json.loads((ROOT/'results.json').read_text())
    last={x['id']:x for x in baseline['results']}
    for x in pending:
        uid=x['id']
        if uid in live or uid in queue: continue
        rec=dict(id=uid,first=baseline['utc'],sources=x['sources'],expected=x['kind'],category=x.get('category'))
        if uid in held: rec['hold']=held[uid]
        if uid in last: rec.update(attempt=baseline['utc'],result=last[uid])
        queue[uid]=rec
    errors=Counter()
    sources=Counter()
    initial=len(queue)
    def add(ids,src,kind=None):
        sources[src]+=len(ids)
        for uid in ids:
            if uid in live: continue
            row=queue.setdefault(uid,dict(id=uid,first=now,sources=[],expected=kind))
            if src not in row['sources']: row['sources'].append(src)
    for kind in ('channel','group'):
        src='combot_'+kind
        try:
            ids=extract(get('https://combot.org/top/telegram/'+kind+'s/ko'),True)
            if not ids: errors[src+'_empty']+=1
            add(ids,src,kind)
        except OSError as e:
            errors[src+'_'+str(getattr(e,'code','network'))]+=1
            if getattr(e,'code',0) in (403,429): break
    seeds=sorted(i for i in live if valid(i))
    pos=previous.get('cursor',0)
    stopped=False
    def lookup(uid):
        nonlocal stopped
        time.sleep(.35)
        try: return get('https://t.me/'+uid)
        except OSError as e:
            code=getattr(e,'code','network')
            errors['telegram_'+str(code)]+=1
            if code in (403,429) or sum(errors[k] for k in errors if k.startswith('telegram_'))>=8: stopped=True
    for _ in range(min(20,len(seeds))):
        page=lookup(seeds[pos%len(seeds)])
        if stopped: break
        pos=(pos+1)%len(seeds)
        if page:
            bio=re.search(r'(?s)<div[^>]*class="[^"]*tgme_page_description[^"]*"[^>]*>(.*?)</div>',page)
            if bio: add(extract(bio[1]),'public_bio')
    checked=Counter()
    for item in plan(queue):
        if stopped: break
        uid=item['id']
        if not valid(uid):
            item.update(attempt=now,result=dict(id=uid,status='invalid'))
            continue
        page=lookup(uid)
        if stopped: break
        item['attempt']=now
        if not page:
            item['error']='unavailable'
            continue
        row=classify(item,page)
        checked[row['status']]+=1
        item.pop('error',None)
        item.update(result=row,verified=now)
    report=dict(utc=now,registered=len(live),sources=dict(sources),new=len(queue)-initial,
                waiting=len(queue),checked=dict(checked),errors=dict(errors),stopped=stopped)
    print(json.dumps(report),flush=True)
    STATE.write_text(json.dumps(dict(report=report,cursor=pos,queue=sorted(queue.values(),key=lambda x:x['id'])),ensure_ascii=False,indent=1)+'\n')
    ready=[x['result'] for x in queue.values() if x.get('verified') and not x.get('error') and
           x['result']['status']=='screened' and (dt.datetime.fromisoformat(now)-dt.datetime.fromisoformat(x['verified'])).days<14]
    (ROOT/'review-ready.json').write_text(json.dumps([dict(r,verified=queue[r['id']]['verified']) for r in sorted(ready,key=lambda x:-x['count'])],ensure_ascii=False,indent=1)+'\n')
    (ROOT/'daily.json').write_text(json.dumps(dict(report,ready=len(ready)),indent=2)+'\n')
if __name__=='__main__': run()
