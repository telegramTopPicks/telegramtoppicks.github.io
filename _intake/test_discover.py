import unittest
from discover import extract, plan, classify
class Discovery(unittest.TestCase):
    def test_links(self):
        self.assertEqual(extract('https://t.me/Good_id t.me/good_ID/1 https://t.me/+private t.me/share t.me/anybot malicious.t.me/fakeid '),['good_id'])
        self.assertEqual(extract('@combot <b>@New_kr</b> @NEW_KR',True),['new_kr'])
    def test_plan(self):
        q={i:dict(id=i,first='a',attempt='old' if i<200 else '') for i in range(250)}
        batch=plan(q)
        self.assertEqual(len({x['id'] for x in batch}),100)
        self.assertEqual(sum(bool(x['attempt']) for x in batch),70)
    def test_hold(self):
        page='<div class="tgme_page_title">한국 주식 공부방</div><div class="tgme_page_extra">234 members</div>'
        self.assertEqual(classify(dict(id='sample'),page)['kind'],'group')
        self.assertEqual(classify(dict(id='sample',hold='manual'),page)['status'],'review')
