import unittest
from check import parse

class PreviewTest(unittest.TestCase):
    def read(self, text, extra):
        page = f'<div class="tgme_page_title"><span>{text}</span></div><div class="tgme_page_extra">{extra}</div>'
        return parse(dict(id='sample',kind='channel'),page)

    def test_count(self):
        row=self.read('한국 주식 시장 소식','1 234 subscribers')
        self.assertEqual((row['count'],row['status'],row['topic']),(1234,'screened','주식'))

    def test_review(self):
        row=self.read('수익 보장 주식 안내','90 members, 3 online')
        self.assertEqual(set(row['flags']),{'kind','small','risk'})
        self.assertEqual(row['status'],'review')

    def test_unknown(self):
        self.assertEqual(self.read('주식','')['status'],'unconfirmed')
        self.assertIn('language',self.read('US ETF','500 subscribers')['flags'])

if __name__=='__main__':
    unittest.main()
