import json,datetime as dt, statistics, time, concurrent.futures
from pathlib import Path
from discover import get, valid
from check import parse

def trend(series,end,n):
    start=(end-dt.timedelta(days=n)).isoformat()
    old=series.get(start)
    latest=series.get(str(end))
    if not old or latest is None: return None
    return dict(date=str(end),start=start,delta=latest-old,pct=round((latest-old)*100/old,4))

def graph(series):
    pairs=sorted(series.items())[-31:]
    if len(pairs)<2:return []
    dates=[dt.date.fromisoformat(k).toordinal() for k,v in pairs]
    lo=min(v for k,v in pairs)
    hi=max(v for k,v in pairs)
    return [dict(day=k,count=v,x=round(12+476*(dates[i]-dates[0])/(dates[-1]-dates[0]),1),
                 y=70 if hi==lo else round(125-110*(v-lo)/(hi-lo),1)) for i,(k,v) in enumerate(pairs)]

def fetch(row):
    uid=row['id']
    if not valid(uid.lower()):return None
    try:
        result=parse(dict(id=uid,kind='group' if row['group'] else 'channel'),get('https://t.me/'+uid))
        if 'kind' not in result.get('flags',[]):return result.get('count')
    except OSError as e:
        if getattr(e,'code',0) in [403,429]:raise
    return None

def build(rows,previous,day,counts):
    active=[r for r in rows if not r.get('suspended')]
    records={}
    cats={}
    for r in active:
        uid=r['id']
        history=dict(r.get('series') or {})
        observed=r.get('observed')
        if observed:history[observed]=r['num']
        for span in (1,7,30):
            old=r.get('d'+str(span))
            if old and observed and old['date']==observed:
                start=str(dt.date.fromisoformat(observed)-dt.timedelta(days=span))
                history.setdefault(start,r['num']-old['delta'])
        history.update(previous.get(uid,{}).get('history',{}))
        if uid in counts:
            history[str(day)]=counts[uid]
            r.update(num=counts[uid],count=f"{counts[uid]:,}",observed=str(day),source='telegram_preview',state='인원 확인')
        history={k:v for k,v in history.items() if 0<=(day-dt.date.fromisoformat(k)).days<=95 and isinstance(v,int)}
        entry=dict(history=history,points=graph(history))
        for n in (1,7,30):
            entry['d'+str(n)]=trend(history,day,n)
            r['d'+str(n)]=entry['d'+str(n)]
        records[uid]=entry
        cats.setdefault(r['cat'],[]).append(r)
    summary=[]
    for cat,items in cats.items():
        summary.append(dict(cat=cat,label=items[0]['label'],total=len(items),checked=sum(r['id'] in counts for r in items),
            median=f"{statistics.median(r['num'] for r in items):,}".removesuffix('.0')))
    periods=[]
    for n in (1,7,30):
        for group in (False,True):
            pairs=[r for r in active if r['group']==group and r.get('d'+str(n))]
            pos=[r for r in pairs if r['d'+str(n)]['delta']>0]
            pos.sort(key=lambda r:(r['d'+str(n)]['pct'],r['num']),reverse=True)
            periods.append(dict(days=n,group=group,eligible=len(pairs),positive=len(pos),leaders=[r['id'] for r in pos[:10]]))
    return dict(day=str(day),total=len(active),groups=len(cats.get('groups',[])),checked=len(counts),categories=summary,periods=periods,records=records)

if __name__=='__main__':
    path=Path('_data/channels.json')
    stats=Path('_data/growth.json')
    rows=json.loads(path.read_text())
    previous=json.loads(stats.read_text())['records'] if stats.exists() else {}
    active=[r for r in rows if not r.get('suspended')]
    counts={}
    day=dt.datetime.now(dt.timezone(dt.timedelta(hours=9))).date()
    with concurrent.futures.ThreadPoolExecutor(3) as pool:
        for i in range(0,len(active),3):
            batch=active[i:i+3]
            for r,count in zip(batch,pool.map(fetch,batch)):
                if count is not None: counts[r['id']]=count
            time.sleep(.48)
    if not counts:raise RuntimeError('No confirmed previews')
    result=build(rows,previous,day,counts)
    stats.write_text(json.dumps(result,ensure_ascii=False)+'\n')
    path.write_text(json.dumps(rows,ensure_ascii=False,indent=1)+'\n')
    print({k:v for k,v in result.items() if k!='records'})
