#!/usr/bin/env python3
"""z50fw - build, patch, verify and package Nikon Z50 (C2.60) EG firmware images.

Pure Python 3.10+ standard library. Optional: keystone-engine (only for "asm" edits in recipes).
The decryption key is recovered automatically from the official Z_50_0260.bin itself - no key file,
no other tools.

One command for your own version:
  z50fw.py make recipes/my-XN.json --package Z_50_0260.bin      -> out/EG1630XN.BIN + XN-card.zip

Commands (run "z50fw.py <command> -h" for details):
  make       ONE COMMAND: official package -> stock -> base build -> your recipe -> card ZIP
  new        write a recipe template for your own version
  extract    official Z_50_0260.bin -> stock EG module (eg1630_026000.bi), key recovered automatically
  key        save the recovered key as key.json (format of nikon-fw-key-tool)
  info       size, SHA-256, CRC16 and the known build name of EG images
  build      rebuild any published build (WE ... XZ) from the stock EG via patches/chain.json
  apply      apply one .z50p.json patch to an image
  diff       make a .z50p.json patch from two images (base -> target)
  add        register a NEW build in patches/chain.json (patch from its parent, verified from stock)
  recipe     make a NEW build from a base + a recipe of verified edits (bytes, strings, words, Thumb asm)
  verify     run all original build_*.py in a workspace tree and compare with chain.json
  fixcrc     recompute the CRC16 trailer of an image
  card       pack a card folder / ZIP: exactly one EG1630*.BIN + add-on files
  workspace  lay out a tree in which the original build_*.py scripts of builds/ run unchanged

Image rules (see FIRMWARE-BUILD.md):
  * file address = firmware address - 0x10020000 (BASE)
  * the last two bytes are a big-endian CRC-16/XMODEM (binascii.crc_hqx(body, 0)) of everything
    before them, so crc_hqx(whole_image, 0) == 0 for a valid image
  * the card must hold exactly one EG1630*.BIN in its root; the 6 characters after "EG1630" are free
"""
import argparse
import binascii
import hashlib
import json
import os
import re
import shutil
import struct
import sys
import zipfile
from pathlib import Path

BASE = 0x10020000
PTP_OP_TABLE = 0x11387fe0     # Nikon service channel: 3 records x 0x1c (0x94FD, 0x94FE, 0x94FF)
APPEND_LIMIT = 0x11e20000     # upper bound every published builder asserts for appended code (WO..XM build.py)
HERE = Path(__file__).resolve().parent
PATCHES = HERE / 'patches'
CHAIN = PATCHES / 'chain.json'


def sha(b):
    return hashlib.sha256(b).hexdigest()


def crc_ok(b):
    return len(b) > 2 and binascii.crc_hqx(b, 0) == 0


def fix_crc(body_with_old_trailer):
    body = bytes(body_with_old_trailer[:-2])
    return body + struct.pack('>H', binascii.crc_hqx(body, 0))


def die(msg):
    print('ERROR:', msg, file=sys.stderr)
    sys.exit(2)


# ---------------------------------------------------------------- official package (legacy Nikon scheme)
# Layout: 32-byte plain header, then the body. Body byte c of 256-byte sector j is XORed with
# T1[c] ^ T2[j & 255] ^ T3[(j >> 8) & 255]; the first 32 body bytes are a plain 32-space label.
# Body 0x20: module count, directory size, then count x (16-byte name, offset, length, 8 zero bytes);
# every module ends with its CRC16, the body ends with the package CRC16 + 14 zero bytes.
PKG_HDR, SEC = 0x20, 256
XOR_TABLES = [bytes(v ^ x for v in range(256)) for x in range(256)]


def recover_key(raw, block_sha=None):
    """Recover T1/T2/T3 (up to an equivalent constant) from the package alone.
    1. T1: the shape shared by all constant-plaintext sectors = the most common sector after XOR with its first byte.
    2. Per sector the commonest byte of (sector ^ T1) is its row/block constant (0x00 is the commonest plaintext byte).
    3. T2 (256 rows) and T3 (256 blocks of 64 KiB) = weighted-majority solution of those sector equations.
    4. A few blocks are filled with a value other than 0x00 and fool step 2; when per-block SHA-256 of the
       plaintext is known (chain.json, hashes only), each such block's T3 byte is found by trying all 256 values."""
    from collections import Counter, defaultdict
    body = raw[PKG_HDR:]
    n = (len(body) + SEC - 1) // SEC
    secs = [body[j * SEC:(j + 1) * SEC] for j in range(1, len(body) // SEC)]
    shape = Counter(s.translate(XOR_TABLES[s[0]]) for s in secs).most_common(1)[0][0]
    adj = defaultdict(list)
    for j, s in enumerate(secs, 1):
        v, w = Counter(bytes(a ^ b for a, b in zip(s, shape))).most_common(1)[0]
        r, b = j & 255, 256 + ((j >> 8) & 255)
        adj[r].append((b, v, w))
        adj[b].append((r, v, w))
    pot = [None] * 512
    for root in range(512):
        if pot[root] is not None or root not in adj:
            continue
        pot[root] = 0
        todo = [root]
        while todo:
            a = todo.pop()
            for o, v, w in adj[a]:
                if w >= 192 and pot[o] is None:
                    pot[o] = pot[a] ^ v
                    todo.append(o)
    for _ in range(20):
        changed = 0
        for node in range(512):
            votes = Counter()
            for o, v, w in adj.get(node, ()):
                if pot[o] is not None:
                    votes[pot[o] ^ v] += w
            if votes:
                best = votes.most_common(1)[0][0]
                if best != pot[node]:
                    pot[node] = best
                    changed += 1
        if not changed:
            break
    t1, t2 = shape, bytes(p or 0 for p in pot[:256])
    t3 = bytearray(p or 0 for p in pot[256:])
    if block_sha:
        bad = 0
        pats = [int.from_bytes(t1.translate(XOR_TABLES[x]), 'big') for x in range(256)]
        for b in range(256):
            if block_digest(body, pats, t2, t3[b], b, n) == block_sha[b]:
                continue
            for v in range(256):
                if block_digest(body, pats, t2, v, b, n) == block_sha[b]:
                    t3[b] = v
                    break
            else:
                bad += 1
        if bad:
            die(f'key recovery failed for {bad} blocks - is this the official Z_50_0260.bin?')
    return t1, t2, bytes(t3)


def block_digest(body, pats, t2, t3b, b, n):
    """SHA-256 (16 hex) of the plaintext of all sectors j with (j >> 8) & 255 == b."""
    h = hashlib.sha256()
    for j0 in range(b * 256, n, 65536):
        for j in range(j0, min(j0 + 256, n)):
            s = body[j * SEC:(j + 1) * SEC]
            k = pats[t2[j & 255] ^ t3b] >> (8 * (SEC - len(s)))
            p = (int.from_bytes(s, 'big') ^ k).to_bytes(len(s), 'big')
            h.update(s[:32] + p[32:] if j == 0 else p)
    return h.hexdigest()[:16]


def decrypt_package(raw, t1, t2, t3):
    """Returns the decrypted body (without the 32-byte outer header)."""
    body = raw[PKG_HDR:]
    out = bytearray(body)
    pats = [int.from_bytes(t1.translate(XOR_TABLES[x]), 'big') for x in range(256)]
    for j in range((len(body) + SEC - 1) // SEC):
        s = body[j * SEC:(j + 1) * SEC]
        k = pats[t2[j & 255] ^ t3[(j >> 8) & 255]] >> (8 * (SEC - len(s)))
        out[j * SEC:j * SEC + len(s)] = (int.from_bytes(s, 'big') ^ k).to_bytes(len(s), 'big')
    out[:32] = body[:32]
    return bytes(out)


def package_modules(plain):
    """Validate label, directory, every module CRC16 and the package CRC16; return [(name, start, length)]."""
    if plain[:32] != b' ' * 32:
        die('no 32-space label: not a legacy-scheme Nikon package')
    count, dsize = struct.unpack_from('>II', plain, 0x20)
    if not 0 < count <= 64 or dsize != 48 + 32 * count:
        die('bad module directory (wrong key or not a Nikon package)')
    if binascii.crc_hqx(plain[:-16], 0) != struct.unpack_from('>H', plain, len(plain) - 16)[0]:
        die('package CRC16 mismatch (wrong key)')
    mods = []
    for i in range(count):
        name, start, length = struct.unpack_from('>16sII', plain, 0x30 + 32 * i)
        if binascii.crc_hqx(plain[start:start + length], 0) != 0:
            die(f'module {name!r} CRC16 mismatch')
        mods.append((name.rstrip(b'\0').decode('ascii', 'replace'), start, length))
    return mods


def load_key_file(path):
    k = json.loads(Path(path).read_text())
    return tuple(bytes.fromhex(k[t]) for t in ('T1', 'T2', 'T3'))


def package_to_stock(package, key=None, verbose=True):
    raw = Path(package).read_bytes()
    chain = load_chain()
    st = chain['stock']
    if st.get('package_sha256') and sha(raw) != st['package_sha256']:
        die(f'{package}: SHA-256 {sha(raw)[:16]}... is not the official Z_50_0260.bin (C2.60) '
            f'{st["package_sha256"][:16]}...')
    if key:
        t1, t2, t3 = load_key_file(key)
    else:
        if verbose:
            print('  recovering the key from the package (about 10 s)...')
        t1, t2, t3 = recover_key(raw, st.get('package_block_sha256'))
    plain = decrypt_package(raw, t1, t2, t3)
    eg = None
    for name, start, length in package_modules(plain):
        if verbose:
            print(f'  module {name:20} offset {start:#010x} size {length}')
        if name.startswith('eg'):
            eg = plain[start:start + length]
    if eg is None:
        die('no eg* module in the package')
    if sha(eg) != st['sha256']:
        die(f'EG module SHA-256 {sha(eg)} is not stock C2.60')
    return eg, (t1, t2, t3)


CACHE = HERE / '.cache' / 'z50-eg-stock.bin'


def get_stock(a):
    """--stock <EG> or --package <Z_50_0260.bin> (extracted once, cached in tools/z50fw/.cache)."""
    if getattr(a, 'stock', None):
        return read_stock(a.stock)
    if getattr(a, 'package', None):
        if CACHE.exists():
            data, chain = Path(CACHE).read_bytes(), load_chain()
            if sha(data) == chain['stock']['sha256']:
                return data, chain
        eg, _ = package_to_stock(a.package)
        CACHE.parent.mkdir(parents=True, exist_ok=True)
        CACHE.write_bytes(eg)
        print(f'  stock EG cached: {CACHE}')
        return eg, load_chain()
    if CACHE.exists():
        return read_stock(CACHE)
    die('give --package Z_50_0260.bin (official Nikon firmware C2.60) or --stock <stock EG>')


def load_chain():
    if not CHAIN.exists():
        die(f'{CHAIN} not found')
    return json.loads(CHAIN.read_text(encoding='utf-8'))


def known_names():
    names = {}
    if CHAIN.exists():
        c = load_chain()
        names[c['stock']['sha256']] = 'stock C2.60 (eg1630_026000.bi)'
        for k, v in c['builds'].items():
            names[v['sha256']] = k
    return names


# ---------------------------------------------------------------- patches
def diff_positions(base, target, block=4096):
    n, m = len(target), len(base)
    for o in range(0, n, block):
        e = min(o + block, n)
        if e <= m and base[o:e] == target[o:e]:
            continue
        for i in range(o, e):
            if i >= m or base[i] != target[i]:
                yield i


def make_patch(base, target, name='', parent='', gap=4, note=''):
    """Runs of NEW bytes only: equal gaps of <= gap bytes are merged into a run."""
    runs, start, last = [], None, None
    for i in diff_positions(base, target):
        if start is not None and i - last - 1 <= gap:
            last = i
            continue
        if start is not None:
            runs.append([start, target[start:last + 1].hex()])
        start = last = i
    if start is not None:
        runs.append([start, target[start:last + 1].hex()])
    return {
        'format': 'z50patch/1', 'name': name, 'parent': parent, 'note': note,
        'base': {'sha256': sha(base), 'size': len(base)},
        'target': {'sha256': sha(target), 'size': len(target), 'crc16_ok': crc_ok(target)},
        'changed_bytes': sum(len(r[1]) // 2 for r in runs),
        'runs': runs,
    }


def apply_patch(base, patch, check_base=True):
    if patch.get('format') != 'z50patch/1':
        die('not a z50patch/1 file')
    if check_base and sha(base) != patch['base']['sha256']:
        die(f"base SHA-256 {sha(base)[:16]}... does not match patch base {patch['base']['sha256'][:16]}... "
            f"({patch.get('parent') or 'unknown parent'})")
    size = patch['target']['size']
    out = bytearray(base[:size]) + bytearray(max(0, size - len(base)))
    for off, hx in patch['runs']:
        b = bytes.fromhex(hx)
        out[off:off + len(b)] = b
    out = bytes(out)
    if sha(out) != patch['target']['sha256']:
        die(f"result SHA-256 mismatch for {patch.get('name')}")
    return out


def resolve(name, stock, chain, cache):
    if name in cache:
        return cache[name]
    if name == 'stock':
        data = stock
    else:
        if name not in chain['builds']:
            die(f'unknown build {name}; known: {", ".join(chain["builds"])}')
        node = chain['builds'][name]
        parent = resolve(node['parent'], stock, chain, cache)
        patch = json.loads((PATCHES / node['patch']).read_text(encoding='utf-8'))
        data = apply_patch(parent, patch)
    cache[name] = data
    return data


def read_stock(path):
    data = Path(path).read_bytes()
    chain = load_chain()
    if sha(data) != chain['stock']['sha256']:
        die(f'{path}: not the stock Z50 C2.60 EG module (SHA-256 {sha(data)}). '
            'Use "z50fw.py extract" on the official Z_50_0260.bin first.')
    return data, chain


# ---------------------------------------------------------------- commands
def cmd_extract(a):
    eg, _ = package_to_stock(a.package, a.key)
    Path(a.out).write_bytes(eg)
    print(f'{a.out}: {len(eg)} bytes, SHA-256 {sha(eg)} (stock C2.60 OK)')


def cmd_key(a):
    _, (t1, t2, t3) = package_to_stock(a.package)
    key = {'T1': t1.hex(), 'T2': t2.hex(), 'T3': t3.hex(),
           'self_check': {n: sha(t) for n, t in (('T1', t1), ('T2', t2), ('T3', t3))},
           'note': 'recovered by z50fw.py from Z_50_0260.bin; equivalent to the canonical tables up to a constant'}
    Path(a.out).write_text(json.dumps(key, indent=1))
    print(f'{a.out}: key verified (all module CRCs and the stock EG SHA-256 match). Keep it private.')


def cmd_new(a):
    name = a.name.upper()
    chain = load_chain()
    if a.base not in chain['builds'] and a.base != 'stock':
        die(f'unknown base {a.base}; known: stock, {", ".join(chain["builds"])}')
    r = {
        'name': name,
        'base': a.base,
        'description': f'my build {name} on top of {a.base}',
        'edits': [],
        'card': {'addons': [], 'files': []},
        '_help': [
            'Each edit: "addr" (firmware address) + "old"/"old_ascii" (bytes that must be there now) + ONE of:',
            '  "ascii": "TEXT" (optional "pad": N), "hex": "00bf", "u32": "0x1234" or [..], "u16": .., '
            '"asm": "movs r0, #1" (Thumb, needs keystone-engine), "file": "blob.bin"',
            'Append new code/data after the image end: {"append": true, "hex"|"file"|"asm": ..., "note": ".."}',
            'Find addresses: z50fw.py info EG1630XM.BIN --string "TEXT"; or the build_*.py of the base build',
            'card.addons: folders or ZIPs with card files (default: the published <base>-card.zip); card.files: single files',
        ],
        '_example_edits': [
            {'addr': '0x11e1fb9c', 'old_ascii': 'XM 2160 30P', 'ascii': f'{name} 2160 30P',
             'note': 'XM only: rename the OG30 indicator text'},
        ],
    }
    out = Path(a.out or HERE / 'recipes' / f'my-{name}.json')
    if out.exists() and not a.force:
        die(f'{out} exists (use --force)')
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(r, indent=2, ensure_ascii=False), encoding='utf-8')
    print(f'{out} written. Put your edits into "edits", then:\n'
          f'  py z50fw.py make "{out}" --package Z_50_0260.bin')


def cmd_info(a):
    names = known_names()
    for p in a.images:
        b = Path(p).read_bytes()
        tag = names.get(sha(b), 'unknown')
        print(f'{p}\n  size {len(b)}  CRC16 {"OK" if crc_ok(b) else "BAD"}  SHA-256 {sha(b)}\n  build: {tag}')
        # where an {"append": true} recipe edit lands: end of body, 4-byte aligned (link new code there)
        nxt = BASE + ((len(b) - 2 + 3) & ~3)
        print(f'  next append address: {nxt:#x}  (free up to the builders\' limit {APPEND_LIMIT:#x}: '
              f'{max(0, APPEND_LIMIT - nxt)} bytes)')
        for rec, op in enumerate(('94FD', '94FE', '94FF')):
            words = [struct.unpack_from('<I', b, PTP_OP_TABLE - BASE + rec * 0x1c + o)[0] for o in (0x0c, 0x10, 0x14)]
            print(f'  PTP 0x{op}: +0x0c {words[0]:#010x}  +0x10 {words[1]:#010x}  +0x14 {words[2]:#010x}'
                  f'  (slots {PTP_OP_TABLE + rec * 0x1c + 0x0c:#x}/+4/+8)')
        if a.string:
            for s in a.string:
                pos = b.find(s.encode())
                print(f'  "{s}" at ' + (f'{BASE + pos:#x}' if pos >= 0 else 'not found'))


def cmd_build(a):
    stock, chain = get_stock(a)
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    targets = list(chain['builds']) if a.name == 'all' else [a.name]
    cache = {}
    for t in targets:
        data = resolve(t, stock, chain, cache)
        fname = chain['builds'][t]['file']
        dst = out / (t + '-' + fname if a.name == 'all' else fname)
        dst.write_bytes(data)
        print(f'{dst}  {sha(data)}  CRC16 {"OK" if crc_ok(data) else "BAD"}')


def cmd_apply(a):
    base = Path(a.base).read_bytes()
    patch = json.loads(Path(a.patch).read_text(encoding='utf-8'))
    data = apply_patch(base, patch, not a.force)
    Path(a.out).write_bytes(data)
    print(f'{a.out}  {sha(data)}  CRC16 {"OK" if crc_ok(data) else "BAD"}')


def cmd_diff(a):
    base, target = Path(a.base).read_bytes(), Path(a.target).read_bytes()
    p = make_patch(base, target, a.name or Path(a.target).stem, a.parent or Path(a.base).stem, note=a.note or '')
    Path(a.out).write_text(json.dumps(p, indent=0), encoding='utf-8')
    print(f'{a.out}: {len(p["runs"])} runs, {p["changed_bytes"]} bytes')


def assemble(code, addr):
    try:
        from keystone import Ks, KS_ARCH_ARM, KS_MODE_THUMB
    except ImportError:
        die('"asm" edits need: pip install keystone-engine')
    enc, _ = Ks(KS_ARCH_ARM, KS_MODE_THUMB).asm(code, addr)
    return bytes(enc)


def edit_bytes(e, addr):
    if 'hex' in e:
        return bytes.fromhex(e['hex'].replace(' ', ''))
    if 'ascii' in e:
        b = e['ascii'].encode('ascii')
        if e.get('pad'):
            b = b.ljust(int(e['pad']), b'\0')
        return b
    if 'u32' in e:
        return b''.join(struct.pack('<I', int(str(v), 0)) for v in (e['u32'] if isinstance(e['u32'], list) else [e['u32']]))
    if 'u16' in e:
        return b''.join(struct.pack('<H', int(str(v), 0)) for v in (e['u16'] if isinstance(e['u16'], list) else [e['u16']]))
    if 'asm' in e:
        return assemble(e['asm'], addr)
    if 'file' in e:
        return Path(e['file']).read_bytes()
    die(f'edit at {e.get("addr")} has no hex/ascii/u32/u16/asm/file')


def cmd_recipe(a):
    run_recipe(a)


def run_recipe(a):
    rpath = Path(a.recipe)
    r = json.loads(rpath.read_text(encoding='utf-8-sig'))     # -sig: Notepad may save a BOM
    name = r['name'].upper()
    if len(name) != 2 or not name.isalnum():
        die('recipe "name" must be 2 letters/digits, e.g. "XN" -> EG1630XN.BIN')
    base_ref = r['base']
    if Path(base_ref).suffix.upper() == '.BIN' or (rpath.parent / base_ref).is_file():
        p = Path(base_ref)
        if not p.is_absolute():
            p = rpath.parent / p
        base = p.read_bytes()
    else:
        stock, chain = get_stock(a)
        base = resolve(base_ref, stock, chain, {})
    if r.get('base_sha256') and sha(base) != r['base_sha256']:
        die('base SHA-256 differs from recipe base_sha256')
    if not crc_ok(base):
        die('base image CRC16 is not valid')
    body = bytearray(base[:-2])
    append_at = None
    edits = []
    for e in r.get('edits', []):
        if e.get('append'):
            # append new code/data at the end of the image (4-byte aligned), before the CRC
            body.extend(bytes(-len(body) % 4))
            append_at = BASE + len(body)
            addr = append_at
            new = edit_bytes(e, addr)
            body.extend(new)
            if BASE + len(body) > APPEND_LIMIT and not a.allow_unchecked:
                die(f'appended code ends at {BASE + len(body):#x}, past the builders\' limit {APPEND_LIMIT:#x} '
                    f'(every published build stays below it; pass --allow-unchecked only after QEMU + camera checks)')
            edits.append(dict(addr=hex(addr), old='', new=new.hex(), note=e.get('note', ''), appended=True))
            print(f'  appended {len(new)} bytes at {addr:#x}  {e.get("note", "")}')
            continue
        addr = int(str(e['addr']), 0)
        off = addr - BASE
        new = edit_bytes(e, addr)
        if off < 0 or off + len(new) > len(body):
            die(f'{addr:#x}: outside the image')
        cur = bytes(body[off:off + len(new)])
        if 'old' in e or 'old_ascii' in e:
            old = e['old_ascii'].encode('ascii') if 'old_ascii' in e else bytes.fromhex(e['old'].replace(' ', ''))
            if old != cur[:len(old)] or len(old) != len(new):
                die(f'{addr:#x}: expected old bytes {old.hex()} (len {len(old)}), image has {cur.hex()} '
                    f'- wrong base or wrong address; new length {len(new)}')
        elif not a.allow_unchecked:
            die(f'{addr:#x}: every edit must state "old" bytes (or pass --allow-unchecked)')
        body[off:off + len(new)] = new
        edits.append(dict(addr=hex(addr), old=cur.hex(), new=new.hex(), note=e.get('note', '')))
        print(f'  {addr:#x}: {cur.hex()[:32]} -> {new.hex()[:32]}  {e.get("note", "")}')
    image = fix_crc(bytes(body) + b'\0\0')
    assert crc_ok(image)
    out = Path(a.out or rpath.parent / 'out')
    out.mkdir(parents=True, exist_ok=True)
    fw = out / f'EG1630{name}.BIN'
    fw.write_bytes(image)
    manifest = dict(revision=name, base=base_ref, base_sha256=sha(base), sha256=sha(image), size=len(image),
                    crc16=0, camera_verified=False, recipe=rpath.name, edits=edits,
                    description=r.get('description', ''))
    (out / f'EG1630{name}.json').write_text(json.dumps(manifest, indent=2), encoding='utf-8')
    patch = make_patch(base, image, name, base_ref, note=r.get('description', ''))
    (out / f'{name}.z50p.json').write_text(json.dumps(patch, indent=0), encoding='utf-8')
    # undo check: putting back the old bytes must give the base again (for in-place edits)
    undo = bytearray(image[:len(base) - 2])
    for e in edits:
        if not e.get('appended'):
            o = int(e['addr'], 16) - BASE
            b = bytes.fromhex(e['old'])
            undo[o:o + len(b)] = b
    if len(image) == len(base) and bytes(undo) != base[:-2]:
        die('undo check failed (overlapping edits?)')
    print(f'{fw}  {sha(image)}  CRC16 OK  ({len(edits)} edits) - NOT camera-verified')
    return fw, r, out


def find_release_card(base_ref):
    """Published card ZIP of a build in this collection: releases/firmware/EG1630<base>*/<base>-card.zip."""
    rel = HERE.parents[2] / 'releases' / 'firmware'
    hits = sorted(rel.glob(f'EG1630{base_ref}*/{base_ref[:2]}-card.zip')) if rel.exists() else []
    return hits[0] if hits else None


def cmd_make(a):
    fw, r, out = run_recipe(a)
    rdir = Path(a.recipe).parent
    card = r.get('card', {})
    addons = [str(Path(x) if Path(x).is_absolute() else rdir / x) for x in card.get('addons', [])] + (a.addons or [])
    files = [str(Path(x) if Path(x).is_absolute() else rdir / x) for x in card.get('files', [])]
    if not addons and not a.no_addons:
        z = find_release_card(str(r['base']))
        if z:
            addons = [str(z)]
            print(f'  card add-ons: {z}')
        else:
            print('  no published card for this base: the card ZIP holds the firmware only (use --addons)')
    ca = argparse.Namespace(firmware=str(fw), addons=addons, file=files, keep_cfg=False,
                            out=str(out / f'{fw.stem[6:]}-card.zip'))
    cmd_card(ca)
    print(f'\nDONE. Unpack {ca.out} into the root of a camera-formatted card (it holds exactly one EG1630*.BIN),\n'
          f'battery >= 30 %, then MENU > SETUP > Firmware version. NOT camera-verified: test in the emulator first.')


def cmd_add(a):
    """Register a NEW build: patch from its parent (named or the closest known build) + node in chain.json."""
    img = Path(a.image).read_bytes()
    if not crc_ok(img):
        die(f'{a.image}: CRC16 invalid')
    name = a.name
    stock, chain = get_stock(a)
    if name in chain['builds'] and not a.force:
        die(f'{name} already in chain.json (use --force to replace)')
    cache = {}
    for k in chain['builds']:
        if sha(resolve(k, stock, chain, cache)) == sha(img):
            die(f'this image IS already known as {k}')
    if a.parent == 'auto':
        def blocks_diff(x):
            n = max(len(x), len(img))
            return sum(1 for o in range(0, n, 4096) if x[o:o + 4096] != img[o:o + 4096])
        cand = {k: blocks_diff(cache[k]) for k in chain['builds'] if k != name}
        cand['stock'] = blocks_diff(stock)
        parent = min(cand, key=cand.get)
        print('  closest builds (differing 4 KiB blocks):',
              ', '.join(f'{k} {v}' for k, v in sorted(cand.items(), key=lambda kv: kv[1])[:4]))
    else:
        parent = a.parent
    base = resolve(parent, stock, chain, cache)
    fname = a.file or (f'EG1630{name[:2]}.BIN')
    patch = make_patch(base, img, name, parent, note=a.note or '')
    pfile = f'{name}.z50p.json'
    (PATCHES / pfile).write_text(json.dumps(patch, indent=0), encoding='utf-8')
    chain['builds'][name] = dict(parent=parent, patch=pfile, file=fname, sha256=sha(img), size=len(img),
                                 note=a.note or '', workspace=a.workspace or [])
    if a.builder:
        if not a.workspace:
            die('--builder needs --workspace (where the builder writes its image)')
        if not (HERE.parents[1] / 'builds' / a.builder).exists():
            print(f'  NOTE: builds/{a.builder} not found yet - copy the sources there')
        chain['builds'][name]['builder'] = a.builder
    # verify before saving: rebuild from stock through the new node
    if resolve(name, stock, chain, {}) != img:
        (PATCHES / pfile).unlink()
        die('verification failed: rebuilt image differs')
    CHAIN.write_text(json.dumps(chain, indent=1, ensure_ascii=False), encoding='utf-8')
    print(f'{name}: parent {parent}, patch {pfile} ({patch["changed_bytes"]} bytes in {len(patch["runs"])} runs), '
          f'SHA-256 {sha(img)[:16]}..., rebuilt from stock byte-identical; chain.json updated')


def cmd_verify(a):
    """Run every original builder (chain node "builder") in a workspace, output deleted first; compare SHA-256."""
    import subprocess
    import time
    stock, chain = get_stock(a)
    ws = Path(a.ws).resolve()
    cache, bad, n = {}, [], 0
    names = [k for k, v in chain['builds'].items() if v.get('builder') and (not a.only or k in a.only)]
    if not names or (a.only and set(a.only) - set(names)):
        die('no builder for a requested revision')
    for name in names:
        node = chain['builds'][name]
        script = ws / 'open+lut' / node['builder']
        out = ws / node['workspace'][0]
        if out.exists():
            out.unlink()
        t = time.time()
        p = subprocess.run([sys.executable, '-B', script.name], cwd=script.parent, capture_output=True, text=True,
                           encoding='utf-8', errors='replace')
        got = sha(out.read_bytes()) if out.exists() else None
        ok = p.returncode == 0 and got == node['sha256']
        n += 1
        print(f'{name:6} {node["builder"]:32} rc={p.returncode} {"IDENTICAL" if ok else "DIFFERENT" if got else "NO OUTPUT"}'
              f'  {time.time() - t:.1f}s')
        if not ok:
            bad.append(name)
            print('   ' + '\n   '.join((p.stdout + p.stderr).strip().splitlines()[-4:]))
            out.parent.mkdir(parents=True, exist_ok=True)
            out.write_bytes(resolve(name, stock, chain, cache))      # keep the right parent for the children
    print(f'{n - len(bad)} / {n} builders byte-identical' + (f'; failed: {", ".join(bad)}' if bad else ''))
    if bad:
        sys.exit(1)


def cmd_fixcrc(a):
    p = Path(a.image)
    b = p.read_bytes()
    n = fix_crc(b)
    (Path(a.out) if a.out else p).write_bytes(n)
    print(f'CRC16 trailer {b[-2:].hex()} -> {n[-2:].hex()}  SHA-256 {sha(n)}')


def cmd_card(a):
    files = {}
    # Preserve MODS/... for XX+ while keeping flat cards compatible.
    def valid_path(name):
        bits = name.split('/')
        if any(not re.fullmatch(r'[A-Za-z0-9_+ .-]+', part) or part.endswith(('.', ' '))
               or part in ('.', '..') for part in bits):
            die(f'invalid add-on path: {name!r}')
        return len(bits) == 1 or bits[0] == 'MODS'
    for d in a.addons or []:
        d = Path(d)
        src = zipfile.ZipFile(d) if d.suffix.lower() == '.zip' else None
        try:
            names = src.namelist() if src else [p.relative_to(d).as_posix() for p in d.rglob('*') if p.is_file()]
            for n in names:
                if n.endswith('/') or not valid_path(n):
                    continue
                if n.upper().endswith('.BIN') or (n.upper().endswith('.CFG') and not a.keep_cfg):
                    continue
                files[n] = src.read(n) if src else (d / n).read_bytes()
        finally:
            if src:
                src.close()
    fw = Path(a.firmware)
    b = fw.read_bytes()
    if not crc_ok(b):
        die(f'{fw}: CRC16 invalid')
    m = re.search(r'(EG1630\w{2})\.BIN$', fw.name, re.I)        # "XM-EG1630XM.BIN" from "build all" is fine too
    if not m:
        die('firmware file must be named EG1630xx.BIN')
    fw_name = m.group(1).upper() + '.BIN'
    files[fw_name] = b
    for extra in a.file or []:
        files[Path(extra).name] = Path(extra).read_bytes()
    bins = [k for k in files if k.upper().endswith('.BIN') and k.upper().startswith('EG')]
    assert bins == [fw_name], bins
    out = Path(a.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    if len({n.upper() for n in files}) != len(files):
        die('case collision on a FAT card')
    dirs = ['MODS/LOGS/'] if any(k.startswith('MODS/APPS/') for k in files) else []
    listing = {k: sha(v) for k, v in sorted(files.items())}
    if out.suffix.lower() == '.zip':
        with zipfile.ZipFile(out, 'w', zipfile.ZIP_DEFLATED) as z:
            for name in dirs:
                z.writestr(zipfile.ZipInfo(name, (2026, 1, 1, 0, 0, 0)), b"")
            for k, v in sorted(files.items()):
                z.writestr(zipfile.ZipInfo(k, (2026, 1, 1, 0, 0, 0)), v, compress_type=zipfile.ZIP_DEFLATED)
        with zipfile.ZipFile(out) as z:
            assert z.testzip() is None
    else:
        out.mkdir(parents=True, exist_ok=True)
        for name in dirs:
            (out / name).mkdir(parents=True, exist_ok=True)
        for k, v in files.items():
            (out / k).parent.mkdir(parents=True, exist_ok=True)
            (out / k).write_bytes(v)
    Path(str(out) + '.sha256.json').write_text(json.dumps(dict(firmware=fw_name, files=listing), indent=1))
    print(f'{out}: {len(files)} files, firmware {fw_name} {sha(b)[:16]}...')


def cmd_latest(a):
    """Rebuild the pinned XZ image and its independently versioned SD kit."""
    kit = HERE.parents[1] / 'builds/sd-menu-xz/kit'
    expected = json.loads((kit.parent / 'kit.sha256.json').read_text(encoding='utf-8'))
    actual = {p.relative_to(kit).as_posix(): sha(p.read_bytes()) for p in kit.rglob('*') if p.is_file()}
    if actual != expected:
        die('XZ SD kit changed or incomplete. Restore kit/ before building.')
    out = Path(a.out)
    a.name = 'XZ'
    if a.package and not a.stock:
        # Always validate the supplied package, independent of the legacy cache.
        stock, _ = package_to_stock(a.package)
        out.mkdir(parents=True, exist_ok=True)
        (out / 'EG1630XZ.BIN').write_bytes(resolve('XZ', stock, load_chain(), {}))
    else:
        cmd_build(a)
    image = out / 'EG1630XZ.BIN'
    archive = out / 'XZ-card.zip'
    cmd_card(argparse.Namespace(firmware=image, addons=[kit], file=[], keep_cfg=False, out=archive))
    expected[image.name] = sha(image.read_bytes())
    with zipfile.ZipFile(archive) as z:
        files = {n: sha(z.read(n)) for n in z.namelist() if not n.endswith('/')}
        if files != expected or 'MODS/LOGS/' not in z.namelist() or z.testzip():
            die('XZ archive verification failed')
    print('XZ verified: one image, 2 Open Gate modes, 17 paired LUTs and calibration tools.')


def cmd_workspace(a):
    """Recreate the folder layout the original build scripts expect (Z:\\proshivka layout)."""
    repo = HERE.parents[1]          # .../z50-sd-mods
    coll = repo.parent              # collection root (github2)
    ws = Path(a.out).resolve()
    stock, chain = get_stock(a)

    def tree(src, dst):
        if src.exists():
            shutil.copytree(src, dst, dirs_exist_ok=True)
            print(f'  {dst.relative_to(ws)}  <- {src}')
        else:
            print(f'  MISSING {src}')
    for d in sorted((repo / 'builds').iterdir()):
        tree(d, ws / 'open+lut' / d.name)
    for t in ('s172-tools', 's173-tools', 's174-tools'):      # Open Gate helpers imported by XF and later
        tree(coll / 'z50-open-gate' / 'tools' / t, ws / 'open+lut' / t)
    emu = coll / 'z50-qemu-emulator' / 'workspace-2026-12-16'
    tree(emu / 'tools', ws / 'emulator' / 'tools')
    tree(emu / 'emulator', ws / 'emulator' / 'emulator')
    tree(coll / 'z50-firmware-re' / 'mv10-workspace' / 'apps', ws / 'mv10' / 'apps')
    cache = {}
    for name, node in chain['builds'].items():
        data = resolve(name, stock, chain, cache)
        for rel in node.get('workspace', []):
            dst = ws / rel
            dst.parent.mkdir(parents=True, exist_ok=True)
            dst.write_bytes(data)
    (ws / 'emulator' / 'firmware' / 'extracted').mkdir(parents=True, exist_ok=True)
    (ws / 'emulator' / 'firmware' / 'extracted' / 'z50-eg-stock.bin').write_bytes(stock)
    # headers and shared C sources that build_nka.py expects under ../firewere/firmware
    recon = coll / 'z50-firmware-reconstruction'
    tree(recon / 'include', ws / 'firewere' / 'firmware' / 'include')
    tree(recon / 'src', ws / 'firewere' / 'firmware' / 'src')
    # The XZ register bench imports constants, not the optional upstream patcher.
    module = ws / 'emulator/tools/build_z50.py'
    if module.exists():
        text = module.read_text(encoding='utf-8')
        imp = 'from z30_extensions.patch import Edit, apply_patch'
        fn = 'def build_module(source, profile):'
        if '\n' + imp + '\n' in text and fn in text:
            module.write_text(text.replace(imp, '').replace(fn, fn + '\n    ' + imp), encoding='utf-8')
    # point the workspace COPY of build_nka.py at the user's arm-none-eabi-gcc
    nka = ws / 'emulator' / 'tools' / 'build_nka.py'
    gcc_bin = Path(a.gcc_bin).resolve() if a.gcc_bin else None
    if gcc_bin and nka.exists():
        exe = '.exe' if os.name == 'nt' else ''
        if not (gcc_bin / f'arm-none-eabi-gcc{exe}').exists():
            die(f'{gcc_bin} has no arm-none-eabi-gcc{exe}')
        t = nka.read_text(encoding='utf-8')
        old = "GCC_BIN = FIREWERE/'.toolchain/xpack-arm-none-eabi-gcc-15.2.1-1.1/bin'"
        if old not in t:
            die('build_nka.py layout changed; set GCC_BIN by hand')
        t = t.replace(old, f'GCC_BIN = Path(r"{gcc_bin}")')
        t = t.replace("path = GCC_BIN/f'arm-none-eabi-{name}.exe'", f"path = GCC_BIN/f'arm-none-eabi-{{name}}{exe}'")
        nka.write_text(t, encoding='utf-8')
        print(f'  build_nka.py -> {gcc_bin}')
    else:
        print('  NOTE: no --gcc-bin given; C parts (build_*.py that link .c files) will not compile')
    print(f'\nWorkspace ready: {ws}\nExample: cd "{ws / "open+lut" / "sd-menu-xz"}" ; py -3.12 build_xz.py')


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sp = ap.add_subparsers(dest='cmd', required=True)
    p = sp.add_parser('make', help='ONE COMMAND: package -> stock -> base -> recipe -> card ZIP')
    p.add_argument('recipe', help='recipe JSON (make one with "new")')
    p.add_argument('--package', help='official Z_50_0260.bin: stock is extracted automatically (cached)')
    p.add_argument('--stock', help='stock EG from "extract" (instead of --package)')
    p.add_argument('-o', '--out', help='output folder (default: <recipe folder>/out)')
    p.add_argument('--addons', action='append', help='add-on folder/ZIP instead of the published <base>-card.zip')
    p.add_argument('--no-addons', action='store_true', help='card ZIP with the firmware only')
    p.add_argument('--allow-unchecked', action='store_true', help='allow edits without "old" bytes (not advised)')
    p.set_defaults(f=cmd_make)
    p = sp.add_parser('new', help='write a recipe template')
    p.add_argument('name', help='2 letters/digits of the new version, e.g. XN -> EG1630XN.BIN')
    p.add_argument('--base', default='XM', help='build to start from (default XM)')
    p.add_argument('-o', '--out', help='recipe path (default recipes/my-<NAME>.json)')
    p.add_argument('--force', action='store_true')
    p.set_defaults(f=cmd_new)
    p = sp.add_parser('extract', help='official package -> stock EG (key recovered automatically)')
    p.add_argument('--package', required=True, help='Z_50_0260.bin from Nikon')
    p.add_argument('--key', help='optional key.json (T1/T2/T3) instead of automatic recovery')
    p.add_argument('-o', '--out', default='z50-eg-stock.bin')
    p.set_defaults(f=cmd_extract)
    p = sp.add_parser('key', help='recover the key and save it as key.json')
    p.add_argument('--package', required=True, help='Z_50_0260.bin from Nikon')
    p.add_argument('-o', '--out', default='key.json')
    p.set_defaults(f=cmd_key)
    p = sp.add_parser('info', help='show size/SHA/CRC/build name')
    p.add_argument('images', nargs='+')
    p.add_argument('--string', action='append', help='also find an ASCII string and print its address')
    p.set_defaults(f=cmd_info)
    p = sp.add_parser('build', help='rebuild a published build from stock')
    p.add_argument('name', help='build name (WO, WS, WW, XJ, XM, ...) or "all"')
    p.add_argument('--package', help='official Z_50_0260.bin: stock is extracted automatically (cached)')
    p.add_argument('--stock', help='stock EG from "extract" (instead of --package)')
    p.add_argument('-o', '--out', default='out')
    p.set_defaults(f=cmd_build)
    p = sp.add_parser('apply', help='apply a .z50p.json patch')
    p.add_argument('base')
    p.add_argument('patch')
    p.add_argument('-o', '--out', required=True)
    p.add_argument('--force', action='store_true', help='skip the base SHA-256 check (result is still checked)')
    p.set_defaults(f=cmd_apply)
    p = sp.add_parser('diff', help='make a patch base -> target')
    p.add_argument('base')
    p.add_argument('target')
    p.add_argument('-o', '--out', required=True)
    p.add_argument('--name')
    p.add_argument('--parent')
    p.add_argument('--note')
    p.set_defaults(f=cmd_diff)
    p = sp.add_parser('recipe', help='make a new build from a recipe JSON')
    p.add_argument('recipe')
    p.add_argument('--package', help='official Z_50_0260.bin: stock is extracted automatically (cached)')
    p.add_argument('--stock', help='stock EG from "extract" (instead of --package)')
    p.add_argument('-o', '--out', help='output folder (default: <recipe folder>/out)')
    p.add_argument('--allow-unchecked', action='store_true', help='allow edits without "old" bytes (not advised)')
    p.set_defaults(f=cmd_recipe)
    p = sp.add_parser('add', help='register a NEW build in patches/chain.json (patch from parent, verified)')
    p.add_argument('name', help='chain name, e.g. XN or XN-R2')
    p.add_argument('image', help='the new EG1630xx.BIN')
    p.add_argument('--parent', default='auto', help='parent build name, or "auto" = closest known build (default)')
    p.add_argument('--note', help='one line: what changed, camera status')
    p.add_argument('--file', help='file name on the card (default EG1630<first 2 letters of name>.BIN)')
    p.add_argument('--workspace', action='append', help='path(s) of this image inside a workspace tree, '
                   'e.g. open+lut/sd-menu-xn/out/EG1630XN.BIN (needed when a later builder reads it)')
    p.add_argument('--builder', help='its builder relative to builds/, e.g. sd-menu-xn/build_xn.py (used by "verify")')
    p.add_argument('--force', action='store_true')
    p.add_argument('--package', help='official Z_50_0260.bin: stock is extracted automatically (cached)')
    p.add_argument('--stock', help='stock EG from "extract" (instead of --package)')
    p.set_defaults(f=cmd_add)
    p = sp.add_parser('verify', help='run all original builders in a workspace and compare with chain.json')
    p.add_argument('--ws', required=True, help='tree made by "workspace"')
    p.add_argument('--only', nargs='+', help='only these builds (their parents must be in the tree already)')
    p.add_argument('--package', help='official Z_50_0260.bin: stock is extracted automatically (cached)')
    p.add_argument('--stock', help='stock EG from "extract" (instead of --package)')
    p.set_defaults(f=cmd_verify)
    p = sp.add_parser('fixcrc', help='recompute the CRC16 trailer')
    p.add_argument('image')
    p.add_argument('-o', '--out')
    p.set_defaults(f=cmd_fixcrc)
    p = sp.add_parser('card', help='pack card files (one EG1630*.BIN + add-ons)')
    p.add_argument('firmware')
    p.add_argument('--addons', action='append', help='folder or ZIP with add-on files (repeatable, later wins)')
    p.add_argument('--file', action='append', help='extra single file (repeatable)')
    p.add_argument('--keep-cfg', action='store_true', help='also copy *.CFG user settings')
    p.add_argument('-o', '--out', required=True, help='folder or .zip')
    p.set_defaults(f=cmd_card)
    p = sp.add_parser('workspace', help='layout for running the original build_*.py scripts')
    p.add_argument('--package', help='official Z_50_0260.bin: stock is extracted automatically (cached)')
    p.add_argument('--stock', help='stock EG from "extract" (instead of --package)')
    p.add_argument('--gcc-bin', help='bin folder of xPack arm-none-eabi-gcc 15.2.1-1.1 (contains arm-none-eabi-gcc)')
    p.add_argument('-o', '--out', required=True)
    p.set_defaults(f=cmd_workspace)
    p = sp.add_parser('latest', help='build XZ and the complete verified XZ-card.zip from stock')
    p.add_argument('--package', help='Nikon Z_50_0260.bin')
    p.add_argument('--stock', help='verified stock EG')
    p.add_argument('-o', '--out', default='out')
    p.set_defaults(f=cmd_latest)
    a = ap.parse_args()
    a.f(a)


if __name__ == '__main__':
    main()

