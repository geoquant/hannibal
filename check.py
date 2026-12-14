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
