# corpusdedupe

Paragraph-level near-duplicate removal for plain-text corpora. Each paragraph
is tokenised, cut into overlapping shingles, hashed with BLAKE2b, and scored
against earlier paragraphs with Jaccard similarity.

## Quick start

```
python -m corpusdedupe corpus/ --shingle 5 --threshold 0.9
```

A trimmed report for a two-file corpus:

```
{
  "shingle_size": 5,
  "threshold": 0.9,
  "kept": [{"id": 1, "source": "notes/a.txt", "ordinal": 0, "shingles": 42}],
  "dropped": [{"source": "notes/b.txt", "ordinal": 3, "duplicate_of": 1, "score": 0.94}],
  "summary": {"kept": 1, "dropped": 1, "ratio": 0.5}
}
```

## How it works

Text is lowercased and split on word characters, so punctuation and casing do
not inflate the distance between two paragraphs. Sliding windows of
`--shingle` tokens become BLAKE2b digests; the digests are stored in SQLite and
reused for candidate lookup. A paragraph is dropped when its best Jaccard score
against an already-kept paragraph meets or exceeds `--threshold`.

## Options

| Flag | Default | Meaning |
| --- | --- | --- |
| `corpus` | required | Directory searched recursively for `.txt` files |
| `--shingle` | `5` | Token window size; smaller windows are stricter |
| `--threshold` | `0.9` | Jaccard score at or above which a paragraph is dropped |
| `--json-out` | none | Write the report to a file as well as stdout |
| `--quiet` | off | Suppress the stdout report |

Exit codes: `0` on a completed pass, `2` for a missing directory or an
out-of-range `--shingle` / `--threshold` value.

## Output format

The report lists every kept paragraph with its assigned id and shingle count,
every dropped paragraph with the id it matched and the score that triggered the
drop, and a summary block with the keep/drop totals and the drop ratio.

## Project layout

```
corpusdedupe/shingles.py   tokenising, shingling, hashing, similarity
corpusdedupe/index.py      SQLite fingerprint store and candidate lookup
corpusdedupe/cli.py        argument parsing, corpus walk, report
tests/test_dedupe.py       unit tests for both layers
```

## Development and tests

```
python -m unittest discover -s tests
```

Everything runs on the standard library; there is nothing to install. Tests
cover tokenising, shingle windows, similarity bounds, paragraph splitting and
the threshold guards in the CLI.

## Limitations

- Only `.txt` files are read; other extensions are skipped silently.
- Paragraph order follows sorted file paths, so the first copy wins.
- Very short paragraphs produce fewer shingles than the window and are kept.
- The index is rebuilt per run; there is no persistent cache.

## License

MIT. See `LICENSE`.
