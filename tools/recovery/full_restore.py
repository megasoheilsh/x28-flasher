#!/usr/bin/env python3
"""Restore every image from a verified X28 backup over USB.

Dry-run is offline; --write needs approval and a typed phrase. No automatic reboot or retry.
Partitions whose live contents already match the backup are left untouched. Best-effort
partitions the backup could not read in full (DEGRADED.json) are skipped, not written as 0xFF.
Writes run from the last MTD index to the first so the preloader is last.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import sys
import tempfile
import time

from common import DEFAULT_BACKUP, PRIVATE, VENDOR_DA, ensure_venv, loaded_code_matches, sha256_file
from restore_entry import DA_HASH, check_uart, check_unit, host_identity, open_da, save
from slot_entry import verified_backup
from usb_backup import CHUNK, DEGRADED


def digest(data):
    return hashlib.sha256(data).hexdigest()


def tools_digest():
    here = Path(__file__).parent
    names = ('full_restore.py', 'slot_entry.py', 'restore_entry.py', 'common.py', 'usb_backup.py',
             'read_by_name.py', 'write_verify.py', 'setup_mtkclient.py')
    return digest(b''.join((here / n).read_bytes() for n in names))


def degraded_names(backup):
    path = backup / DEGRADED
    if not path.is_file():
        return set()
    data = json.loads(path.read_text())
    if not isinstance(data, dict):
        raise ValueError('DEGRADED.json is not a partition map')
    return set(data)


<<<<<<< HEAD
=======
<<<<<<< HEAD
>>>>>>> 62487a576c79ea2ee1c81bb31a1f556d7c4cd5c1
def phrase(unit_sha, same_disk, no_uart=False, names=None):
    """names=None means every captured partition. A short list is named; a longer one is bound by a hash of the sorted names."""
    if not names:
        target = 'all-partitions'
    elif len(names) <= 4:
        target = '+'.join(names)
    else:
        target = f'{len(names)}-partitions-{digest(",".join(names).encode())[:12]}'
    text = f'WRITE write {target} FROM-BACKUP {unit_sha[:12]}'
    return text + (' NO-UART' if no_uart else '') + (' SAME-DISK' if same_disk else '')


def select_partitions(table, only):
    """only: comma-separated names, mtd indexes (mtd29 or 29), or empty for the whole table."""
    text = (only or '').strip()
    if not text:
        return list(table)
    by_name = {p['name']: p for p in table}
    by_index = {p['index']: p for p in table}
    chosen, missing = [], []
    for token in (part.strip() for part in text.split(',')):
        if not token:
            continue
        if token in by_name:
            chosen.append(by_name[token])
            continue
        index = token[3:] if token.startswith('mtd') else token
        if index.isdigit() and int(index) in by_index:
            chosen.append(by_index[int(index)])
        else:
            missing.append(token)
    if missing or not chosen:
        raise ValueError('unknown partition: ' + ', '.join(missing or ['(none)']))
    names = {p['name'] for p in chosen}
    return [p for p in table if p['name'] in names]


<<<<<<< HEAD
=======
=======
def phrase(unit_sha, same_disk, no_uart=False):
    text = f'WRITE write all-partitions FROM-BACKUP {unit_sha[:12]}'
    return text + (' NO-UART' if no_uart else '') + (' SAME-DISK' if same_disk else '')


>>>>>>> 359aa480fff0c2bfdf85ad721478fe5170be7a2c
>>>>>>> 62487a576c79ea2ee1c81bb31a1f556d7c4cd5c1
def copy_piece(src, dest, offset, length):
    dest.unlink(missing_ok=True)
    with open(src, 'rb') as stream, open(dest, 'wb') as out:
        stream.seek(offset)
        left = length
        while left:
            block = stream.read(min(1 << 20, left))
            if not block:
                break
            out.write(block)
            left -= len(block)
    if dest.stat().st_size != length:
        raise ValueError(f'source piece at +{offset:#x} is short')


def hash_live(da, part, work, chunk=CHUNK, say=print):
    """SHA-256 of the live partition, read in pieces. Raises if a piece fails."""
    hasher = hashlib.sha256()
    tmp = work / f'read-{part["name"]}.chunk'
    for off in range(0, part['size'], chunk):
        n = min(chunk, part['size'] - off)
        tmp.unlink(missing_ok=True)
        ack = da.readflash(addr=part['offset'] + off, length=n, filename=str(tmp), parttype=None, display=True)
        got = tmp.stat().st_size if tmp.is_file() else 0
        if ack is not True or got != n:
            tmp.unlink(missing_ok=True)
            raise ValueError(f'STOP: read of {part["name"]} at +{off:#x} failed; no retry or reboot')
        hasher.update(tmp.read_bytes())
        say(f'\r  {part["name"]}: {off + n >> 20} of {part["size"] >> 20} MiB read', end='')
    tmp.unlink(missing_ok=True)
    say('')
    return hasher.hexdigest()


def write_image(da, part, work, chunk=CHUNK, say=print):
    """Program the backup image in erase-aligned pieces. Raises if a piece is not acknowledged."""
    image = Path(part['image'])
    tmp = work / f'write-{part["name"]}.chunk'
    for off in range(0, part['size'], chunk):
        n = min(chunk, part['size'] - off)
        copy_piece(image, tmp, off, n)
        say(f'\r  {part["name"]}: writing {off + n >> 20} of {part["size"] >> 20} MiB', end='')
        ack = da.writeflash(addr=part['offset'] + off, length=n, filename=str(tmp), parttype=None, display=True)
        tmp.unlink(missing_ok=True)
        if ack is not True:
            raise ValueError(f'STOP: write of {part["name"]} at +{off:#x} was not acknowledged; no retry or reboot')
    say('')


def restore_order(table):
    """Highest MTD index first so boot ROM / preloader stay until the rest is restored."""
    return sorted(table, key=lambda p: p['index'], reverse=True)


<<<<<<< HEAD
def run_session(da, table, output, skip=(), target='all-partitions'):
=======
def run_session(da, table, output, skip=()):
>>>>>>> 62487a576c79ea2ee1c81bb31a1f556d7c4cd5c1
    """Write every backup image that does not already match. skip: names that must not be programmed."""
    skip = set(skip)
    out = Path(tempfile.mkdtemp(prefix='full-restore-', dir=Path(output).resolve()))
    planned = restore_order(table)
    with (out / 'journal.jsonl').open('x') as journal:
        def record(**event):
            journal.write(json.dumps(event) + '\n')
            journal.flush()
            os.fsync(journal.fileno())

        def say(text, end='\n'):
            print(text, flush=True, end=end)

<<<<<<< HEAD
        record(mode='write', target=target, partitions=[p['name'] for p in planned], skip=sorted(skip))
=======
        record(mode='write', target='all-partitions', partitions=[p['name'] for p in planned], skip=sorted(skip))
>>>>>>> 62487a576c79ea2ee1c81bb31a1f556d7c4cd5c1
        wrote, matched, skipped = [], [], []
        try:
            for i, part in enumerate(planned, 1):
                name = part['name']
                say(f'[{i}/{len(planned)}] {name} ({part["size"] / 2**20:.1f} MiB)')
                if name in skip:
                    record(partition=name, action='skip-degraded', sha256=part['sha256'])
                    skipped.append(name)
                    say(f'  skipped: backup did not capture {name} in full')
                    continue
                live = hash_live(da, part, out, say=say)
                if live == part['sha256']:
                    record(partition=name, action='skip-match', sha256=live)
                    matched.append(name)
                    say('  already matches the backup')
                    continue
                record(write_attempt=name, sha256=part['sha256'])
                say(f'  writing {name}; do not unplug anything')
                write_image(da, part, out, say=say)
                record(write_result=name, acknowledged=True)
                live = hash_live(da, part, out, say=say)
                record(read='after', name=name, sha256=live)
                if live != part['sha256']:
                    raise ValueError(f'STOP: after {name} did not match; no retry or reboot')
                wrote.append(name)
                say(f'  verified {part["sha256"][:12]}')
            record(status='ALL_PARTITIONS_VERIFIED', wrote=wrote, matched=matched, skipped=skipped)
            say(f'verified: wrote {len(wrote)}, already matched {len(matched)}, skipped {len(skipped)}')
        except BaseException:
            record(status='STOP_UNVERIFIED_NO_RETRY_OR_REBOOT')
            raise
    return out, wrote, matched, skipped


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--write', action='store_true')
    ap.add_argument('--backup', type=Path, default=DEFAULT_BACKUP)
    ap.add_argument('--loader', type=Path, default=VENDOR_DA)
    ap.add_argument('--backup-copy', type=Path, help='optional second complete-captured-partitions.tar')
    ap.add_argument('--uart-log', type=Path)
    ap.add_argument('--no-uart', action='store_true',
                    help='no UART log, so no boot log if the restored images fail to boot')
<<<<<<< HEAD
    ap.add_argument('--only', default='',
                    help='comma-separated partitions to restore (name, mtd29, or 29). Empty restores every image.')
=======
<<<<<<< HEAD
    ap.add_argument('--only', default='',
                    help='comma-separated partitions to restore (name, mtd29, or 29). Empty restores every image.')
=======
>>>>>>> 359aa480fff0c2bfdf85ad721478fe5170be7a2c
>>>>>>> 62487a576c79ea2ee1c81bb31a1f556d7c4cd5c1
    args = ap.parse_args()
    backup, loader = args.backup.resolve(strict=True), args.loader.resolve(strict=True)
    if (backup / 'SNAPSHOT.json').is_file():
        raise ValueError('this folder is a snapshot, not a complete backup')
<<<<<<< HEAD
=======
<<<<<<< HEAD
>>>>>>> 62487a576c79ea2ee1c81bb31a1f556d7c4cd5c1
    full, by_name = verified_backup(backup, loader)
    skip = degraded_names(backup)
    unknown = skip - {p['name'] for p in full}
    if unknown:
        raise ValueError('DEGRADED.json names partitions this layout does not have: ' + ', '.join(sorted(unknown)))
    table = select_partitions(full, args.only)
    selected = [p['name'] for p in table] if args.only.strip() else None
    host = digest(host_identity().encode())
    identity = {'target': 'all-partitions' if selected is None else ','.join(selected), 'da': DA_HASH, 'host': host, 'tools': tools_digest(),
                'unit': by_name['proinfo']['sha256'], 'layout': digest(json.dumps(
                    [{k: p[k] for k in ('index', 'name', 'size', 'erase_size', 'offset')} for p in table],
                    sort_keys=True).encode()), 'only': selected}
    shown = 'all' if selected is None else ', '.join(f'mtd{p["index"]:02d}-{p["name"]}' for p in table)
    print(f'write: {shown} ({len(table)} images)'
          + (f' ({len(skip & {p["name"] for p in table})} degraded skipped)' if skip else '')
<<<<<<< HEAD
=======
=======
    table, by_name = verified_backup(backup, loader)
    skip = degraded_names(backup)
    unknown = skip - {p['name'] for p in table}
    if unknown:
        raise ValueError('DEGRADED.json names partitions this layout does not have: ' + ', '.join(sorted(unknown)))
    host = digest(host_identity().encode())
    identity = {'target': 'all-partitions', 'da': DA_HASH, 'host': host, 'tools': tools_digest(),
                'unit': by_name['proinfo']['sha256'], 'layout': digest(json.dumps(
                    [{k: p[k] for k in ('index', 'name', 'size', 'erase_size', 'offset')} for p in table],
                    sort_keys=True).encode())}
    print(f'write: all {len(table)} backup images'
          + (f' ({len(skip)} degraded skipped)' if skip else '')
>>>>>>> 359aa480fff0c2bfdf85ad721478fe5170be7a2c
>>>>>>> 62487a576c79ea2ee1c81bb31a1f556d7c4cd5c1
          + f'; unit {identity["unit"][:12]}; no reboot or retry')
    if not args.write:
        print('OFFLINE DRY RUN: no hardware import, USB command or write; execution gates not checked')
        return
    ensure_venv()
    if not (args.uart_log or args.no_uart):
        raise ValueError('--write requires --uart-log or --no-uart')
    if args.uart_log and args.no_uart:
        raise ValueError('--no-uart excludes --uart-log')
    copy, uart = args.backup_copy.resolve(strict=True) if args.backup_copy else None, args.uart_log.resolve(strict=True) if args.uart_log else None
    archive = backup / 'complete-captured-partitions.tar'
    expected_archive = (backup / 'ARCHIVE.sha256').read_text().split()[0]
    if sha256_file(archive) != expected_archive:
        raise ValueError('the backup archive does not match its checksum; take the backup again')
    same_disk = False
    if copy is not None:
        if copy.samefile(archive) or sha256_file(copy) != expected_archive:
            raise ValueError('second archive copy is the same file or invalid')
        same_disk = copy.stat().st_dev == archive.stat().st_dev
    if uart:
        check_uart(uart)
    else:
        print('NO UART: no boot log will exist. If the restored images do not boot nothing can be diagnosed.')
    probe_dir = PRIVATE / 'usb-probe'
    probe_dir.mkdir(parents=True, exist_ok=True, mode=0o700)
    if shutil.disk_usage(probe_dir).free < 256 * 1024 * 1024:
        raise ValueError('less than 256 MiB free for capture pieces')
    if not sys.stdin.isatty():
        raise ValueError('typed confirmation needs an interactive terminal')
<<<<<<< HEAD
=======
<<<<<<< HEAD
>>>>>>> 62487a576c79ea2ee1c81bb31a1f556d7c4cd5c1
    expected_phrase = phrase(identity['unit'], same_disk, args.no_uart, selected)
    print(('Confirm stable power' if args.no_uart else 'Confirm UART RX capture continues, stable power')
          + ', no stock upgrade/FOTA pending.')
    print('Each selected partition will be compared and, if it differs, rewritten from this unit\'s backup.')
    if selected is None:
        print('This includes the boot chain and preloader. A power or USB loss can leave the modem unbootable.')
    else:
        print('Selected: ' + ', '.join(selected))
<<<<<<< HEAD
    selected_skip = skip & {p['name'] for p in table}
    if selected_skip:
        print('Degraded (not fully captured) partitions will not be written: ' + ', '.join(sorted(selected_skip)))
=======
=======
    expected_phrase = phrase(identity['unit'], same_disk, args.no_uart)
    print(('Confirm stable power' if args.no_uart else 'Confirm UART RX capture continues, stable power')
          + ', no stock upgrade/FOTA pending.')
    print('Every captured partition will be compared and, if it differs, rewritten from this unit\'s backup.')
    print('This includes the boot chain and preloader. A power or USB loss can leave the modem unbootable.')
>>>>>>> 359aa480fff0c2bfdf85ad721478fe5170be7a2c
    if skip:
        print('Degraded (not fully captured) partitions will not be written: ' + ', '.join(sorted(skip)))
>>>>>>> 62487a576c79ea2ee1c81bb31a1f556d7c4cd5c1
    if same_disk:
        print('WARNING: backup copy is on the same filesystem; host disk loss would lose both copies.')
    if input(f'Type exactly {expected_phrase!r} to attest those checks and authorize this operation: ') != expected_phrase:
        raise ValueError('operation not confirmed')
    run = Path(tempfile.mkdtemp(prefix='full-restore-write-', dir=probe_dir)).resolve()
<<<<<<< HEAD
    receipt = {'schema': 1, 'run': str(run), 'target': identity['target'], 'mode': 'write', 'status': 'STARTED',
               'identity': identity, 'created': time.time(), 'uart': str(uart) if uart else None,
               'no_uart': args.no_uart, 'same_disk_backup': same_disk, 'skip': sorted(skip), 'only': selected}
=======
<<<<<<< HEAD
    receipt = {'schema': 1, 'run': str(run), 'target': identity['target'], 'mode': 'write', 'status': 'STARTED',
               'identity': identity, 'created': time.time(), 'uart': str(uart) if uart else None,
               'no_uart': args.no_uart, 'same_disk_backup': same_disk, 'skip': sorted(skip), 'only': selected}
=======
    receipt = {'schema': 1, 'run': str(run), 'target': 'all-partitions', 'mode': 'write', 'status': 'STARTED',
               'identity': identity, 'created': time.time(), 'uart': str(uart) if uart else None,
               'no_uart': args.no_uart, 'same_disk_backup': same_disk, 'skip': sorted(skip)}
>>>>>>> 359aa480fff0c2bfdf85ad721478fe5170be7a2c
>>>>>>> 62487a576c79ea2ee1c81bb31a1f556d7c4cd5c1
    save(run, receipt)
    mtk = None
    previous_cwd = Path.cwd()
    try:
        os.chdir(run)
        mtk = open_da(run, loader)
        if uart:
            check_uart(uart)
        check_unit(mtk.daloader, by_name['proinfo'], run)
        xml_module = sys.modules.get('mtkclient.Library.DA.xmlflash.xml_lib')
        if xml_module is None or sha256_file(Path(xml_module.__file__)) != identity['host'] or not loaded_code_matches(xml_module):
            raise ValueError('loaded XML implementation differs from verified host')
<<<<<<< HEAD
        session, wrote, matched, skipped = run_session(mtk.daloader, table, run, skip=skip, target=identity['target'])
=======
        session, wrote, matched, skipped = run_session(mtk.daloader, table, run, skip=skip)
>>>>>>> 62487a576c79ea2ee1c81bb31a1f556d7c4cd5c1
        receipt['status'] = 'VERIFIED'
        receipt['wrote'] = wrote
        receipt['matched'] = matched
        receipt['skipped'] = skipped
<<<<<<< HEAD
        print('Selected partitions match the backup (wrote or already matched). No reboot issued.')
=======
<<<<<<< HEAD
        print('Selected partitions match the backup (wrote or already matched). No reboot issued.')
=======
        print('All captured partitions match the backup (wrote or already matched). No reboot issued.')
>>>>>>> 359aa480fff0c2bfdf85ad721478fe5170be7a2c
>>>>>>> 62487a576c79ea2ee1c81bb31a1f556d7c4cd5c1
    except BaseException:
        receipt['status'] = 'STOP_UNVERIFIED'
        print('STOP: no retry or reboot. Preserve recovery state and private logs.')
        raise
    finally:
        journals = list(run.glob('full-restore-*/journal.jsonl'))
        if len(journals) == 1:
            receipt['journal'] = str(journals[0].relative_to(run))
            receipt['journal_hash'] = sha256_file(journals[0])
        try:
            save(run, receipt)
        finally:
            try:
                if mtk:
                    mtk.port.close()
            finally:
                os.chdir(previous_cwd)
                print(f'Private entry record: {run}')


if __name__ == '__main__':
    try:
        main()
    except (ValueError, OSError, KeyError, json.JSONDecodeError) as error:
        sys.exit(str(error))
