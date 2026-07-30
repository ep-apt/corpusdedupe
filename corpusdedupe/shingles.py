"""Tokenising, shingling, hashing and similarity helpers.

A paragraph is reduced to a set of fixed-width token windows. Each window is
hashed so that comparisons work on short digests rather than raw text, which
keeps the SQLite index small and the similarity pass predictable.
"""

import hashlib
import re

TOKEN_RE = re.compile(r"[a-z0-9']+")
SEPARATOR = '\x1f'


def tokenize(text):
    """Lowercase the text and return the word tokens it contains."""
    return TOKEN_RE.findall(text.lower())


def shingles(tokens, size):
    """Return every overlapping window of ``size`` tokens."""
    if size <= 0:
        raise ValueError('shingle size must be positive')
    if len(tokens) < size:
        return set()
    return {tuple(tokens[i:i + size]) for i in range(len(tokens) - size + 1)}


def shingle_hash(window):
    """Hash one token window into a stable 64-bit hexadecimal digest."""
    joined = SEPARATOR.join(window)
    return hashlib.blake2b(joined.encode('utf-8'), digest_size=8).hexdigest()


def hash_set(text, size):
    """Tokenise, shingle and hash a paragraph in one step."""
    return {shingle_hash(window) for window in shingles(tokenize(text), size)}


def jaccard(left, right):
    """Jaccard similarity of two hash sets, treating empty sets as equal."""
    if not left and not right:
        return 1.0
    union = left | right
    if not union:
        return 1.0
    return len(left & right) / len(union)
