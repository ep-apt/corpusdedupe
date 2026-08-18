"""Tests for shingle hashing and corpus-level dedupe."""

import tempfile
import unittest
from pathlib import Path

from corpusdedupe.cli import dedupe, load_paragraphs, main
from corpusdedupe.shingles import hash_set, jaccard, shingles, tokenize


class ShingleTests(unittest.TestCase):
    def test_tokenize_lowercases_and_splits(self):
        self.assertEqual(
            tokenize('Shell Profiles, Revisited!'),
            ['shell', 'profiles', 'revisited'],
        )

    def test_shingles_overlap(self):
        self.assertEqual(
            shingles(['a', 'b', 'c', 'd'], 3),
            {('a', 'b', 'c'), ('b', 'c', 'd')},
        )

    def test_short_text_yields_no_shingles(self):
        self.assertEqual(shingles(['a', 'b'], 5), set())

    def test_zero_size_rejected(self):
        with self.assertRaises(ValueError):
            shingles(['a'], 0)

    def test_jaccard_bounds(self):
        self.assertEqual(jaccard(set(), set()), 1.0)
        self.assertEqual(jaccard({'a'}, {'b'}), 0.0)
        self.assertEqual(jaccard({'a', 'b'}, {'a', 'b'}), 1.0)

    def test_identical_text_shares_hashes(self):
        text = 'the same paragraph written twice over'
        self.assertEqual(hash_set(text, 3), hash_set(text, 3))


class CorpusTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def write(self, name, text):
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding='utf-8')
        return path

    def test_paragraphs_split_on_blank_lines(self):
        self.write('a.txt', 'first block\n\nsecond block\n\n')
        records = load_paragraphs(self.root)
        self.assertEqual([r[2] for r in records], ['first block', 'second block'])

    def test_near_duplicates_are_dropped(self):
        base = ' '.join(f'token{i}' for i in range(30))
        self.write('a.txt', base)
        self.write('b.txt', base + ' extra')
        kept, dropped = dedupe(load_paragraphs(self.root), 5, 0.9)
        self.assertEqual(len(kept), 1)
        self.assertEqual(len(dropped), 1)
        self.assertEqual(dropped[0]['duplicate_of'], kept[0]['id'])

    def test_threshold_out_of_range(self):
        self.write('a.txt', 'one paragraph only')
        self.assertEqual(main([str(self.root), '--threshold', '1.5']), 2)

    def test_missing_corpus_directory(self):
        self.assertEqual(main([str(self.root / 'missing')]), 2)


if __name__ == '__main__':
    unittest.main()
