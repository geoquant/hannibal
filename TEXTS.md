# Reading the crossing in parallel

[Seven paired extracts](data/passages.json) follow the march from the Island to Italy. The titles and questions are editorial. Each `quote` gives the words of one English translation. Agreement between accounts need not mean independent testimony.

- **Polybius**, *The Histories of Polybius*, vol. I, translated by **Evelyn S. Shuckburgh**. [Project Gutenberg 44125](https://www.gutenberg.org/ebooks/44125), book III, chapters 47–56.
- **Livy**, *The History of Rome*, books IX–XXVI, translated by **D. Spillan and Cyrus R. Edmonds**. [Project Gutenberg 10907](https://www.gutenberg.org/ebooks/10907), book XXI, chapters 31–38.

Both English editions are public domain in the United States. See [source and reuse notes](SOURCES.md).

## Checking a quotation

`ref` means book.chapter. `lines` counts from 1, inclusive, including the header and blank lines of the plain-text file pinned in [sources.json](sources.json). A quotation can begin or end partway through a line. Links point to the online text with a browser text fragment for the opening words. If highlighting is unavailable, search for those words. Online files may change; the line numbers refer to the pinned editions.

For example, `view` pairs Polybius 3.54 (9931–9948) with Livy 21.35 (6397–6407). **Padus** is the Po. Shuckburgh distinguishes pointing to the plains from indicating the direction of Rome. Livy describes a halt after setting out at dawn. Neither passage supplies coordinates for the observer. See [the viewpoint experiment](RESEARCH.md).

## Reproduce

With the two verified texts already cached, run from the project root (Python 3.10+, standard library):

```sh
python3 passages.py          # regenerate data/passages.json
python3 passages.py --check  # compare byte for byte without rewriting
```

The extractor uses `atlas.source()` to verify both SHA-256 digests without downloading files. It selects sentence boundaries within the listed lines, omits chapter labels and the intervening “The descent.” sidenote in Polybius 3.54, and joins wrapped lines and paragraphs with spaces. It preserves spelling and punctuation. No narrative words have been inserted or omitted within a quotation.
