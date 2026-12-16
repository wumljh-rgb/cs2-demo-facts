# CS2 Demo Facts

[简体中文](README.zh-CN.md) · [Field guide](docs/format.md) · [Reproduce the checks](docs/validation.md) · [Contribute](CONTRIBUTING.md)

Which events landed on a round boundary? Did a parser query return the same marker twice? Why might `health` and `user_health` disagree in one row?

This Python library and offline viewer turn one Counter-Strike 2 recording or a set of event tables into an inspectable timeline. Each selected row retains its type, tick and zero-based table position. You can select any participant in a row and trace what happened across a change of side. It computes no official scores or player ratings.

## See it in a minute

Download the source and open [viewer.html](viewer.html) locally. No server, sign-in or package install is needed for the embedded synthetic example.

1. Select **Health differences**. Three rows have unequal observations.
2. Look at tick **228**. The event says `health = 72` while the attached participant field says `user_health = 100`. The viewer keeps both. Nothing here establishes when either field was sampled.
3. Clear filters and select **boundary**. Three events are deliberately left unassigned. A row on a shared tick cannot resolve its own order relative to the marker.

## Run offline

From the source directory, use Python 3.10+ for the standard-library core. Each output path must be new.

```sh
python -m cs2facts examples/synthetic.json --summary
python -m cs2facts examples/synthetic.json -o sample-report.json
python -m unittest discover -s tests
```

Choose **Open report** in the viewer to read `sample-report.json`. The example has 18 event rows across four statuses, plus 10 marker rows. `--summary` omits the tables of individual rows and cannot drive the viewer.

## Read a local recording

In a fresh virtual environment, install one optional [demoparser2](https://github.com/LaihoE/demoparser) binding. The viewer and examples live in this source archive. The installed wheel supplies the CLI and Python API.

```sh
python -m pip install ".[demo]"
python -m cs2facts match.dem --compare-markers -o match-report.json
```

The `demo` extra pins 0.42.2. For comparisons with 0.41.3 use `.[legacy]` in a different environment. The four additional queries requested by `--compare-markers` compare tick multiplicity for each marker type. Both calls go through the same parser. A match checks consistency only. Read the [compatibility table](docs/validation.md) before interpreting failures. Some recordings cannot be decoded by these versions.

## Use from Python

```python
from cs2facts import from_json, select_events

report = from_json("examples/synthetic.json")
for event in select_events(report, player="P001", window=2):
    print(event["tick"], event["type"], event["row"])
```

This prints three rows. P001 appears as the subject once and the attacker twice. For another parser, pass a dictionary of supported table names and lists of records directly to `analyze(tables)`. Use `tick_rate=64` only if you have verified the rate independently.

## Privacy and limits

- Use one trusted local recording per invocation. Parsing uses a native library and holds input tables in memory. Unsupported recordings can fail. Review logs before sharing.
- Real names, account numbers, raw text, local paths and the alias lookup are omitted from projected records. Timing and behavior can still identify a match. Keep real reports private and report issues with synthetic data.
- A window is a group of strictly bounded observations. Warm-up, restart and other markers can appear. A window index cannot establish a regulation round, a scoring cutoff or a half.
- The viewer opens full `cs2facts/v1` JSON locally, up to 40 MiB, 150,000 event rows and 5,000 windows. For larger datasets use Python.

## License

[MIT](LICENSE). The optional parser is installed separately. No game recordings, radar imagery or third-party binaries are included. This is an independent community tool.
