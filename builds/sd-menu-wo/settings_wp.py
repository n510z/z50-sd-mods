"""Read or change WP SD switches using the WP ARM parser and the ZFP1 bank format."""
import argparse
import binascii
from dataclasses import dataclass, replace
import hashlib
import os
from pathlib import Path
import re
import struct
import tempfile

EG_SHA = 'c3c1d812002f393b64ae4bb330c3fdeb4ef589f03d55d7a5dc9afe9826ffbb2d'
MASK = 0xffffffff
BANK = ('Z50B.CFG', 'Z50A.CFG')  # generation parity
MOD = {i: f'MOD{i:02}.Z50' for i in range(1, 11)}
ASSET = re.compile(r'[A-Z0-9_]{1,8}\.(?:NKA|GDE|Z3D|NKC|NES)')


@dataclass(frozen=True)
class Prefs:
    generation: int = 0
    disabled: int = 0
    theme: int = 0
    colors: tuple = (0, 0, 0)

    def pack(self):
        data = struct.pack('<4s6I', b'ZFP1', self.generation, self.disabled,
                           self.theme, *self.colors)
        return data + struct.pack('<I', binascii.crc32(data))

    @classmethod
    def decode(cls, data, parity):
        if len(data) != 32:
            return None
        _, generation, disabled, theme, *tail = struct.unpack('<4s7I', data)
        cfg = cls(generation, disabled, theme, tuple(tail[:3]))
        if (generation & 1) != parity or theme > 10 or cfg.pack() != data:
            return None
        return cfg


def current(files):
    valid, damaged = {}, []
    for parity, name in enumerate(BANK):
        if name not in files:
            continue
        cfg = Prefs.decode(files[name], parity)
        if cfg is None:
            damaged.append(name)
        else:
            valid[name] = cfg
    if not valid:
        return None, Prefs(disabled=int(bool(damaged))), damaged
    name = next(iter(valid))
    if len(valid) == 2:
        # sd_read_menu compares the signed 32-bit difference B - A.
        delta = (valid[BANK[0]].generation - valid[BANK[1]].generation) & MASK
        name = BANK[0] if 0 < delta < 0x80000000 else BANK[1]
    return name, valid[name], damaged


def snapshot(root):
    files, paths = {}, {}
    for path in root.iterdir():
        name = path.name.upper()
        control = name in BANK or name in MOD.values()
        if not control and not ASSET.fullmatch(name):
            continue
        if name in files or path.is_symlink() or not path.is_file():
            raise ValueError(f'Неоднозначное имя или ссылка — {path.name}')
        paths[name] = path
        if control:
            with path.open('rb') as f:
                files[name] = f.read(33 if name in BANK else 1025)
        else:
            # sd_read_menu checks presence only. Never load card executables.
            files[name] = b'present'
    return files, paths


def scan(files):
    from test_menu import Lab, raw
    if hashlib.sha256(raw).hexdigest() != EG_SHA:
        raise ValueError('Ожидался локальный образ WP')
    _, cfg, _ = current(files)
    packages, invalid = {}, set()
    for movie, mode in enumerate(('фото', 'видео')):
        m = Lab()
        m.files.clear()
        m.files.update({'A:\\' + k: v for k, v in files.items()})
        m.movie = movie
        pages = m.parse()
        if not 1 <= pages <= 11:
            raise ValueError(f'Ошибка sd_read_menu ({pages})')
        installed = m.p + 256 + 128 * 20 + 10 * 1026
        if m.word(installed + 4) != (0 if cfg.disabled & 1 else MASK ^ cfg.disabled):
            raise ValueError('Маска включения не совпала с результатом WP')
        bad = m.word(installed + 8)
        invalid.update(k for k in MOD if bad & (1 << k))
        visible = {m.word(m.p + 28 + 20 * i) for i in range(1, pages)}
        # SETTINGS rows retain slot numbers even when the whole menu is off.
        for i in range(1, m.word(m.p + 24)):
            row = m.p + 256 + 20 * i
            slot = m.word(row + 12)
            title = bytes(m.u.mem_read(m.word(row), 26)).split(b'\0')[0].decode('ascii')
            entry = packages.setdefault(slot, (title, []))
            if slot not in MOD or entry[0] != title:
                raise ValueError('Несогласованные номера пакетов')
            if slot in visible:
                entry[1].append(mode)
    return packages, invalid


def describe(root):
    files, _ = snapshot(root)
    active, cfg, damaged = current(files)
    packages, invalid = scan(files)
    state = lambda i: 'OFF' if cfg.disabled & (1 << i) else 'ON'
    source = active or ('нет исправного банка' if damaged else 'заводские значения WP')
    theme = MOD.get(cfg.theme, 'стандартная')
    print(f'WP  {source}  поколение {cfg.generation}'
          f'  ALL ADD-ONS {state(0)}  тема {theme}')
    for name in damaged:
        print(f'{name} повреждён, запись заблокирована')
    for slot, name in MOD.items():
        if slot in packages:
            title, modes = packages[slot]
            print(f'{name}  {state(slot):3}  {title:25}  {", ".join(modes) or "скрыт"}')
        elif name in files or cfg.disabled & (1 << slot):
            status = 'ошибка формата' if slot in invalid else 'нет доступных пунктов'
            print(f'{name}  {state(slot):3}  {status}')


def change(root, on, title=None, slot=None):
    files, paths = snapshot(root)
    _, cfg, damaged = current(files)
    if damaged:
        raise ValueError('Запись заблокирована, повреждены ' + ', '.join(damaged))
    packages, invalid = scan(files)
    if invalid or not packages:
        raise ValueError('Нет пакетов или есть ошибочные MOD. Проверьте список')
    if title is None:
        if slot is not None:
            raise ValueError('У общего выключателя нет номера пакета')
        index = 0
    else:
        matches = [i for i, (name, _) in packages.items()
                   if name.casefold() == title.casefold() and slot in (None, i)]
        if len(matches) != 1:
            raise ValueError('Проверьте имя и номер пакета. При совпадении имён укажите --slot')
        index = matches[0]
    bit = 1 << index
    disabled = cfg.disabled & ~bit if on else cfg.disabled | bit
    if disabled == cfg.disabled:
        return False
    new = replace(cfg, generation=(cfg.generation + 1) & MASK, disabled=disabled)
    data = new.pack()
    bank = BANK[new.generation & 1]
    target = paths.get(bank, root / bank)
    expected = {**files, bank: data}
    with tempfile.NamedTemporaryFile(dir=root, prefix='ZFP', suffix='.TMP', delete=False) as f:
        temp = Path(f.name)
        try:
            f.write(data)
            f.flush()
            os.fsync(f.fileno())
        except BaseException:
            f.close()
            temp.unlink(missing_ok=True)
            raise
    try:
        if temp.read_bytes() != data or snapshot(root) != (files, paths):
            raise ValueError('Файлы изменились во время записи. Повторите чтение')
        os.replace(temp, target)
    finally:
        temp.unlink(missing_ok=True)
    actual, _ = snapshot(root)
    if actual != expected or current(actual) != (bank, new, []):
        raise OSError('Проверка нового банка не прошла. Проверьте карту')
    scan(actual)
    return True


def main():
    p = argparse.ArgumentParser(description='Пакеты Z50 WP на карте или её копии')
    p.add_argument('folder', type=Path)
    p.add_argument('action', choices=('list', 'on', 'off', 'all-on', 'all-off'),
                   nargs='?', default='list')
    p.add_argument('title', nargs='?')
    p.add_argument('--slot', type=int, choices=range(1, 11))
    args = p.parse_args()
    if (args.action in ('on', 'off')) != (args.title is not None) or (
            args.title is None and args.slot is not None):
        p.error('Имя и необязательный --slot применяются только к on/off')
    try:
        if args.action != 'list':
            if not change(args.folder, args.action in ('on', 'all-on'), args.title, args.slot):
                print('Этот переключатель уже установлен. Записи не было')
        describe(args.folder)
    except (OSError, ValueError) as e:
        p.error(str(e))


if __name__ == '__main__':
    main()
