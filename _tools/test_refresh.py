from refresh import *
import unittest
class Fixture:
    stopped=False
    calls=0
    def get(self,path):
        self.calls+=1
        info=dict(username='name1',type='channel',members=110,url='https://telegramchannels.io/channel/sample')
        if 'sort=new' in path:return dict(channels=[dict(info,username='extra',language='ko')])
        if path=='/@name1':return dict(channel=info,stats=dict(lastPostAt='2026-01-02T16:00:00Z'))
        if path=='/@gone1':return dict(missing=True)
        return {}
class Tests(unittest.TestCase):
    def test_refresh(self):
        rows=[dict(slug=s,group=False,num=77) for s in ('name1','gone1')]
        hist={'name1':{'2026-03-01':100,'2026-03-07':125}}
        result=update(rows,hist,{},Fixture(),date(2026,3,8))
        self.assertEqual((rows[0]['d1']['pct'],rows[0]['d7']['pct']),(-12,10))
        self.assertEqual(rows[0]['state'],'최근 게시 확인 필요')
        self.assertEqual(result['new'][0]['id'],'extra')
        update(rows,hist,result,Fixture(),date(2026,3,9))
        self.assertEqual(rows[1]['state'],'재확인 필요')
        self.assertEqual(rows[1]['num'],77)
        self.assertIsNone(rows[0]['d7'])
    def test_month(self):
        from insights import insights
        rows=[dict(slug='name1',group=False,num=77,cat='news')]
        hist={'name1':{'2026-02-06':100,'2026-02-05':50}}
        update(rows,hist,{},Fixture(),date(2026,3,8))
        self.assertEqual(rows[0]['d30']['pct'],10)
        self.assertNotIn('2026-02-05',hist['name1'])
        out=insights(rows,hist,'2026-03-08')
        self.assertEqual(out['periods'][2]['up'],1)
        self.assertEqual(out['categories']['news']['median'],'110')
        self.assertEqual([p['x'] for p in out['charts']['name1']],[10,490])
    def test_guard(self):
        self.assertFalse(valid_url('https://telegramchannels.io.evil/channel/a'))
        self.assertFalse(number(None))
        self.assertFalse(handle({'username':'../abc'}))
        self.assertIsNone(change({'2026-03-07':0,'2026-03-08':9},date(2026,3,8),1))
        with self.assertRaises(RuntimeError):update([],{}, {},Fixture(),DAY)
    def test_link(self):
        self.assertEqual(link_state(404,"",False),"missing")
        self.assertEqual(link_state(429,"",False),"unknown")
        self.assertEqual(link_state(200,'<div class="tgme_page_extra">14 subscribers</div>',False),"ok")
if __name__=='__main__':unittest.main()
