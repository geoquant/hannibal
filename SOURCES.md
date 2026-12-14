# Source library

The [manifest](sources.json) pins specific files by SHA-256. It contains URLs and metadata, not the editions themselves. The other links below are for consultation. Free to read does not mean free to redistribute.

## The accounts

| Source | Start here | Use and rights |
|---|---|---|
| Polybius, *Histories*, E. S. Shuckburgh | [Vol. I](https://www.gutenberg.org/ebooks/44125), especially 3.47–56 · [Vol. II](https://www.gutenberg.org/ebooks/44126) | Public domain in the US per Project Gutenberg. Book III is in Vol. I. Separate the translator’s notes from Polybius. |
| Livy, *History of Rome*, D. Spillan and C. R. Edmonds editions | [Books IX–XXVI](https://www.gutenberg.org/ebooks/10907) and [XXVII–XXXVI](https://www.gutenberg.org/ebooks/12582) | Public domain in the US per Project Gutenberg. Together they include all of XXI–XXX. Not the Penguin translation. |
| Polybius, Greek, ed. Theodor Büttner-Wobst | [Perseus TEI](https://github.com/PerseusDL/canonical-greekLit/blob/daa9bbe6fd77ade271b9fd90838dddd1edb6ea55/data/tlg0543/tlg001/tlg0543.tlg001.perseus-grc2.xml) | File header specifies [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/). Check the source language before imposing a strict spatial constraint. |
| Livy, Latin | [Perseus TEI](https://github.com/PerseusDL/canonical-latinLit/blob/ec4cd4eacc2fb15239e769bb45e8cc4770ee2412/data/phi0914/phi001/phi0914.phi001.perseus-lat2.xml) · [Book XXI online](https://www.thelatinlibrary.com/livy/liv.21.shtml) | Treat the digital editions as reference-only until their precise reuse terms are established. |
| Polybius, alternate English rendering | [3.48](https://penelope.uchicago.edu/Thayer/E/Roman/Texts/Polybius/3*.html#48) · [3.54](https://penelope.uchicago.edu/Thayer/E/Roman/Texts/Polybius/3*.html#54) at LacusCurtius | Compare translation choices; this is not a second ancient witness. Link only. |
| Strabo, *Geography* | [4.6.12](https://penelope.uchicago.edu/Thayer/E/Roman/Texts/Strabo/4F*.html#6.12.5) | Passes, peoples and the Taurini. Read the editorial footnote on the attribution to Polybius. Link only. |
| Cornelius Nepos, *Hannibal* | [Chapter 3](https://www.attalus.org/translate/nepos23.html#3) | Short biographical comparison, not a detailed itinerary. Link only. |

Project Gutenberg: check [reuse terms](https://www.gutenberg.org/policy/permission.html), including the distinction between underlying works and Project Gutenberg branding, and copyright in your jurisdiction.

## Prior work, including disagreement

- **Computational precedent:** Emilio Berti and Fritz Vollrath, [*Energy costs of Hannibal’s alpine crossing*](https://pmc.ncbi.nlm.nih.gov/articles/PMC13367890/) (2026, open access, CC BY 4.0). Their model favors Traversette. A claim about energy cost is not evidence of a particular observation point.
- **Reproducible data:** Emilio Berti, [Zenodo record 20622647](https://zenodo.org/records/20622647), CC BY 4.0. The paper cites [the concept DOI](https://doi.org/10.5281/zenodo.19496894). We pin this version, including the DEM, paths and elevation profiles in `data.zip`. Author-supplied R code is available separately. Check underlying data terms before republishing individual layers.
- **Geology and biomarkers:** W. C. Mahaney et al., [I: History and geological reconstruction](https://doi.org/10.1111/arcm.12231) and [II: Chemical biomarkers and microbial signatures](https://doi.org/10.1111/arcm.12228). Activity by animals is not an identification of a specific expedition. Publisher access may vary.
- **Alternative readings:** [Kuhle and Kuhle on the Traversette rockfall](https://doi.org/10.1111/j.1475-4754.2011.00633.x) addresses an earlier geological argument, not the later microbial study. [Smithsonian’s account](https://www.smithsonianmag.com/history/how-hannibal-crossed-the-alps-180963671/) discusses uncertainty around dating the deposits.
- **History of the debate:** [*Tall talks about elephants: Hannibal’s crossing through disciplines*](https://doi.org/10.1093/hisres/htaf020). Useful for spotting arguments carried across disciplines without their caveats.

## Geography

- [Pleiades](https://pleiades.stoa.org/): ancient place identities, alternative names and provenance. Preserve uncertainty and cite individual records.
- [Copernicus DEM](https://registry.opendata.aws/copernicus-dem/): a second modern surface model for sensitivity tests, not a reconstruction of ancient terrain. [Pinned tiles](copernicus.json) · [Attribution and results](VISIBILITY.md) · [Licence and required credit](https://dataspace.copernicus.eu/explore-data/data-collections/copernicus-contributing-missions/collections-description/COP-DEM).

## Discovery on X

A bounded archive search for Hannibal with Alpine passes, GIS, visualizations, energy models and AI found [an early Google Earth project mention](https://x.com/seen_on_earth/status/56906129195794432), [discussion of Berti and Vollrath’s model](https://x.com/SPQR_Stories/status/2074784146426048826) and [a call to compare multiple lines of evidence](https://x.com/_Apari1/status/2109086833959383098). These posts are leads, not historical evidence. No claim of novelty follows from this search.
