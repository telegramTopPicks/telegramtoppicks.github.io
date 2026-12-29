import json,re,sys,time,html,datetime,concurrent.futures
from pathlib import Path
from urllib.request import urlopen,Request,build_opener,HTTPRedirectHandler
from urllib.error import HTTPError

rules = {
 '코인':r'비트코인|가상자산|암호화폐|에어드랍|에어드롭|블록체인|코인|crypto|defi|nft',
 '주식':r'증권|주식|증시|주가|종목|공모주|나스닥|코스피|미국장|ETF',
 '부동산':r'부동산|아파트|청약',
 'IT·AI':r'인공지능|개발자|프로그래밍|챗GPT|chatgpt|파이썬',
 '경제':r'경제|금리|환율|재테크',
 '뉴스':r'속보|뉴스|신문',
 '쇼핑':r'핫딜|쇼핑|공동구매',
 '스포츠':r'축구|야구|농구|스포츠',
 '게임':r'게임|게이머', '취업·교육':r'취업|채용|자격증|어학',
 '여행':r'여행|항공권','마케팅':r'마케팅|광고운영'}
risk=r'카지노|도박|토토|대리베팅|바카라|사설홀덤|성인물|조건만남|음란|불법촬영|마약|대포통장|원금보장|수익보장|고수익보장|선입금|리딩방|유료방|무조건수익|카드깡|대출문의|casino|toto|porn|betting'
def field(page,key):
    m=re.search(r'<div\b[^>]*class=["\x27][^"\x27]*\b'+key+r'\b[^"\x27]*["\x27][^>]*>(.*?)</div>',page,re.S)
    return html.unescape(re.sub('<[^>]*>',' ',m[1])).strip() if m else ''
def parse(x,page):
    title,desc,extra=[field(page,'tgme_page_'+k) for k in ('title','description','extra')]
    body=title+' '+desc
    m=re.fullmatch(r'([0-9][0-9,\s]*)\s+(subscribers?|members?)(?:[ ,\s].*)?',extra,re.I|re.S)
    d={'id':x['id'],'status':'unconfirmed'}
    if not m or not title:
        if re.search('contact <[^>]+>@',page,re.I): d['status']='contact_only'
        return d
    kind='group' if m[2].lower().startswith('member') else 'channel'
    cat=next((k for k,v in rules.items() if re.search(v,body,re.I)),None)
    ko=len(re.findall('[가-힣]',body))>=5
    flags=[]
    if re.search(risk,re.sub(r'[\W_]+','',body+x['id']),re.I): flags.append('risk')
    if kind!=x['kind']: flags.append('kind')
    if not ko: flags.append('language')
    if not cat and not x.get('category'): flags.append('category')
    count=int(re.sub('[^0-9]','',m[1]))
    if count<100: flags.append('small')
    return dict(d,status='review' if flags else 'screened',kind=kind,count=count,ko_hint=ko,topic=cat or x.get('category'),flags=flags)
class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self,*args): return None
def check(x):
    url='https://t.me/'+x['id']
    for attempt in range(2):
        try:
            req=Request(url,headers={'Accept-Language':'en','User-Agent':'TelegramTopPicks/1.0 public directory check'})
            with build_opener(NoRedirect).open(req,timeout=8) as response:
                return parse(x,response.read(500000).decode('utf8','replace'))
        except HTTPError as e:
            status='http_'+str(e.code)
            if e.code<500: break
        except OSError: status='network_error'
        time.sleep(2)
    return dict(id=x['id'],status=status)
if __name__=='__main__':
    rows=json.load(open('_intake/pending.json'))['candidates']
    assert all(re.fullmatch('[a-z0-9_]{1,32}',x['id']) for x in rows)
    out=[]
    with concurrent.futures.ThreadPoolExecutor(6) as pool:
        for i in range(0,len(rows),6):
            out.extend(pool.map(check,rows[i:i+6]))
            if any(r['status'] in ('http_429','http_403') for r in out[-6:]): break
            time.sleep(.6)
    from collections import Counter
    print(Counter(r['status'] for r in out),flush=True)
    Path('_intake/results.json').write_text(json.dumps(dict(utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),total=len(rows),results=out),ensure_ascii=False))
