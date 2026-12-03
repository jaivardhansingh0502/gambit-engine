"""Zero-dependency ISO-18004 QR Code (Byte mode, EC Level L, Versions 1..6) encoder."""

_ALIGNMENT_CENTERS = {
    1: (),
    2: (6, 18),
    3: (6, 22),
    4: (6, 26),
    5: (6, 30),
    6: (6, 34),
}

# (version, block_count, data_per_block, ecc_per_block) for EC Level L
_VERSION_SPEC_L = (
    (1, 1, 19, 7),
    (2, 1, 34, 10),
    (3, 1, 55, 15),
    (4, 1, 80, 20),
    (5, 1, 108, 26),
    (6, 2, 68, 18),
)

_GF_EXP = [1] * 512
_GF_LOG = [0] * 256
_x = 1
for _i in range(1, 255):
    _x <<= 1
    if _x & 0x100:
        _x ^= 0x11D
    _GF_EXP[_i] = _x
    _GF_LOG[_x] = _i
for _i in range(255, 512):
    _GF_EXP[_i] = _GF_EXP[_i - 255]


def _gf_mul(a, b):
    if a == 0 or b == 0:
        return 0
    return _GF_EXP[_GF_LOG[a] + _GF_LOG[b]]


def _rs_generator(degree):
    poly = [1]
    for i in range(degree):
        next_poly = [0] * (len(poly) + 1)
        factor = _GF_EXP[i]
        for j, coef in enumerate(poly):
            next_poly[j] ^= coef
            next_poly[j + 1] ^= _gf_mul(coef, factor)
        poly = next_poly
    return poly


def _rs_remainder(data, ecc_len):
    gen = _rs_generator(ecc_len)
    res = [0] * ecc_len
    for b in data:
        factor = b ^ res[0]
        res = res[1:] + [0]
        for j in range(ecc_len):
            res[j] ^= _gf_mul(gen[j + 1], factor)
    return res


def _format_bits_l(mask):
    data = (0b01 << 3) | (mask & 0x7)
    rem = data << 10
    for bit in range(14, 9, -1):
        if rem & (1 << bit):
            rem ^= 0x537 << (bit - 10)
    return ((data << 10) | rem) ^ 0x5412


def _mask_bit(mask, r, c):
    if mask == 0:
        return (r + c) % 2 == 0
    if mask == 1:
        return r % 2 == 0
    if mask == 2:
        return c % 3 == 0
    if mask == 3:
        return (r + c) % 3 == 0
    if mask == 4:
        return ((r // 2) + (c // 3)) % 2 == 0
    if mask == 5:
        return ((r * c) % 2 + (r * c) % 3) == 0
    if mask == 6:
        return (((r * c) % 2 + (r * c) % 3) % 2) == 0
    return (((r + c) % 2 + (r * c) % 3) % 2) == 0


def _penalty_score(mat):
    n = len(mat)
    score = 0
    for r in range(n):
        run_len = 1
        for c in range(1, n):
            if mat[r][c] == mat[r][c - 1]:
                run_len += 1
            else:
                if run_len >= 5:
                    score += run_len - 2
                run_len = 1
        if run_len >= 5:
            score += run_len - 2
    for c in range(n):
        run_len = 1
        for r in range(1, n):
            if mat[r][c] == mat[r - 1][c]:
                run_len += 1
            else:
                if run_len >= 5:
                    score += run_len - 2
                run_len = 1
        if run_len >= 5:
            score += run_len - 2
    for r in range(n - 1):
        for c in range(n - 1):
            v = mat[r][c]
            if mat[r][c + 1] == v and mat[r + 1][c] == v and mat[r + 1][c + 1] == v:
                score += 3
    return score


def encode_qr_matrix(text):
    """Return a 2D square matrix of bools (True=dark module) for text (UTF-8 <= 134 bytes)."""
    raw = str(text or "").encode("utf-8")
    spec = None
    for row in _VERSION_SPEC_L:
        ver, nblk, dpb, epb = row
        cap = nblk * dpb
        if 2 + len(raw) <= cap:
            spec = row
            break
    if spec is None:
        raise ValueError("Text too long for QR Version 1..6 (max 134 UTF-8 bytes).")

    ver, nblk, dpb, epb = spec
    total_data = nblk * dpb

    # Byte mode bit stream: 0100 + 8-bit length + bytes + terminator
    bits = [0, 1, 0, 0]
    for b in [len(raw)] + list(raw):
        for shift in range(7, -1, -1):
            bits.append((b >> shift) & 1)
    for _ in range(min(4, total_data * 8 - len(bits))):
        bits.append(0)
    while len(bits) % 8 != 0:
        bits.append(0)

    codewords = []
    for i in range(0, len(bits), 8):
        val = 0
        for b in bits[i : i + 8]:
            val = (val << 1) | b
        codewords.append(val)

    pad_idx = 0
    while len(codewords) < total_data:
        codewords.append(0xEC if pad_idx % 2 == 0 else 0x11)
        pad_idx += 1

    # Split into blocks and interleave data + ECC
    blocks = []
    ecc_blocks = []
    for b in range(nblk):
        blk = codewords[b * dpb : (b + 1) * dpb]
        blocks.append(blk)
        ecc_blocks.append(_rs_remainder(blk, epb))

    final_bytes = []
    for i in range(dpb):
        for b in range(nblk):
            final_bytes.append(blocks[b][i])
    for i in range(epb):
        for b in range(nblk):
            final_bytes.append(ecc_blocks[b][i])

    stream = []
    for b in final_bytes:
        for shift in range(7, -1, -1):
            stream.append((b >> shift) & 1)

    n = 17 + ver * 4
    base = [[None] * n for _ in range(n)]
    reserved = [[False] * n for _ in range(n)]

    def set_fn(r, c, dark):
        if 0 <= r < n and 0 <= c < n:
            base[r][c] = bool(dark)
            reserved[r][c] = True

    # Finder patterns + separators
    for fr, fc in ((0, 0), (0, n - 7), (n - 7, 0)):
        for dr in range(-1, 8):
            for dc in range(-1, 8):
                rr, cc = fr + dr, fc + dc
                if 0 <= rr < n and 0 <= cc < n:
                    inside = 0 <= dr <= 6 and 0 <= dc <= 6
                    dark = inside and (
                        dr in (0, 6) or dc in (0, 6) or (2 <= dr <= 4 and 2 <= dc <= 4)
                    )
                    set_fn(rr, cc, dark)

    # Alignment patterns
    centers = _ALIGNMENT_CENTERS[ver]
    for ar in centers:
        for ac in centers:
            if reserved[ar][ac]:
                continue
            for dr in range(-2, 3):
                for dc in range(-2, 3):
                    dark = max(abs(dr), abs(dc)) != 1
                    set_fn(ar + dr, ac + dc, dark)

    # Timing patterns & dark module
    for i in range(8, n - 8):
        if not reserved[6][i]:
            set_fn(6, i, i % 2 == 0)
        if not reserved[i][6]:
            set_fn(i, 6, i % 2 == 0)
    set_fn(4 * ver + 9, 8, True)

    # Reserve format info strips
    for i in range(9):
        if not reserved[8][i]:
            reserved[8][i] = True
            base[8][i] = False
        if not reserved[i][8]:
            reserved[i][8] = True
            base[i][8] = False
    for i in range(8):
        reserved[8][n - 1 - i] = True
        base[8][n - 1 - i] = False
    for i in range(7):
        reserved[n - 1 - i][8] = True
        base[n - 1 - i][8] = False

    # Place data bits
    idx = 0
    col = n - 1
    upward = True
    while col > 0:
        if col == 6:
            col -= 1
        rows = range(n - 1, -1, -1) if upward else range(n)
        for r in rows:
            for dc in (0, -1):
                c = col + dc
                if not reserved[r][c]:
                    bit = stream[idx] if idx < len(stream) else 0
                    base[r][c] = bool(bit)
                    idx += 1
        col -= 2
        upward = not upward

    # Try all 8 masks and pick lowest penalty
    best_mat = None
    best_pen = 10**9
    for mask in range(8):
        cand = [row[:] for row in base]
        for r in range(n):
            for c in range(n):
                if not reserved[r][c] and _mask_bit(mask, r, c):
                    cand[r][c] = not cand[r][c]

        fmt = _format_bits_l(mask)
        for i in range(6):
            bit = bool((fmt >> (14 - i)) & 1)
            cand[8][i] = bit
            cand[n - 1 - i][8] = bit
        cand[8][7] = bool((fmt >> 8) & 1)
        cand[n - 7][8] = bool((fmt >> 8) & 1)
        cand[8][8] = bool((fmt >> 7) & 1)
        cand[8][n - 8] = bool((fmt >> 7) & 1)
        cand[7][8] = bool((fmt >> 6) & 1)
        cand[8][n - 7] = bool((fmt >> 6) & 1)
        for i in range(6):
            bit = bool((fmt >> (5 - i)) & 1)
            cand[5 - i][8] = bit
            cand[8][n - 6 + i] = bit

        pen = _penalty_score(cand)
        if pen < best_pen:
            best_pen = pen
            best_mat = cand

    return best_mat
