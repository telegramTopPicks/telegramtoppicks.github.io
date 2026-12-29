import unittest,datetime
from publish import gate,manage,activity
class Publication(unittest.TestCase):
    def test_gate(self):
        x=dict(name='한국 경제 소식',id='news_kr',topic='경제',kind='channel',status='screened',count=130)
        self.assertEqual(gate(x,x,'',set()),'pass')
        self.assertEqual(gate(x,x,'원 금 보 장',set()),'promotion')
        self.assertEqual(gate(x,x,'',{'한국경제소식'}),'duplicate_name')
        self.assertEqual(gate(x,dict(x,name='새 채널'),'',set()),'changed')
    def test_status(self):
        r={}
        for day in ['1','1','2']: manage(r,{'status':'contact_only'},day)
        manage(r,{'status':'unconfirmed'},'3')
        self.assertNotIn('hidden',r)
        manage(r,{'status':'contact_only'},'4')
        self.assertTrue(r['hidden'])
    def test_activity(self):
        today=datetime.date(2026,12,29)
        self.assertIsNone(activity('',today))
        self.assertEqual(activity('<time datetime="2026-12-26T00:00:00Z">',today),3)
