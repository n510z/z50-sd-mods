"""Use temporary directories and the local WP Thumb image. No hardware access."""
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
import unittest

from settings_wp import BANK, MASK, Prefs, change, current, scan, snapshot
from test_menu import CARD, Lab
from test_mods import apply, labels


class WPSettings(unittest.TestCase):
    def setUp(self):
        d = TemporaryDirectory()
        self.addCleanup(d.cleanup)
        self.root = Path(d.name)
        for src in CARD.iterdir():
            if src.is_file() and src.name not in BANK:
                (self.root / src.name).write_bytes(src.read_bytes() if src.suffix == '.Z50' else b'present')

    def files(self):
        return snapshot(self.root)[0]

    def test_roundtrip(self):
        m = Lab()
        self.assertGreater(m.parse(), 1)
        apply(m, 'LAGOON')
        a = bytes(m.written['A:\\Z50A.CFG'])
        (self.root / BANK[1]).write_bytes(a)
        before = current(self.files())[1]
        self.assertEqual((before.generation, before.theme), (1, 5))
        self.assertTrue(any(before.colors))
        self.assertTrue(change(self.root, False, 'SD Picture Control', 2))
        self.assertFalse(change(self.root, False, 'SD PICTURE CONTROL'))
        self.assertEqual(self.files()[BANK[1]], a)
        bank, after, damaged = current(self.files())
        self.assertEqual((bank, after.generation, after.disabled, damaged), (BANK[0], 2, 4, []))
        self.assertEqual((after.theme, after.colors), (5, before.colors))
        m = Lab()
        m.files.update({'A:\\' + n: self.files()[n] for n in BANK})
        self.assertGreater(m.parse(), 1)
        self.assertNotIn('SD PICTURE CONTROL', labels(m))
        apply(m, 'SD PICTURE CONTROL')
        self.assertEqual(bytes(m.written['A:\\Z50A.CFG']),
                         Prefs(3, 0, before.theme, before.colors).pack())

    def test_master_and_modes(self):
        change(self.root, False, 'LIVE GUIDES')
        change(self.root, False)
        packages, invalid = scan(self.files())
        self.assertFalse(invalid)
        self.assertNotIn(6, packages)
        self.assertTrue(all(not modes for _, modes in packages.values()))
        change(self.root, False, 'GAMES')
        self.assertEqual(current(self.files())[1].disabled, 1 | (1 << 9) | (1 << 4))
        change(self.root, True)
        packages, _ = scan(self.files())
        self.assertEqual([packages[i][1] for i in (1, 2, 4, 7, 9)],
                         [['видео'], ['фото', 'видео'], [], ['фото'], []])

    def test_wrap_and_invalid(self):
        (self.root / BANK[1]).write_bytes(Prefs(MASK).pack())
        (self.root / BANK[0]).write_bytes(Prefs(MASK-1, 4).pack())
        change(self.root, False, 'GAMES')
        self.assertEqual(current(self.files())[1], Prefs(0, 16))
        for damaged in (b'X', Prefs(3).pack(), self.files()[BANK[0]][:-1] + b'!'):
            (self.root / BANK[0]).write_bytes(damaged)
            self.assertEqual(current(self.files()), (BANK[1], Prefs(MASK), [BANK[0]]))
            self.assertTrue(scan(self.files())[0][4][1])
            with self.assertRaises(ValueError):
                change(self.root, False)
        (self.root / BANK[1]).write_bytes(b'')
        self.assertFalse(scan(self.files())[0][4][1])
        with self.assertRaises(ValueError):
            change(self.root, True)

    def test_slot_guard(self):
        for name, slot in [('APPS', 1), ('MARIO', None)]:
            with self.assertRaises(ValueError):
                change(self.root, False, name, slot)
        (self.root / 'MOD08.Z50').write_bytes((self.root / 'MOD03.Z50').read_bytes())
        with self.assertRaises(ValueError):
            change(self.root, False, 'APPS')
        self.assertTrue(change(self.root, False, 'APPS', 8))
        self.assertEqual(current(self.files())[1].disabled, 1 << 8)
        (self.root / 'MOD08.Z50').write_bytes(b'BAD\n')
        with self.assertRaises(ValueError):
            change(self.root, True)

    def test_changed_files_or_failed_replace(self):
        orig = snapshot
        count = 0

        def swap(root):
            nonlocal count
            count += 1
            if count == 2:
                (root / 'MOD04.Z50').write_bytes(b'Z50MOD 1|B|NEW\napp|LEVEL.NKA|LEVEL\n')
            return orig(root)
        with patch('settings_wp.snapshot', swap), self.assertRaises(ValueError):
            change(self.root, False, 'GAMES')
        with patch('settings_wp.os.replace', side_effect=OSError), self.assertRaises(OSError):
            change(self.root, False, 'NEW')
        self.assertFalse(any(self.root.glob('*.TMP')))
        self.assertTrue(all(n not in self.files() for n in BANK))


if __name__ == '__main__':
    unittest.main()
