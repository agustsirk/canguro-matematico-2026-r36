# -*- coding: utf-8 -*-
"""
Generador de Códigos QR estándar ISO/IEC 18004 100% Python puro (cero dependencias).

Soporta Versiones 1 a 15 con corrección de errores nivel L (hasta 520 bytes UTF-8),
suficiente para enlaces `https://wa.me/...` con reportes completos de WhatsApp y
enlaces de Solana Explorer directamente en la pantalla 720x720 de la R36 Ultra.
"""

from __future__ import annotations

from typing import List, Tuple
import pygame

# Capacidad en bytes de datos (ECC Level L) y estructura de bloques:
# version -> (total_codewords, ec_per_block, g1_blocks, g1_data, g2_blocks, g2_data)
_VER_INFO = {
    1:  (26,   7,  1,  19, 0,  0),
    2:  (44,  10,  1,  34, 0,  0),
    3:  (70,  15,  1,  55, 0,  0),
    4:  (100, 20,  1,  80, 0,  0),
    5:  (134, 26,  1, 108, 0,  0),
    6:  (172, 18,  2,  68, 0,  0),
    7:  (196, 20,  2,  78, 0,  0),
    8:  (242, 24,  2,  97, 0,  0),
    9:  (292, 30,  2, 116, 0,  0),
    10: (346, 18,  2,  68, 2, 69),
    11: (404, 20,  4,  81, 0,  0),
    12: (466, 24,  2,  92, 2, 93),
    13: (532, 26,  4, 107, 0,  0),
    14: (581, 30,  3, 115, 1, 116),
    15: (655, 22,  5,  87, 1, 88),
}

_ALIGN_POS = {
    1: [],
    2: [6, 18],
    3: [6, 22],
    4: [6, 26],
    5: [6, 30],
    6: [6, 34],
    7: [6, 22, 38],
    8: [6, 24, 42],
    9: [6, 26, 46],
    10: [6, 28, 50],
    11: [6, 30, 54],
    12: [6, 32, 58],
    13: [6, 34, 62],
    14: [6, 26, 46, 66],
    15: [6, 26, 48, 70],
}

# Tablas GF(256) con polinomio primitivo 0x11D
_EXP = [0] * 512
_LOG = [0] * 256
_x = 1
for _i in range(255):
    _EXP[_i] = _x
    _LOG[_x] = _i
    _x <<= 1
    if _x & 0x100:
        _x ^= 0x11D
for _i in range(255, 512):
    _EXP[_i] = _EXP[_i - 255]


def _gf_mul(a: int, b: int) -> int:
    if a == 0 or b == 0:
        return 0
    return _EXP[_LOG[a] + _LOG[b]]


def _rs_gen_poly(degree: int) -> List[int]:
    poly = [1]
    for i in range(degree):
        nxt = [0] * (len(poly) + 1)
        f = _EXP[i]
        for j, c in enumerate(poly):
            nxt[j] ^= c
            nxt[j + 1] ^= _gf_mul(c, f)
        poly = nxt
    return poly


def _rs_encode(data: List[int], ec_len: int) -> List[int]:
    gen = _rs_gen_poly(ec_len)
    buf = list(data) + [0] * ec_len
    for i in range(len(data)):
        coef = buf[i]
        if coef != 0:
            for j in range(1, len(gen)):
                buf[i + j] ^= _gf_mul(gen[j], coef)
    return buf[len(data):]


def _format_bits(ecc_bits: int, mask: int) -> int:
    data = (ecc_bits << 3) | mask
    rem = data << 10
    for i in range(4, -1, -1):
        if rem & (1 << (i + 10)):
            rem ^= 0x537 << i
    return ((data << 10) | rem) ^ 0x5412


def _version_bits(ver: int) -> int:
    rem = ver << 12
    for i in range(5, -1, -1):
        if rem & (1 << (i + 12)):
            rem ^= 0x1F25 << i
    return (ver << 12) | rem


def _choose_version(byte_len: int) -> int:
    for v in range(1, 16):
        _, _, g1b, g1d, g2b, g2d = _VER_INFO[v]
        data_bytes = g1b * g1d + g2b * g2d
        # Overhead: 4 bits mode + (8 o 16 bits count) + 4 bits terminator
        count_bits = 8 if v <= 9 else 16
        cap_bytes = (data_bytes * 8 - 4 - count_bits) // 8
        if byte_len <= cap_bytes:
            return v
    return 15


def encode_qr_matrix(text: str) -> List[List[bool]]:
    """Codifica una cadena UTF-8 en una matriz booleana NxN (True = módulo oscuro)."""
    raw = text.encode("utf-8")
    ver = _choose_version(len(raw))
    _, ec_len, g1b, g1d, g2b, g2d = _VER_INFO[ver]
    total_data = g1b * g1d + g2b * g2d
    count_bits = 8 if ver <= 9 else 16
    max_raw = (total_data * 8 - 4 - count_bits) // 8
    if len(raw) > max_raw:
        raw = raw[:max_raw]

    # Bitstream: Byte mode (0100) + length + payload + terminator + padding
    bits: List[int] = []

    def push_bits(val: int, n: int) -> None:
        for i in range(n - 1, -1, -1):
            bits.append((val >> i) & 1)

    push_bits(0b0100, 4)
    push_bits(len(raw), count_bits)
    for b in raw:
        push_bits(b, 8)

    cap_bits = total_data * 8
    term = min(4, cap_bits - len(bits))
    push_bits(0, term)
    while len(bits) % 8 != 0:
        bits.append(0)

    data_cw = []
    for i in range(0, len(bits), 8):
        byte_v = 0
        for j in range(8):
            byte_v = (byte_v << 1) | bits[i + j]
        data_cw.append(byte_v)

    pad_cycle = (0xEC, 0x11)
    pi = 0
    while len(data_cw) < total_data:
        data_cw.append(pad_cycle[pi % 2])
        pi += 1

    # Dividir en bloques y calcular Reed-Solomon
    blocks_data: List[List[int]] = []
    blocks_ec: List[List[int]] = []
    pos = 0
    for _ in range(g1b):
        blk = data_cw[pos : pos + g1d]
        pos += g1d
        blocks_data.append(blk)
        blocks_ec.append(_rs_encode(blk, ec_len))
    for _ in range(g2b):
        blk = data_cw[pos : pos + g2d]
        pos += g2d
        blocks_data.append(blk)
        blocks_ec.append(_rs_encode(blk, ec_len))

    # Interleaving oficial
    interleaved: List[int] = []
    max_d = max(len(b) for b in blocks_data)
    for i in range(max_d):
        for blk in blocks_data:
            if i < len(blk):
                interleaved.append(blk[i])
    for i in range(ec_len):
        for ec in blocks_ec:
            interleaved.append(ec[i])

    all_bits: List[int] = []
    for cw in interleaved:
        for i in range(7, -1, -1):
            all_bits.append((cw >> i) & 1)

    size = 17 + 4 * ver
    grid: List[List[int]] = [[-1] * size for _ in range(size)]
    is_func: List[List[bool]] = [[False] * size for _ in range(size)]

    def set_func(r: int, c: int, val: int) -> None:
        if 0 <= r < size and 0 <= c < size:
            grid[r][c] = val
            is_func[r][c] = True

    # Patrones buscadores (finders) + separadores
    def draw_finder(r0: int, c0: int) -> None:
        for dr in range(-1, 8):
            for dc in range(-1, 8):
                r, c = r0 + dr, c0 + dc
                if not (0 <= r < size and 0 <= c < size):
                    continue
                if 0 <= dr <= 6 and 0 <= dc <= 6:
                    dark = (
                        dr in (0, 6)
                        or dc in (0, 6)
                        or (2 <= dr <= 4 and 2 <= dc <= 4)
                    )
                    set_func(r, c, 1 if dark else 0)
                else:
                    set_func(r, c, 0)

    draw_finder(0, 0)
    draw_finder(0, size - 7)
    draw_finder(size - 7, 0)

    # Patrones de alineación
    ap = _ALIGN_POS[ver]
    for ar in ap:
        for ac in ap:
            if is_func[ar][ac]:
                continue
            for dr in range(-2, 3):
                for dc in range(-2, 3):
                    dark = max(abs(dr), abs(dc)) in (0, 2)
                    set_func(ar + dr, ac + dc, 1 if dark else 0)

    # Líneas de sincronización (timing)
    for i in range(8, size - 8):
        if not is_func[6][i]:
            set_func(6, i, 1 if i % 2 == 0 else 0)
        if not is_func[i][6]:
            set_func(i, 6, 1 if i % 2 == 0 else 0)

    # Módulo oscuro fijo
    set_func(size - 8, 8, 1)

    # Reservar zonas de información de formato
    for i in range(9):
        if i != 6:
            set_func(8, i, 0)
            set_func(i, 8, 0)
    for i in range(8):
        set_func(8, size - 1 - i, 0)
        set_func(size - 1 - i, 8, 0)

    # Información de versión (>= 7)
    if ver >= 7:
        vbits = _version_bits(ver)
        for i in range(18):
            bit = (vbits >> i) & 1
            r = i // 3
            c = size - 11 + (i % 3)
            set_func(r, c, bit)
            set_func(c, r, bit)

    # Colocación en zigzag de los bits de datos
    bi = 0
    up = True
    col = size - 1
    while col > 0:
        if col == 6:
            col -= 1
        rows = range(size - 1, -1, -1) if up else range(size)
        for row in rows:
            for dc in (0, -1):
                c = col + dc
                if not is_func[row][c]:
                    grid[row][c] = all_bits[bi] if bi < len(all_bits) else 0
                    bi += 1
        col -= 2
        up = not up

    # Evaluar las 8 máscaras y elegir la de menor penalización
    def mask_cond(m: int, r: int, c: int) -> bool:
        if m == 0:
            return (r + c) % 2 == 0
        if m == 1:
            return r % 2 == 0
        if m == 2:
            return c % 3 == 0
        if m == 3:
            return (r + c) % 3 == 0
        if m == 4:
            return (r // 2 + c // 3) % 2 == 0
        if m == 5:
            return (r * c) % 2 + (r * c) % 3 == 0
        if m == 6:
            return ((r * c) % 2 + (r * c) % 3) % 2 == 0
        return ((r + c) % 2 + (r * c) % 3) % 2 == 0

    def apply_format(mat: List[List[int]], mask: int) -> None:
        # ECC Level L -> format indicator 01
        fb = _format_bits(0b01, mask)
        coords1 = [
            (8, 0), (8, 1), (8, 2), (8, 3), (8, 4), (8, 5), (8, 7), (8, 8),
            (7, 8), (5, 8), (4, 8), (3, 8), (2, 8), (1, 8), (0, 8),
        ]
        coords2 = [
            (size - 1, 8), (size - 2, 8), (size - 3, 8), (size - 4, 8),
            (size - 5, 8), (size - 6, 8), (size - 7, 8),
            (8, size - 8), (8, size - 7), (8, size - 6), (8, size - 5),
            (8, size - 4), (8, size - 3), (8, size - 2), (8, size - 1),
        ]
        for i in range(15):
            bit = (fb >> (14 - i)) & 1
            r1, c1 = coords1[i]
            r2, c2 = coords2[i]
            mat[r1][c1] = bit
            mat[r2][c2] = bit

    def score_matrix(mat: List[List[int]]) -> int:
        pen = 0
        # Regla 1: rachas horizontales y verticales
        for r in range(size):
            run = 1
            for c in range(1, size):
                if mat[r][c] == mat[r][c - 1]:
                    run += 1
                else:
                    if run >= 5:
                        pen += 3 + (run - 5)
                    run = 1
            if run >= 5:
                pen += 3 + (run - 5)
        for c in range(size):
            run = 1
            for r in range(1, size):
                if mat[r][c] == mat[r - 1][c]:
                    run += 1
                else:
                    if run >= 5:
                        pen += 3 + (run - 5)
                    run = 1
            if run >= 5:
                pen += 3 + (run - 5)
        # Regla 2: bloques 2x2
        for r in range(size - 1):
            for c in range(size - 1):
                v = mat[r][c]
                if v == mat[r][c + 1] == mat[r + 1][c] == mat[r + 1][c + 1]:
                    pen += 3
        # Regla 4: balance de oscuros
        dark = sum(sum(row) for row in mat)
        pct = abs(dark * 100 // (size * size) - 50)
        pen += (pct // 5) * 10
        return pen

    best_mat = None
    best_pen = 10**9
    for m in range(8):
        cand = [
            [
                grid[r][c] ^ (1 if (not is_func[r][c] and mask_cond(m, r, c)) else 0)
                for c in range(size)
            ]
            for r in range(size)
        ]
        apply_format(cand, m)
        p = score_matrix(cand)
        if p < best_pen:
            best_pen = p
            best_mat = cand

    assert best_mat is not None
    return [[bool(cell) for cell in row] for row in best_mat]


def render_qr_surface(
    text: str,
    target_px: int = 240,
    fg: Tuple[int, int, int] = (16, 24, 44),
    bg: Tuple[int, int, int] = (255, 255, 255),
) -> pygame.Surface:
    """Renderiza un código QR nítido con margen tranquilo (quiet zone = 4 módulos)."""
    mat = encode_qr_matrix(text)
    n = len(mat)
    quiet = 4
    total_mod = n + quiet * 2
    cell = max(2, target_px // total_mod)
    actual = total_mod * cell
    surf = pygame.Surface((actual, actual))
    surf.fill(bg)
    for r, row in enumerate(mat):
        y = (r + quiet) * cell
        for c, val in enumerate(row):
            if val:
                pygame.draw.rect(surf, fg, ((c + quiet) * cell, y, cell, cell))
    if actual != target_px:
        surf = pygame.transform.scale(surf, (target_px, target_px))
    return surf
