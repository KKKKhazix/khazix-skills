"""Windows hardening regressions for storage-analyzer's report server."""
import contextlib
import ctypes
import io
import json
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'storage-analyzer/scripts'))
import server

WINDOWS = sys.platform == 'win32'
GENERIC_READ = 0x80000000
OPEN_EXISTING = 3
FILE_ATTRIBUTE_NORMAL = 0x80
INVALID_HANDLE_VALUE = ctypes.c_void_p(-1).value


def hold_exclusive(path):
    kernel32 = ctypes.WinDLL('kernel32', use_last_error=True)
    kernel32.CreateFileW.restype = ctypes.c_void_p
    kernel32.CreateFileW.argtypes = [
        ctypes.c_wchar_p, ctypes.c_uint32, ctypes.c_uint32,
        ctypes.c_void_p, ctypes.c_uint32, ctypes.c_uint32, ctypes.c_void_p,
    ]
    kernel32.CloseHandle.argtypes = [ctypes.c_void_p]
    handle = kernel32.CreateFileW(
        str(path), GENERIC_READ, 0, None, OPEN_EXISTING, FILE_ATTRIBUTE_NORMAL, None,
    )
    if not handle or handle == INVALID_HANDLE_VALUE:
        raise ctypes.WinError(ctypes.get_last_error())
    return kernel32, handle


def release(kernel32, handle):
    kernel32.CloseHandle(handle)


@unittest.skipUnless(WINDOWS, 'Windows sharing-lock semantics')
class WindowsHardDeleteTests(unittest.TestCase):
    def _delete_with_locked_file(self, locked_first):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / 'cache'
            root.mkdir()
            names = ('a_locked.bin', 'b_free.txt') if locked_first else ('a_free.txt', 'z_locked.bin')
            for name in names:
                (root / name).write_bytes(b'x' * 1024)
            locked = root / (names[0] if locked_first else names[1])
            free = root / (names[1] if locked_first else names[0])
            kernel32, handle = hold_exclusive(locked)
            try:
                output = io.StringIO()
                with contextlib.redirect_stdout(output):
                    server.hard_delete(str(root))
                self.assertFalse(free.exists(), 'unlocked sibling should be removed')
                self.assertTrue(locked.exists(), 'locked file should remain')
                self.assertTrue(root.exists(), 'partially cleaned directory should remain')
                self.assertIn('skipped 1 locked', output.getvalue())
            finally:
                release(kernel32, handle)

    def test_locked_child_first_still_removes_unlocked_siblings(self):
        self._delete_with_locked_file(locked_first=True)

    def test_locked_child_last_still_reports_progress(self):
        self._delete_with_locked_file(locked_first=False)

    def test_directory_with_only_locked_file_still_raises(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / 'cache'
            root.mkdir()
            locked = root / 'only_locked.bin'
            locked.write_bytes(b'x')
            kernel32, handle = hold_exclusive(locked)
            try:
                with self.assertRaises(PermissionError):
                    server.hard_delete(str(root))
                self.assertTrue(locked.exists())
            finally:
                release(kernel32, handle)


@unittest.skipUnless(WINDOWS, 'Windows Recycle Bin API semantics')
class WindowsTrashFallbackTests(unittest.TestCase):
    def test_locked_child_falls_back_to_unlocked_siblings(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / 'cache'
            root.mkdir()
            (root / 'a_free.txt').write_text('free', encoding='utf-8')
            (root / 'b_locked.bin').write_bytes(b'locked')
            # Shell rejects the whole directory (rc 120), then one child succeeds and one stays locked.
            with patch.object(ctypes.windll.shell32, 'SHFileOperationW', side_effect=[120, 0, 120]) as recycle:
                output = io.StringIO()
                with contextlib.redirect_stdout(output):
                    server._trash_windows(str(root))
            self.assertEqual(recycle.call_count, 3)
            self.assertIn('cleaned 1 item(s), skipped 1 locked', output.getvalue())

    def test_all_children_locked_raises_clear_error(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / 'cache'
            root.mkdir()
            (root / 'a.bin').write_bytes(b'a')
            (root / 'b.bin').write_bytes(b'b')
            with patch.object(ctypes.windll.shell32, 'SHFileOperationW', side_effect=[120, 120, 120]) as recycle:
                with self.assertRaises(OSError) as raised:
                    server._trash_windows(str(root))
            self.assertEqual(recycle.call_count, 3)
            self.assertIn('all items in', str(raised.exception))
            self.assertIn('close the app and retry', str(raised.exception))

    def test_missing_path_with_rc2_is_success(self):
        with tempfile.TemporaryDirectory() as tmp:
            missing = Path(tmp) / 'already-gone'
            with patch.object(ctypes.windll.shell32, 'SHFileOperationW', return_value=2) as recycle:
                server._trash_windows(str(missing))
            recycle.assert_called_once()


@unittest.skipUnless(WINDOWS, 'Windows case-insensitive path semantics')
class WindowsPathNormalizationTests(unittest.TestCase):
    def test_existing_case_variant_is_not_authorized_by_inexact_entry(self):
        # On NTFS directories with case sensitivity enabled, foo and FOO can be
        # distinct existing files. Case folding must never authorize one via the other.
        allowed = r'C:\cache\foo'
        candidate = r'C:\cache\FOO'
        with patch.object(server.os.path, 'lexists', return_value=True):
            self.assertFalse(server.in_allow(candidate, {allowed}))

    def test_missing_path_fallback_still_needs_same_casefolded_name(self):
        allowed = r'C:\cache\foo'
        with patch.object(server.os.path, 'lexists', return_value=False):
            self.assertTrue(server.in_allow(r'C:\cache\FOO', {allowed}))
            self.assertFalse(server.in_allow(r'C:\cache\bar', {allowed}))

    def test_missing_target_with_different_case_stays_allowed(self):
        with tempfile.TemporaryDirectory() as tmp:
            home = Path(tmp).resolve()
            cache = home / 'Cache'
            cache.mkdir()
            target = cache / 'gone.txt'
            target.write_text('x', encoding='utf-8')
            analysis = home / 'analysis.json'
            analysis.write_text(json.dumps({
                'system': {'os': 'Windows'},
                'green': [{'trash_paths': [str(target)]}],
            }), encoding='utf-8')
            with patch.object(server, 'HOME', str(home)):
                _, _, rm_allow, _, _ = server.load(str(analysis))
                resolved = server.validate_path(str(target), 'rm', rm_allow)
                self.assertEqual(os.path.normcase(resolved), os.path.normcase(str(target)))
                target.unlink()
                variant = str(target).swapcase()
                resolved = server.validate_path(variant, 'rm', rm_allow)
                self.assertEqual(os.path.normcase(resolved), os.path.normcase(str(target)))


if __name__ == '__main__':
    unittest.main()
