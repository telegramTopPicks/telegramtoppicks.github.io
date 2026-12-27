"""Daily data job. No Telegram credentials or message content required."""
import json, os, re, time
from datetime import datetime, timezone, timedelta, date
from pathlib import Path
from urllib.request import Request, urlopen, HTTPRedirectHandler, build_opener
from urllib.error import HTTPError
from urllib.parse import urlsplit

ROOT=Path(__file__).resolve().parents[1]
KEY=os.getenv("TGD_API_KEY","")
KST=timezone(timedelta(hours=9))
DAY=datetime.now(KST).date()
API="https://telegramchannels.io/api/v1/channels"
HANDLE=re.compile(r"[a-zA-Z0-9_]{4,32}")
class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self,*a,**kw):return None

class Client:
    def __init__(self):
        self.next=0
        self.calls=self.errors=0
        self.stopped=False
        self.client=build_opener(NoRedirect)
    def get(self,path):
        if self.stopped or self.calls>=(260 if KEY else 75):return None
        time.sleep(max(0,self.next-time.monotonic()))
        self.next=time.monotonic()+(2.3 if KEY else 6.4)
        self.calls+=1
        headers={'Accept':'application/json','User-Agent':'TelegramTopPicks/1.0'}
        if KEY:headers['Authorization']='Bearer '+KEY
        try:
            with self.client.open(Request(API+path,headers=headers),timeout=12) as resp:
                data=json.loads(resp.read(2000000))
                if isinstance(data,dict):return data
        except HTTPError as e:
            if e.code==404 and path.startswith('/'):return {'missing':True}
            if e.code in (401,403,429):self.stopped=True
            print('API HTTP',e.code)
        except (OSError,ValueError):
            print('API unavailable or invalid JSON')
        self.errors+=1
        if self.errors>=5:self.stopped=True
        return None

def valid_url(s,photo=False):
    if not isinstance(s,str) or len(s)>700:return ''
    if not re.fullmatch(r'https://telegramchannels\.io/[A-Za-z0-9_?=./&%-]+',s):return ''
    path=urlsplit(s).path
    return s if (path=='/api/telegram/photo' if photo else path.startswith(('/channel/','/group/'))) else ''

def number(n):return type(n) is int and 0<=n<=10**10

def change(points,day,span):
    start=points.get(str(day-timedelta(days=span)))
    end=points.get(str(day))
    if not start or end is None:return None
    return {'delta':end-start,'pct':round((end-start)*100/start,3)}

def handle(item):
    u=item.get('username') if isinstance(item,dict) else None
    return u.lower() if isinstance(u,str) and HANDLE.fullmatch(u) else ''

def stamp(s):
    try:return datetime.fromisoformat(s.replace('Z','+00:00')).astimezone(KST).date()
    except (ValueError,AttributeError,TypeError):return None

def update(rows,hist,old,api,day):
    today=str(day)
    index={x['slug']:x for x in rows}
    seen=set()
    new={x['id']:x for x in old.get('new',[]) if x['id'] not in index}
    def record(info,stats=None):
        h=handle(info)
        row=index.get(h)
        if not row or info.get('type')!=('group' if row['group'] else 'channel'):return
        link=valid_url(info.get('url'))
        if not link:return
        row.update(directory=link,missing=0,checked=today)
        if stats is not None:
            row['reviewed']=today
            last=stamp(stats.get('lastPostAt'))
            if last and last<=day:row['lastPost']=str(last)
            if type(stats.get('active')) is bool:row['active']=stats['active']
        photo=valid_url(info.get('photoUrl'),True)
        if photo:row['photo']=photo
        n=info.get('members')
        if number(n):
            hist.setdefault(h,{})[today]=n
            seen.add(h)
            row.update(num=n,count=f'{n:,}',observed=today,source='TGDirectory')
    fresh=api.get('?language=ko&type=channel&sort=new&perPage=10&page=1')
    for info in (fresh or {}).get('channels') or []:
        h=handle(info)
        if not h:continue
        if h in index:record(info);continue
        link=valid_url(info.get('url'))
        if link and info.get('language')=='ko' and info.get('type')=='channel':
            new.setdefault(h,dict(id=h,first=today,url=link))
    quick=os.getenv('GITHUB_EVENT_NAME')=='push'
    for kind,limit in [('channel',9 if quick else 28),('group',2 if quick else 6)]:
        for page in range(1,limit+1):
            res=api.get(f'?language=ko&type={kind}&sort=members&perPage=20&page={page}')
            if not res or not res.get('channels'):break
            for info in res['channels']:record(info)
            if page>=res.get('totalPages',10):break
    # Oldest inspections first. A missing directory listing is never proof of deletion.
    queue=sorted(rows,key=lambda r:(r['slug'] in seen,r.get('reviewed',''),r.get('observed','')))
    for row in queue[:5 if quick else len(rows) if KEY else 32]:
        if api.stopped or api.calls >= (17 if quick else 210 if KEY else 63):break
        h=row['slug']
        res=api.get('/@'+h)
        if not res:continue
        if res.get('missing') and h not in seen:
            if row.get('reviewed')!=today:row['missing']=row.get('missing',0)+1
            row['reviewed']=today
        elif handle(res.get('channel'))==h:record(res['channel'],res.get('stats') or {})
    if not seen:raise RuntimeError('No new API readings')
    seen.update(x['slug'] for x in rows if x.get('observed')==today and x['slug'] in hist and today in hist[x['slug']])

    # Keep historical API readings separate from our daily observations.
    for row in sorted(rows,key=lambda x:x.get('historyCheck',''))[:]:
        if api.calls>=(17 if quick else 245 if KEY else 69) or api.stopped:break
        h=row['slug']
        if h not in seen or row['group']:continue
        if all(change(hist[h],day,n) for n in (1,7,30)):continue
        res=api.get('/@'+h+'/history')
        if not res or handle(res.get('channel'))!=h:continue
        row['historyCheck']=today
        pairs={}
        for pt in res.get('points') or []:
            when=stamp(pt.get('date'))
            if when and when<=day and number(pt.get('members')):pairs[str(when)]=pt['members']
        if pairs:row['series']=dict(sorted({**row.get('series',{}),**pairs}.items())[-45:])
    for row in rows:
        h=row['slug']
        series=hist.get(h,{})
        series={k:v for k,v in series.items() if str(day-timedelta(days=30))<=k<=today}
        if series:hist[h]=series
        else:hist.pop(h,None)
        row['d1']=row['d7']=row['d30']=None
        if h in seen:
            for span in (1,7,30):
                value=change(series,day,span)
                if value:value['date']=today
                else:
                    alt=row.get('series',{})
                    if alt:
                        last=date.fromisoformat(max(alt))
                        if last==day and alt[str(last)]==row['num']:
                            value=change(alt,last,span)
                            if value:value['date']=str(last)
                row['d'+str(span)]=value
        last=stamp(row.get('lastPost'))
        row['state']=('재확인 필요' if row.get('missing',0)>=2 else
                      '최근 게시 확인 필요' if last and (day-last).days>=30 else
                      '활동 저조' if row.get('active') is False else
                      '인원 확인' if h in seen else '이전 자료')
    report=dict(day=today,updated=len(seen),total=len(rows),calls=api.calls,
        new=sorted(new.values(),key=lambda r:r['first'],reverse=True)[:30],
        review=sum(x['state'] in ('재확인 필요','최근 게시 확인 필요','활동 저조') for x in rows))
    return report

def link_state(status,body,group):
    # A generic Telegram user/contact landing page can also return HTTP 200.
    if status in (404,410):return 'missing'
    if status!=200:return 'unknown'
    extra=re.search(r"""class=["']tgme_page_extra["'][^>]*>(.*?)</div>""",body,re.S)
    if extra and ('members' if group else 'subscribers') in extra[1].lower():return 'ok'
    if 'tgme_page_action' in body and ('Send Message' in body or 'Contact' in body):return 'missing'
    return 'unknown'

def check_links(rows):
    client=build_opener(NoRedirect)
    queue=sorted(rows,key=lambda x:x.get('linkCheck',''))
    for row in queue[:5 if os.getenv('GITHUB_EVENT_NAME')=='push' else 22]:
        if not HANDLE.fullmatch(row['id']):continue
        request=Request('https://t.me/'+row['id'],headers={'User-Agent':'TelegramTopPicks-LinkCheck/1.0','Accept-Language':'en'})
        try:
            with client.open(request,timeout=8) as page:
                state=link_state(page.status,page.read(90000).decode('utf8','ignore'),row['group'])
        except HTTPError as e:
            if e.code in (403,429):break
            state=link_state(e.code,'',row['group'])
        except OSError:state='unknown'
        if state=='missing' and row.get('linkCheck')!=str(DAY):
            row['misses']=row.get('misses',0)+1
        if state=='ok':row['misses']=0
        row['linkCheck']=str(DAY)
        row['linkState']='주소 재확인 필요' if row.get('misses',0)>=2 else '공개 링크 확인' if state=='ok' else '링크 확인 보류'
        time.sleep(1.5)

def main():
    files=[ROOT/p for p in ['_data/channels.json','_tools/history.json','_data/monitor.json']]
    rows,hist,old=[json.loads(f.read_text()) if f.exists() else {} for f in files]
    api=Client()
    report=update(rows,hist,old,api,DAY)
    check_links(rows)
    report['links']=sum(row.get('linkCheck')==str(DAY) for row in rows)
    for f,x in zip(files,[rows,hist,report]):
        f.write_text(json.dumps(x,ensure_ascii=False,indent=1)+'\n')
    print('Updated',report['updated'],'of',len(rows),'Requests',api.calls,'Review',report['review'],'Discovered',len(report['new']))
if __name__=='__main__':main()
