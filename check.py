"""Offline consistency and regression checks. Requires the pinned English texts."""
import json
import unittest

from atlas import ROOT, SOURCES, source
from serve import FILES


def data(name):
    return json.loads((ROOT/'data'/f'{name}.json').read_text(encoding='utf-8'))


class AtlasChecks(unittest.TestCase):
    def test_display_assets(self):
        for path in FILES:
            self.assertTrue((ROOT/path).is_file(), path)
        self.assertEqual(set(data('routes')['nodes']).intersection({'Gap','Turin'}), {'Gap','Turin'})

    def test_terrain(self):
        atlas, pilot = data('routes'), data('visibility')
        self.assertEqual(len(atlas['routes']), 6)
        self.assertEqual(len(pilot['routes']), 6)
        self.assertEqual(len(set(map(tuple,pilot['locations']))), 33)
        for i, (route, test) in enumerate(zip(atlas['routes'], pilot['routes'])):
            self.assertEqual(test['id'], i)
            path = route['path']
            self.assertTrue(all(a[2] <= b[2] for a,b in zip(path,path[1:])))
            self.assertEqual([s['km'] for s in test['samples']], list(range(6)))
            self.assertAlmostEqual(max(p[3] for p in path), test['samples'][0]['height'], delta=0.6)
            for s in test['samples']:
                traversette = i in (1,5) and s['km'] == 0
                self.assertEqual(s['clear'], [4,5,12] if traversette else [])
                self.assertEqual(s['suspect'], s['clear'])
                self.assertEqual(s['comparison'], [4,5] if traversette else [])
                self.assertEqual(s['comparisonSuspect'], [])

    def test_camp_screen(self):
        import hashlib
        screen = data('camps')
        follow = data('vicinity')
        digest = hashlib.sha256((ROOT/'data/camps.json').read_bytes()).hexdigest()
        self.assertEqual(follow['sha256'],digest)
        self.assertEqual(screen['stats']['cells'],32640000)
        sites = screen['sites']
        self.assertEqual(len(sites),4286)
        for s in sites:
            self.assertEqual(s['cells'],sum(length for x,y,length in s['spans']))
            self.assertTrue(any(y==s['y'] and x<=s['x']<x+length for x,y,length in s['spans']))
            self.assertEqual(s['clear'],sorted(set(s['clear']) & set(range(33))))
        area = [i for i,s in enumerate(sites) if 900*s['cells']>=200000]
        self.assertEqual(len(area),299)
        saddle = [i for i in area if sites[i]['saddle']>=100]
        self.assertEqual([str(i) for i in saddle],list(follow['sites']))
        self.assertEqual(len(saddle),4)
        self.assertEqual(sum(bool(sites[i]['clear']) for i in saddle),0)
        self.assertEqual(sum(bool(sites[i]['clear']) for i in area),1)
        self.assertEqual(sum(len(s['clear']) for s in follow['sites'].values()),0)
        self.assertEqual(sum(s['tested'] for s in follow['sites'].values()),1540)

    def test_camp_reader_evidence(self):
        texts=[]
        for filename,first,last in [('pg44125.txt',9922,9927),('pg10907.txt',6386,6394)]:
            raw=source(next(s for s in SOURCES if s['file']==filename)).read_bytes().decode('utf-8-sig')
            texts.append('\r\n'.join(raw.splitlines()[first-1:last]))
        readings=data('camp-readings')
        self.assertEqual(len(readings),6)
        for r in readings:
            self.assertEqual(set(r),{'reader','topic','answer','quote','exact','ms'})
            self.assertEqual(r['answer'],'yes' if r['topic']=='duration' else 'unstated')
            self.assertEqual(r['exact'],any(r['quote'] in t for t in texts))
            self.assertTrue(any(' '.join(r['quote'].split()) in ' '.join(t.split()) for t in texts))
        self.assertEqual(sum(r['exact'] for r in readings),4)

    def test_expedition(self):
        pilot = data('visibility')
        for route in pilot['routes'][:4]:
            for s in route['samples']:
                stem = f"views/{route['id']}-{s['km']}"
                view = data(stem)
                self.assertAlmostEqual(view['eye'],s['comparisonHeight']+1.7,delta=.2)
                self.assertEqual(len(view['targets']),33)
                self.assertEqual([n for n,t in enumerate(view['targets']) if t['clear']],s['comparison'])
                for t in view['targets']:
                    self.assertLess(abs(t['bearing']-view['centre']),90)
                    self.assertEqual(t['clear'],t['obstruction']==0)
                    self.assertEqual(len(t['section']),162)
                    self.assertEqual([t['section'][n][0] for n in (0,-1)], [0,1])
                self.assertEqual((ROOT/'data'/f'{stem}.webp').read_bytes()[8:12],b'WEBP')
        self.assertLess(data('views/1-0')['targets'][12]['obstruction'],1)

    def test_observer_sensitivity(self):
        offsets = data('offsets')
        self.assertEqual(len(offsets),25)
        clear = {(o['east'],o['north']): o['clear'] for o in offsets}
        self.assertEqual(len(clear),25)
        self.assertEqual(clear[0,0],[4,5])
        self.assertEqual(clear[-25,0],[])
        self.assertEqual(sum(not row for row in clear.values()),10)
        self.assertEqual(max(map(len,clear.values())),5)

    def test_critique_quotes(self):
        tasks = data('review')
        self.assertEqual(len(tasks),4)
        correct = 0
        for case in tasks:
            self.assertEqual(len(case['readers']),2)
            for r in case['readers']:
                self.assertEqual(set(r),{'ms','quote'})
                self.assertTrue(r['quote'] in case['excerpt'] or r['quote'] in case['question'])
                correct += r['quote'] in case['excerpt']
        self.assertEqual(correct,6)

    def test_sources_and_trial(self):
        episodes, trial = data('passages'), data('trial')
        self.assertEqual(len(episodes), 7)
        self.assertEqual(len(trial), 4)
        self.assertEqual(sum(max(r['lengths']) <= 220 for r in trial), 3)
        for author, edition in [('Polybius','pg44125.txt'), ('Livy','pg10907.txt')]:
            text = source(next(e for e in SOURCES if e['file']==edition)).read_text(encoding='utf-8-sig')
            lines = text.splitlines()
            for episode in episodes:
                passage = episode[author.lower()]
                first, last = map(int, passage['lines'].split('–'))
                span = ' '.join(' '.join(lines[first-1:last]).split())
                for word in passage['quote'].split():
                    _, sep, span = span.partition(word)
                    self.assertTrue(sep, (episode['id'],author,word))
            runs = [r for r in trial if r['author']==author]
            self.assertEqual([r['reader'] for r in runs], ['A','B'])
            for r in runs:
                self.assertEqual(set(r), {'author','reader','ms','quotes','lengths'})
                self.assertEqual(len(r['quotes']),2)
                for q in r['quotes']:
                    self.assertEqual(set(q), {'quote','line'})
                    self.assertEqual(text.count(q['quote']),1)
                    self.assertEqual(text[:text.index(q['quote'])].count('\n')+1,q['line'])


if __name__ == '__main__':
    unittest.main()
