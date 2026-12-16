# Reproducing the checks

These results describe a Linux x86-64 run with Python 3.12, pandas 2.2.3 and the two parser versions below. The offline suite also ran under Python 3.13. The CI workflow is included for future runs. No hosted CI results are assumed.

## Local checks without a recording

```sh
python -m unittest discover -s tests -v
python -m cs2facts examples/synthetic.json --summary
```

The synthetic fixture includes a repeated marker, an incomplete last window, a change of side and two columns that can disagree. Expect 18 event rows and 10 markers. Of those 18 rows, 12 fall inside, 3 on boundaries, 2 outside and 1 in an unresolved window.

## Optional public recordings

Public fixtures are linked below at fixed revisions. They are not redistributed. Review each source before using it. Keep downloads outside the repository. For each version install only one extra in a fresh virtual environment. From the source root, run `python -m tests.check_demo PATH_TO_FILE.dem` on the first file with either extra or on the second with `.[demo]`. The helper checks the SHA-256 before parsing and issues one extra query per selected table. Use the CLI with `--compare-markers --summary` to reproduce the other cases.

| Recording | `.[demo]` 0.42.2 | `.[legacy]` 0.41.3 |
| --- | --- | --- |
| [A · test_demo.dem](https://github.com/LaihoE/demoparser/blob/2e83bd2b0308d7e04e45067b476441b2026ad3c4/src/parser/test_demo.dem) | 6,342 events and 38 markers | 6,342 events and 38 markers |
| [B · 14197.dem](https://github.com/saul/demofile-net/blob/11452744f0aa870e355796f218a13a321648e8c0/demos/14197.dem) | 5 events, 2 markers, no valid bounds | `EntityNotFound` |
| [C · 14150_ag2.dem](https://github.com/saul/demofile-net/blob/11452744f0aa870e355796f218a13a321648e8c0/demos/14150_ag2.dem) | `IllegalPathOp` | `IllegalPathOp` |
| [D · pov_test.dem](https://github.com/saul/demofile-net/blob/11452744f0aa870e355796f218a13a321648e8c0/demos/pov_test.dem) | `IllegalPathOp` | `IllegalPathOp` |

A parser error exits with code 2 in these cases. No report is written. It does not indicate an empty match. The sample is small and intentionally includes incomplete recordings. It is unsuitable for estimating compatibility across the population of CS2 demos.

### Findings for A

| Check | Observed |
| --- | ---: |
| Distinct start ticks with usable ends | 10 |
| Windows with a usable freeze end | 9 |
| Event rows strictly inside | 5,577 |
| Same tick as a start or end | 437 |
| Outside | 328 |
| Unresolved | 0 |
| Unequal health observations / comparable rows | 263 / 264 |

For each supported version the multiset of `(table, tick)` for A matched the 21 separate queries across 6,380 projected rows. The same check matched 7 rows for B on 0.42.2. B has a start and an end at tick 1, leaving all five events unresolved. The extra queries share the same decoder. They do not validate payload fields, the official scoring rules, native event provenance or the completeness of the parser. A field difference by itself does not establish a bug.

### File hashes

| Recording | SHA-256 |
| --- | --- |
| A | `84a1a4191302bdd2a3bbb5a727842093744b1fb1a228aeec630369e44b622cb2` |
| B | `0961911c64baa1bf4183708d7adc62bbbade2301031b250e10c1efa96c9526c2` |
| C | `19d3e15606135940ebac57300834bad7f1d96c09af7483df017c03e0df6c2e7b` |
| D | `014e645deed269c0cbf1d4e746578332c6dc420192e86a0a82b0ad01855a9be5` |

### Viewer smoke check

Open `viewer.html` without a web server. Switch language, select one player and window, inspect health differences, clear filters, change pages, load a full local report and switch back to synthetic data. A raw input table map should raise an error and leave the previous report clearly labeled. Real reports can be identifying. Use the synthetic fixture in screenshots.

### Sources

- [demoparser Python API](https://github.com/LaihoE/demoparser/blob/2e83bd2b0308d7e04e45067b476441b2026ad3c4/documentation/python/README.md)
- [demoparser2 0.42.2](https://pypi.org/project/demoparser2/0.42.2/) and [0.41.3](https://pypi.org/project/demoparser2/0.41.3/)
- [Additional parser fixtures](https://github.com/saul/demofile-net/tree/11452744f0aa870e355796f218a13a321648e8c0/demos)
