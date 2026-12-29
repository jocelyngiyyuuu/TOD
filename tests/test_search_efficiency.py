import os
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from jarvis_core.file_manager import SmartFileManager
from jarvis_core.text import normalize_text


class SearchEfficiencyTests(unittest.TestCase):
    def test_skip_name_normalization_for_nonmatches(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            for i in range(40):
                (root / f'ordinary-note-{i}.txt').touch()
            (root / 'Báo cáo special.txt').touch()
            manager = SmartFileManager([root])
            with patch('jarvis_core.file_manager.normalize_text', wraps=normalize_text) as normalize:
                rows = manager.search('special', item_type='file')
            self.assertEqual([row['path'].name for row in rows], ['Báo cáo special.txt'])
            self.assertFalse(any(call.args[0] == 'ordinary-note-0.txt' for call in normalize.call_args_list))

    def test_ranking_matches_full_sort_for_many_paths(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            for name in ('Báo cáo', 'bao cao old', 'ß', 'notes'):
                (root / name).mkdir()
                for i in range(24):
                    f = root / name / f'Báo cáo {i:02d}\tfile.txt'
                    f.touch()
                    sec = 1700000000 + i % 3
                    os.utime(f, (sec, sec))
            (root / 'Báo cáo').joinpath('broken').symlink_to('absent')
            manager = SmartFileManager([root, root / 'Báo cáo'])
            with patch('jarvis_core.file_manager.time.time', return_value=1700000100):
                for kind in ('any','folder','file','other'):
                    for query in ('bao cao','file','ß','not present','\t'):
                        terms = normalize_text(query).split()
                        expected = []
                        if terms:
                            for path, entry_kind in manager._walk():
                                if kind != 'any' and kind != entry_kind:
                                    continue
                                name = normalize_text(path.name)
                                if not all(term in normalize_text(path) for term in terms):
                                    continue
                                try:
                                    mtime = path.stat().st_mtime
                                except OSError:
                                    continue
                                score = (100 * (name == ' '.join(terms)) + 40 * name.startswith(' '.join(terms))
                                         + 10 * sum(term in name for term in terms)
                                         + 10 / (1 + max(0, (1700000100 - mtime) / 86400)))
                                expected.append({'path': path, 'type': entry_kind, 'score': score, 'modified': mtime})
                        all_rows = sorted(expected, key=lambda item: (-item['score'], -item['modified'], str(item['path'])))[:100]
                        for limit in (0,1,5,20,200):
                            self.assertEqual(manager.search(query, kind, limit), all_rows[:max(1,min(limit,100))])

    def test_normalization_parity(self):
        import re, unicodedata
        samples = ['ASCII   paths\tTest', '  BÁO CÁO đỀN  ', 'İstanbul', 'Σİ', '\u00a0x\u2003y\n', '\udcff', '\x1cabc\x1f', '', 123, Path('/some/Path')]
        for sample in samples:
            value = unicodedata.normalize('NFD', str(sample).strip().lower())
            value = ''.join(c for c in value if unicodedata.category(c) != 'Mn').replace('đ', 'd')
            expected = re.sub(r'\s+', ' ', value).strip()
            self.assertEqual(normalize_text(sample), expected)
