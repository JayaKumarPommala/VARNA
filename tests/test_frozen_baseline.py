"""Byte-level regression guard for the unchanged encoding and corpus baseline."""
import hashlib
import json
from pathlib import Path
import unittest

class FrozenBaseline(unittest.TestCase):
    def test_protected_files(self):
        root=Path(__file__).resolve().parents[1]
        manifest=json.loads((root/'tests/frozen-baseline.json').read_text())
        for rel,sha in manifest['files'].items():
            with self.subTest(path=rel):
                with (root/rel).open('rb') as f:
                    self.assertEqual(hashlib.file_digest(f,'sha256').hexdigest(),sha)
