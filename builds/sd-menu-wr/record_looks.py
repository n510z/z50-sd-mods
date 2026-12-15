# SPDX-License-Identifier: GPL-3.0-or-later
"""Measure three independent tone curves against the seven Z3D assets. Offline only."""
import binascii
import json
from pathlib import Path
import struct

import numpy as np

from build import HERE, LUT, sha

DEST = HERE / 'record_looks'
STOCK = LUT / 'STOCK.NKC'
SOURCES = [*sorted((HERE/'card').glob('*.Z3D')), HERE/'out/library/LUT01.Z3D']
MAX = 29271
ONE = 65535


def read_stock(data):
    if len(data) != 1252 or data[:4] != b'NKC1':
        raise ValueError('Expected NKC1 stock file')
    t = np.frombuffer(data, '<u2', offset=16).astype(int).reshape(3, 206)
    if (np.any(t != t[0]) or tuple(t[0, [0, 204, 205]]) != (0, MAX, 0)
            or np.any(np.diff(t[0, :205]) <= 0)):
        raise ValueError('Unsupported STOCK calibration')
    return t[0, :205]


def unpack(data):
    if len(data) < 36:
        raise ValueError('Truncated Z3D')
    magic, n, *domain = struct.unpack_from('<4sI6i', data)
    if (magic != b'Z3D1' or domain != [0]*3+[ONE]*3 or not 2 <= n <= 65
            or len(data) != 36 + 12*n**3
            or binascii.crc32(data[:-4]) != int.from_bytes(data[-4:], 'little')):
        raise ValueError('Expected complete unit-domain Z3D1 with CRC')
    return np.frombuffer(data, '<i4', count=n**3*3, offset=32).reshape(n, n, n, 3)


def lookup(grid, pixels):
    """Replicate cube3d.h tetrahedra on integer RGB16, including Q16 rounding."""
    n = len(grid)
    x = pixels.astype(np.int64)*(n-1)
    base = np.minimum(x//ONE, n-2)
    frac = ((x-base*ONE)*65536 + ONE//2)//ONE
    order = np.argsort(-frac, axis=1, kind='stable')
    strides = np.array([1, n, n*n])
    indices = base @ strides
    corners = np.column_stack([indices, indices[:, None] + np.cumsum(strides[order], axis=1)])
    weights = -np.diff(np.take_along_axis(frac, order, axis=1), prepend=65536, append=0)
    accum = (grid.reshape(-1, 3)[corners]*weights[:, :, None]).sum(axis=1)
    return ((accum + 32768) >> 16).clip(0, ONE).astype('<u2')


def fit(grid, stock):
    # Z3D layout [blue, green, red, output]. Every 1D curve must return one
    # value per input level irrespective of the two other input channels.
    n = len(grid)
    colors = grid.astype(float).clip(0, ONE)/ONE
    lines = np.stack([np.moveaxis(colors[..., i], 2-i, 0).reshape(n, -1)
                      for i in range(3)])
    mean = lines.mean(axis=2)
    rmse_floor = np.sqrt(((lines-mean[:, :, None])**2).mean())
    max_floor = np.ptp(lines, axis=2).max()/2
    # Preserve greys to within 1.5 display codes at the cube knots. The
    # projection is the closest mean under this pointwise constraint.
    i = np.arange(n)
    neutral = colors[i, i, i].T
    curves = np.clip(mean, neutral-1.5/255, neutral+1.5/255)
    x = np.linspace(0, 1, n)
    table = np.rint([np.interp(stock/MAX, x, ch)*MAX for ch in curves]).astype('<u2')
    return table, dict(node_rmse_lower_bound=round(255*rmse_floor, 4),
                       node_max_lower_bound=round(255*max_floor, 4))


def nkc(name, table):
    if table.shape != (3, 205) or table.min() < 0 or table.max() > MAX:
        raise ValueError('Invalid tone table')
    return struct.pack('<4s12s', b'NKC1', ('1D '+name).encode('ascii')) + np.pad(
        table.astype('<u2'), ((0, 0), (0, 1))).tobytes()


def predict(stock, table, pixels):
    """Software model in stock output coordinates. No sensor calibration assumed."""
    return np.column_stack([np.interp(pixels[:, i]/ONE, stock/MAX, ch/MAX)
                            for i, ch in enumerate(table)])


def errors(y, ref):
    delta = np.abs(y-ref)*255
    return {k: round(float(v), 4) for k, v in dict(
        mae=delta.mean(), rmse=np.sqrt((delta**2).mean()),
        pixel_max_p95=np.percentile(delta.max(axis=1), 95), maximum=delta.max()).items()}


def arm_check(data, payload, test):
    """Run the WR menu parser, both table writers and the exact RGB16 code."""
    from test_mods import apply, lab, row
    from test_cube import render
    m = lab()
    m.files.update({'A:\\MOD08.Z50': b'Z50MOD 1|L|CHECK\ncube|TEST.Z3D|FULL\nlut|TEST.NKC|TONE\n',
                    'A:\\TEST.Z3D': data, 'A:\\TEST.NKC': payload})
    assert m.parse() > 1
    apply(m, 'FULL')
    assert np.array_equal(render(m, test), lookup(unpack(data), test))
    initial = [m.tone(i) for i in (0, 1)]
    apply(m, 'TONE')
    assert m.word(m.word(0xd0395ef4)+2676) == 0
    for processor in (0, 1):
        for i, copy in enumerate(m.tone(processor)):
            pos = 16+412*(i//2)
            assert copy[:410] == payload[pos:pos+410]
    m.word(0xc24df5f4, 0)
    assert [m.tone(i) for i in (0, 1)] == initial
    m.word(0xc24df5f4, 1)
    for bad in (payload[:-1], payload[:-2]+b'\x01\x00', payload[:16]+b'\xff\xff'+payload[18:]):
        m.files['A:\\TEST.NKC'] = bad
        assert m.choose(row(m, 'TONE')) != 0
    assert m.tone(0)[0][:410] == payload[16:426]
    apply(m, 'CHECK')
    assert [m.tone(i) for i in (0, 1)] == initial
    return True


def main():
    from test_menu import raw
    if not __debug__:
        raise RuntimeError('Do not use -O. Assertions are part of this measurement.')
    data = STOCK.read_bytes()
    stock = read_stock(data)
    assert np.array_equal(read_stock(nkc('IDENTITY', np.tile(stock, (3, 1)))), stock)
    rng = np.random.default_rng(260)
    rgb = rng.integers(0, 65536, (32768, 3), dtype='<u2')
    grey = np.repeat(np.arange(256, dtype='<u2')[:, None]*257, 3, axis=1)
    bars = np.array([[0,0,0], [0,1,0], [1,0,0], [0,0,1], [1,1,1], [0,1,1], [1,0,1], [1,1,0]], '<u2')*ONE
    assert np.allclose(predict(stock, np.tile(stock, (3, 1)), rgb), rgb/ONE)
    report = dict(stock_sha256=sha(data), firmware_sha256=sha(raw),
                  test='Unicorn WR, mocked SD and MMIO. Modelled RGB errors in 8-bit codes. No physical MOV.',
                  seed=260, uniform_count=len(rgb), results={})
    DEST.mkdir(exist_ok=True)
    for path in SOURCES:
        name = path.stem
        data = path.read_bytes()
        grid = unpack(data)
        table, result = fit(grid, stock)
        payload = nkc(name, table)
        result.update(cube_sha256=sha(data), nkc_sha256=sha(payload),
                      decreasing_steps=int((np.diff(table.astype(int)) < 0).sum()))
        for scene, samples in [('rgb', rgb), ('grey', grey), ('bars', bars)]:
            target = lookup(grid, samples)/ONE
            est = predict(stock, table, samples)
            result[scene] = errors(est, target)
            if scene == 'rgb':
                result['unmodified'] = errors(samples/ONE, target)
            if scene == 'bars':
                result['bars_rgb8'] = {k: np.rint(v*255).astype(int).tolist() for k, v in
                                       [('input', samples/ONE), ('Z3D', target), ('NKC1', est)]}
        result['passes_lab_screen'] = bool(
            result['rgb']['pixel_max_p95'] <= 12 and result['grey']['maximum'] <= 2
            and result['bars']['maximum'] <= 24 and result['rgb']['rmse'] < result['unmodified']['rmse']
            and not result['decreasing_steps'])
        result['arm_pass'] = arm_check(data, payload, np.vstack([rgb[:128], bars]))
        report['results'][name] = result
        (DEST/(name+'.NKC')).write_bytes(payload)
        print(name, result['rgb'], 'grey max', result['grey']['maximum'], 'bars max',
              result['bars']['maximum'], 'pass', result['passes_lab_screen'], flush=True)
    (DEST/'measurements.json').write_text(json.dumps(report, indent=2)+'\n', encoding='utf-8')


if __name__ == '__main__':
    main()

