import csv
import itertools
import tempfile
import unittest
from html.parser import HTMLParser
from pathlib import Path
from check import ROOT, FIELDS, read_contacts, assess, run, render, valid_address

CURRENT = ROOT/'example/current.csv'
INCOMING = ROOT/'example/incoming.csv'


class ImportTest(unittest.TestCase):
    def setUp(self):
        self.base = read_contacts(CURRENT)
        self.rows = read_contacts(INCOMING)
        self.result = assess(self.base,self.rows)
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.work = Path(tmp.name)

    def test_decisions_and_exports(self):
        expected = {'Ready':'S01 S04 S10 S12', 'Skip':'S02 S05 S06', 'Review':'S03 S07 S08 S09 S11'}
        out = self.work/'new'
        self.assertEqual(run(CURRENT,INCOMING,out), {'Ready':4,'Skip':3,'Review':5})
        for group, ids in expected.items():
            self.assertEqual([r['id'] for r in self.result if r['decision'] == group],ids.split())
        for filename, ids in [('ready',expected['Ready'].split()), ('review',expected['Review'].split()),
                              ('decisions',[r['id'] for r in self.rows])]:
            with (out/(filename+'.csv')).open(encoding='utf-8-sig',newline='') as f:
                self.assertEqual([r['id'] for r in csv.DictReader(f)],ids)
        self.assertEqual((out/'report.html').read_text(encoding='utf8').count('<tr data-outcome='),12)

    def test_replay_after_adding_ready(self):
        proposed = [r for r in self.rows if r['id'] in {'S01','S04','S10','S12'}]
        replay = assess(self.base+proposed,self.rows)
        self.assertFalse(any(r['decision']=='Ready' for r in replay))
        self.assertEqual([r['id'] for r in replay if r['decision']=='Review'],
                         ['S03','S07','S08','S09','S11'])

    def test_permutations(self):
        self.assertEqual(self.result,assess(self.base[::-1],self.rows[::-1])[::-1])
        subset = [self.rows[i] for i in (0,2,4,6,7)]
        expected = {r['id']:r for r in assess(self.base,subset)}
        for p in itertools.permutations(subset):
            self.assertEqual(expected,{r['id']:r for r in assess(self.base,p)})

    def test_current_conflicts(self):
        current = self.base + [dict(self.base[0],id='other')]
        self.assertEqual(assess(current,self.rows)[1]['decision'],'Review')
        self.assertEqual(assess(self.base,[dict(self.base[0],email='new@example.org')])[0]['decision'],'Review')

    def test_conservative_match(self):
        row = self.rows[0]
        variants = [dict(row,id='y',company=''),dict(row,id='z',name='Another Person')]
        self.assertEqual([r['decision'] for r in assess([],variants+[row])],['Review']*3)
        same = dict(row,id='zz',name='EMERY   HALL',email='EMERY@EXAMPLE.ORG')
        self.assertEqual(assess([],[row,same])[1]['decision'],'Skip')
        same['email']='emery+events@example.org'
        self.assertEqual([r['decision'] for r in assess([],[row,same])],['Review']*2)

    def test_format(self):
        self.assertTrue(valid_address('one+two@desk.example.org'))
        for s in ['one','a@b','a..b@example.com','user@@test.org','abc@-host.test','a@b..org']:
            self.assertFalse(valid_address(s))

    def test_reject_bad_source_before_writing(self):
        path = self.work/'incoming.csv'
        out = self.work/'dest'
        header = ','.join(FIELDS)+'\n'
        row = 'x,E,em@example.org,Co\n'
        for bad in ['wrong,headers\n',header,header+row+row,header+',E,e@example.org,Co\n',
                    header+'x,E,e@example.org\n',header+'x,E,e@example.org,Co,extra\n',
                    header+'x,  =1+2,e@example.org,Co\n']:
            path.write_text(bad,encoding='utf8')
            with self.assertRaises(ValueError):
                run(CURRENT,path,out)
            self.assertFalse(out.exists())

    def test_html_and_existing_files(self):
        page = render(assess([],[dict(self.rows[0],name='<script>alert(1)</script>')]))
        self.assertNotIn('<script>',page)
        self.assertIn('&lt;script&gt;',page)
        with self.assertRaises(FileExistsError):
            run(CURRENT,INCOMING,self.work)

    def test_example_report_matches_current_code(self):
        self.assertEqual((ROOT/'preview/report.html').read_text(encoding='utf-8'),
                         render(self.result,'Synthetic data · Sample batch'))

    def test_report_structure_and_filter_targets(self):
        opened, filters, outcomes = [], [], []
        class Structure(HTMLParser):
            def handle_starttag(self, tag, attrs):
                if tag not in ('meta','input'):
                    opened.append(tag)
                attr = dict(attrs)
                if tag == 'input':
                    filters.append(attr['id'])
                if 'data-outcome' in attr:
                    outcomes.append(attr['data-outcome'])
                if tag in ('script','link','iframe','object','img') or 'src' in attr:
                    raise AssertionError(tag)
            def handle_endtag(self, tag):
                if opened.pop() != tag:
                    raise AssertionError(tag)
        page = (ROOT/'preview/report.html').read_text(encoding='utf-8')
        parser = Structure()
        parser.feed(page)
        parser.close()
        self.assertFalse(opened)
        self.assertEqual(filters,['all','ready','skip','review'])
        self.assertEqual(outcomes,[r['decision'].lower() for r in self.result])
        for key in filters[1:]:
            self.assertIn(f'main:has(#{key}:checked) tr[data-outcome]:not([data-outcome={key}])', page)

if __name__=='__main__':
    unittest.main()
