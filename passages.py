"""Build or check the paired English extracts from the verified local editions."""
import argparse
import json
from urllib.parse import quote

from atlas import ROOT, SOURCES, source

OUTPUT = ROOT / 'data' / 'passages.json'

# Book.chapter, inclusive lines, first and last words with boundary punctuation.
PAIRS = [
    ('island', 'The Island',
     'Both accounts give four days to the Island. Do the rivers they name lead to the same confluence?',
     ('3.49', 9765, 9774, 'Meanwhile,', 'inaccessible.'),
     ('21.31', 6223, 6227, 'After four', 'between them.')),
    ('camp', 'Two days at the summit',
     'Would a camp near the crest fit both descriptions, or does either require the highest point?',
     ('3.53', 9922, 9927, 'The ninth', 'the camp.'),
     ('21.35', 6386, 6394, 'On the ninth', 'at the camp.')),
    ('view', 'A view of the Po plain',
     'Could the army have left camp and reached Livy’s viewpoint before the descent that Polybius dates to the next day?',
     ('3.54', 9931, 9948, 'But by this', 'the ascent.'),
     ('21.35', 6397, 6407, 'On the standards', 'possession."')),
    ('landslip', 'The broken path',
     'What does each author measure: the stretch of damaged path or the drop below it?',
     ('3.54', 9952, 9957, 'The troops', 'the troops.'),
     ('21.36', 6417, 6422, 'They then', 'in depth.')),
    ('snow', 'Two layers of snow',
     'Which account dates the lower layer, and what could its survival tell us about this particular slope?',
     ('3.55', 9964, 9971, 'For', 'on the top.'),
     ('21.36', 6427, 6433, 'But this', 'melting snow.')),
    ('trees', 'Trees by the cliff',
     'Does Livy place the trees at the summit, or could the cliff be lower on the slope?',
     ('3.55', 9989, 9993, 'For the tops', 'human habitation.'),
     ('21.37', 6447, 6464, 'At length', 'abode of man.')),
    ('duration', 'Fifteen days',
     'Both give fifteen days. Where would you start and stop the count on a map?',
     ('3.56', 10003, 10009, 'The whole', 'the numbers.'),
     ('21.38', 6469, 6471, 'In this', 'fifteen days.')),
]


def edition(filename):
    entry = next(item for item in SOURCES if item['file'] == filename)
    return entry['url'], source(entry).read_text(encoding='utf-8-sig').splitlines()


def extract(edition_data, span):
    url, lines = edition_data
    ref, first, last, start, end = span
    excerpt = lines[first - 1:last]
    excerpt[0] = excerpt[0][excerpt[0].index(start):]
    excerpt[-1] = excerpt[-1][:excerpt[-1].index(end) + len(end)]
    # The only intervening editorial heading is in the view passage.
    text = ' '.join(line for line in excerpt if line and line != '[Sidenote: The descent.]')
    if any(mark in text for mark in '[]_+=*'):
        raise ValueError(f'Unexpected markup in {ref}, lines {first}–{last}')
    anchor = quote(' '.join(text.split()[:7]), safe='')
    return {'ref': ref, 'lines': f'{first}–{last}', 'quote': text, 'url': f'{url}#:~:text={anchor}'}


def build():
    polybius = edition('pg44125.txt')
    livy = edition('pg10907.txt')
    pairs = [{'id': key, 'title': title, 'question': question,
              'polybius': extract(polybius, p), 'livy': extract(livy, l)}
             for key, title, question, p, l in PAIRS]
    return (json.dumps(pairs, ensure_ascii=False, indent=2) + '\n').encode('utf-8')


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--check', action='store_true', help='compare the existing JSON without writing')
    args = cli.parse_args()
    data = build()
    if args.check:
        if not OUTPUT.is_file() or OUTPUT.read_bytes() != data:
            raise SystemExit('Missing or outdated data/passages.json; run python3 passages.py')
    else:
        OUTPUT.parent.mkdir(exist_ok=True)
        OUTPUT.write_bytes(data)
    print(f'{len(PAIRS)} pairs · data/passages.json')
