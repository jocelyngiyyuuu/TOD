import os
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from jarvis_core.file_manager import SmartFileManager


class RecentParity(unittest.TestCase):
    def test_order_types_and_limit(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            for name in ('one', 'two', 'skip'):
                (root / name).mkdir()
                for i in range(44):
                    p = root / name / f'ghi chú\n{i}'
                    p.touch()
                    os.utime(p, ns=(0, 1700000000000000000 + i % 5))
            (root / 'loop').symlink_to(root)
            (root / 'broken').symlink_to('absent')
            (root / 'link').symlink_to(root / 'one' / 'ghi chú\n1')
            manager = SmartFileManager([root, root / 'two'], {'skip'})
            for kind in ('file', 'folder', 'any', 'other'):
                for limit in (0, 10, 200):
                    with self.subTest(kind=kind, limit=limit):
                        self.assertEqual(manager.recent(limit, kind, native=True),
                                         manager.recent(limit, kind, native=False))

    def test_small_folder_avoids_worker(self):
        from unittest.mock import patch
        with TemporaryDirectory() as folder, patch.dict(os.environ, TOD_RUST_RECENT="1"):
            (Path(folder) / "note").touch()
            manager = SmartFileManager([folder])
            with patch("subprocess.check_output", side_effect=AssertionError("unneeded worker")):
                self.assertEqual(manager.recent(), manager.recent(native=False))

    def test_worker_failure_keeps_python_results(self):
        from unittest.mock import patch
        with TemporaryDirectory() as folder, patch.dict(os.environ, TOD_RUST_RECENT="1"):
            root = Path(folder)
            (root / 'child').mkdir()
            (root / 'child' / 'file').touch()
            manager = SmartFileManager([root])
            with patch("subprocess.check_output", side_effect=FileNotFoundError) as worker:
                self.assertEqual(manager.recent(), manager.recent(native=False))
                worker.assert_called_once()

    def test_invalid_skip_never_becomes_a_root(self):
        with TemporaryDirectory() as folder:
            manager = SmartFileManager([folder], {'skip\0split'})
            with self.assertRaises(ValueError):
                manager.recent(native=True)

    def test_flat_folder_is_listed_once(self):
        from unittest.mock import patch
        with TemporaryDirectory() as folder, patch.dict(os.environ, TOD_RUST_RECENT="1"):
            root = Path(folder)
            (root / 'note').touch()
            (root / 'again').symlink_to(root)
            (root / 'missing').symlink_to('absent')
            manager = SmartFileManager([root])
            for kind in ('folder', 'file', 'any'):
                expected = manager.recent(10, kind, native=False)
                with patch('os.scandir', wraps=os.scandir) as scan:
                    self.assertEqual(manager.recent(10, kind), expected)
                    self.assertEqual(scan.call_count, 1)
