"""Build charts and report from recorded measurements only."""
from datetime import date
import json
from pathlib import Path

def insights(rows,history,day):
    charts={}
    summary={}
    for r in rows:
        slug=r['slug']
        raw={**r.get('series',{}), **history.get(slug,{})}
        points=sorted((d,n) for d,n in raw.items() if d<=day and type(n)==int and n>=0)[-31:]
        if len(points)>1:
            days=[date.fromisoformat(d).toordinal() for d,n in points]
            lo=min(n for d,n in points)
            hi=max(n for d,n in points)
            charts[slug]=[dict(day=d,count=f'{n:,}',
                x=round(10+480*(t-days[0])/(days[-1]-days[0]),2),
                y=70 if hi==lo else round(130-120*(n-lo)/(hi-lo),2))
                for t,(d,n) in zip(days,points)]
        cat=summary.setdefault(r['cat'],dict(total=0,updated=0,counts=[]))
        cat['total']+=1
        cat['updated']+=int(r.get('observed')==day)
        cat['counts'].append(r['num'])
    for cat in summary.values():
        ns=sorted(cat.pop('counts'))
        i=len(ns)//2
        cat['median']=f"{(ns[i]+ns[~i])/2:,.1f}".removesuffix('.0')
    periods=[]
    for n in (1,7,30):
        values=[r['d'+str(n)] for r in rows if not r['group'] and r.get('d'+str(n))]
        periods.append(dict(days=n,eligible=len(values),up=sum(v['pct']>0 for v in values)))
    return dict(day=day,charts=charts,categories=summary,periods=periods)

if __name__=='__main__':
    root=Path(__file__).resolve().parents[1]
    rows,hist,report=[json.loads((root/p).read_text()) for p in ['_data/channels.json','_tools/history.json','_data/monitor.json']]
    (root/'_data/insights.json').write_text(json.dumps(insights(rows,hist,report['day']),ensure_ascii=False,indent=1)+'\n')
