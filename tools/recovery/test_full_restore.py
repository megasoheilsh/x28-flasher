"""Full-backup restore: synthetic partitions and a fake DA, never real hardware."""
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import full_restore as fr


class FullRestoreTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.table = []
        for index, (name, data) in enumerate((
            ('proinfo', b'UNIT-IDENTITY-OK'),
            ('misc', b'MISC-SELECTION!!'),
            ('rootfs_a', b'ROOTFS-A-BYTES' + b'!' * 18),
            ('preloader', b'PRELOADER-BYTES!'),
        )):
            path = self.root / f'{name}.bin'
            path.write_bytes(data)
            self.table.append({'index': index, 'name': name, 'offset': index * 0x1000,
                               'size': len(data), 'erase_size': 16, 'sha256': fr.digest(data), 'image': str(path)})

    def test_restore_order_writes_highest_index_first(self):
        self.assertEqual([p['name'] for p in fr.restore_order(self.table)],
                         ['preloader', 'rootfs_a', 'misc', 'proinfo'])

    def fake_da(self, live):
        table = self.table

        class FakeDA:
            def readflash(self, addr, length, filename, **kwargs):
                part = next(p for p in table if p['offset'] <= addr < p['offset'] + p['size'])
                off = addr - part['offset']
                Path(filename).write_bytes(live[part['name']][off:off + length])
                return True

            def writeflash(self, addr, length, filename, **kwargs):
                part = next(p for p in table if p['offset'] <= addr < p['offset'] + p['size'])
                off = addr - part['offset']
                data = bytearray(live[part['name']])
                data[off:off + length] = Path(filename).read_bytes()
                live[part['name']] = bytes(data)
                return True

        return FakeDA()

    def test_matching_partitions_are_skipped_and_changed_ones_are_rewritten(self):
        live = {p['name']: (b'CHANGED!!!!!!!!!!!'[:p['size']] if p['name'] == 'misc' else Path(p['image']).read_bytes())
                for p in self.table}
<<<<<<< HEAD
        out, wrote, matched, skipped = fr.run_session(self.fake_da(live), self.table, self.root, skip=(), target='misc')
=======
        out, wrote, matched, skipped = fr.run_session(self.fake_da(live), self.table, self.root, skip=())
>>>>>>> 62487a576c79ea2ee1c81bb31a1f556d7c4cd5c1
        self.assertEqual(wrote, ['misc'])
        self.assertEqual(set(matched), {'proinfo', 'rootfs_a', 'preloader'})
        self.assertEqual(skipped, [])
        self.assertEqual(fr.digest(live['misc']), self.table[1]['sha256'])
        events = [json.loads(line) for line in (out / 'journal.jsonl').read_text().splitlines()]
<<<<<<< HEAD
        self.assertEqual(events[0]['target'], 'misc')
=======
>>>>>>> 62487a576c79ea2ee1c81bb31a1f556d7c4cd5c1
        self.assertEqual(events[-1]['status'], 'ALL_PARTITIONS_VERIFIED')

    def test_degraded_partitions_are_not_written(self):
        live = {p['name']: Path(p['image']).read_bytes() for p in self.table}
        live['rootfs_a'] = b'X' * self.table[2]['size']
        writes = []
        da = self.fake_da(live)
        original = da.writeflash

        def guarded(addr, length, filename, **kwargs):
            part = next(p for p in self.table if p['offset'] <= addr < p['offset'] + p['size'])
            writes.append(part['name'])
            if part['name'] == 'rootfs_a':
                raise AssertionError('degraded partition must not be written')
            return original(addr, length, filename, **kwargs)

        da.writeflash = guarded
        out, wrote, matched, skipped = fr.run_session(da, self.table, self.root, skip={'rootfs_a'})
        self.assertEqual(wrote, [])
        self.assertEqual(skipped, ['rootfs_a'])
        self.assertIn('proinfo', matched)
        self.assertNotIn('rootfs_a', writes)

<<<<<<< HEAD
=======
<<<<<<< HEAD
>>>>>>> 62487a576c79ea2ee1c81bb31a1f556d7c4cd5c1
    def test_phrase_names_the_unit_or_the_chosen_partitions(self):
        self.assertEqual(fr.phrase('abcd' * 16, False, True),
                         'WRITE write all-partitions FROM-BACKUP abcdabcdabcd NO-UART')
        self.assertEqual(fr.phrase('abcd' * 16, False, names=['misc']),
                         'WRITE write misc FROM-BACKUP abcdabcdabcd')

    def test_only_accepts_a_name_or_an_mtd_index(self):
        self.assertEqual([p['name'] for p in fr.select_partitions(self.table, '')],
                         [p['name'] for p in self.table])
        self.assertEqual([p['name'] for p in fr.select_partitions(self.table, 'misc,mtd0')],
                         ['proinfo', 'misc'])
        self.assertEqual([p['name'] for p in fr.select_partitions(self.table, 'preloader, 1')],
                         ['misc', 'preloader'])
        with self.assertRaisesRegex(ValueError, 'unknown partition'):
            fr.select_partitions(self.table, 'nope')
<<<<<<< HEAD
=======
=======
    def test_phrase_names_the_unit(self):
        self.assertEqual(fr.phrase('abcd' * 16, False, True),
                         'WRITE write all-partitions FROM-BACKUP abcdabcdabcd NO-UART')
>>>>>>> 359aa480fff0c2bfdf85ad721478fe5170be7a2c
>>>>>>> 62487a576c79ea2ee1c81bb31a1f556d7c4cd5c1

    def test_offline_main_accepts_a_verified_backup(self):
        loader = self.root / 'loader'
        loader.write_bytes(b'da')
        backup = self.root / 'bk'
        backup.mkdir()
        (backup / 'images').mkdir()
        for p in self.table:
            Path(p['image']).replace(backup / 'images' / f"mtd{p['index']:02d}-{p['name']}.bin")
            p['image'] = str(backup / 'images' / f"mtd{p['index']:02d}-{p['name']}.bin")
        with patch.object(fr, 'verified_backup', return_value=(self.table, {p['name']: p for p in self.table})), \
             patch.object(fr, 'host_identity', return_value='host'), \
             patch.object(fr.sys, 'argv', ['full_restore.py', '--backup', str(backup), '--loader', str(loader)]):
            fr.main()


if __name__ == '__main__':
    unittest.main()
