"""Command line entry point for the corpus near-deduper."""

import argparse
import json
import sys
from pathlib import Path

from .index import ParagraphStore
from .shingles import hash_set, jaccard

PARAGRAPH_SEPARATOR = '\n\n'


def read_paragraphs(path):
    """Split one file into non-empty paragraphs on blank lines."""
    raw = path.read_text(encoding='utf-8', errors='replace')
    blocks = [block.strip() for block in raw.split(PARAGRAPH_SEPARATOR)]
    return [block for block in blocks if block]


def iter_corpus(root):
    """Yield every ``.txt`` file below ``root`` in sorted order."""
    for path in sorted(root.rglob('*.txt')):
        if path.is_file():
            yield path


def load_paragraphs(root):
    """Flatten the corpus into (source, ordinal, text) records."""
    records = []
    for path in iter_corpus(root):
        relative = path.relative_to(root).as_posix()
        for ordinal, text in enumerate(read_paragraphs(path)):
            records.append((relative, ordinal, text))
    return records


def dedupe(records, shingle_size, threshold):
    """Keep the first of each near-duplicate group, report the rest."""
    store = ParagraphStore(':memory:')
    kept = []
    dropped = []
    try:
        for source, ordinal, text in records:
            hashes = hash_set(text, shingle_size)
            best_id = None
            best_score = 0.0
            for paragraph_id, shared in store.candidates(hashes):
                score = jaccard(hashes, shared)
                if score > best_score:
                    best_score = score
                    best_id = paragraph_id
            if best_score >= threshold:
                dropped.append({
                    'source': source,
                    'ordinal': ordinal,
                    'duplicate_of': best_id,
                    'score': round(best_score, 4),
                })
                continue
            paragraph_id = store.add(source, ordinal, text, hashes)
            kept.append({
                'id': paragraph_id,
                'source': source,
                'ordinal': ordinal,
                'shingles': len(hashes),
            })
    finally:
        store.close()
    return kept, dropped


def build_report(kept, dropped, shingle_size, threshold):
    """Assemble the JSON-ready report for one pass."""
    total = len(kept) + len(dropped)
    ratio = round(len(dropped) / total, 4) if total else 0.0
    return {
        'shingle_size': shingle_size,
        'threshold': threshold,
        'kept': kept,
        'dropped': dropped,
        'summary': {
            'kept': len(kept),
            'dropped': len(dropped),
            'ratio': ratio,
        },
    }


def parse_args(argv=None):
    parser = argparse.ArgumentParser(
        prog='corpusdedupe',
        description='Remove near-duplicate paragraphs from a text corpus.',
    )
    parser.add_argument('corpus', type=Path, help='directory holding .txt files')
    parser.add_argument('--shingle', type=int, default=5, dest='shingle_size',
                        help='token window size (default: 5)')
    parser.add_argument('--threshold', type=float, default=0.9,
                        help='Jaccard score that triggers a drop (default: 0.9)')
    parser.add_argument('--json-out', type=Path, default=None,
                        help='also write the report to this file')
    parser.add_argument('--quiet', action='store_true',
                        help='suppress the stdout report')
    return parser.parse_args(argv)


def main(argv=None):
    args = parse_args(argv)
    if args.shingle_size < 1:
        print('shingle size must be at least 1', file=sys.stderr)
        return 2
    if not 0.0 < args.threshold <= 1.0:
        print('threshold must fall in (0, 1]', file=sys.stderr)
        return 2
    if not args.corpus.is_dir():
        print(f'corpus directory not found: {args.corpus}', file=sys.stderr)
        return 2
    records = load_paragraphs(args.corpus)
    kept, dropped = dedupe(records, args.shingle_size, args.threshold)
    report = build_report(kept, dropped, args.shingle_size, args.threshold)
    payload = json.dumps(report, indent=2)
    if args.json_out:
        args.json_out.write_text(payload + '\n', encoding='utf-8')
    if not args.quiet:
        print(payload)
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
