import os

# Byte translation tables.
# Cell grid: wall/newline -> 1, open/start/exit -> 0 (visited is marked 1).
TAB_CELL = bytes.maketrans(b'#.\nSE', b'\x01\x00\x01\x00\x00')
# Whole-grid bitset: wall/newline -> '0', open/start/exit -> '1'.
TAB_BIT = bytes.maketrans(b'#.\nSE', b'01011')
# Row bitsets for the monotone check: newline kept as the row separator.
TAB_ROW = bytes.maketrans(b'#.\nSE', b'01\n11')


def cell_bfs(chunk, stride, start, target, cap=0):
    """Level BFS on a padded byte grid.

    The newline at the end of each row is a wall byte, so left/right moves
    cannot wrap; one padding row of walls at the top and bottom stops
    up/down moves off the grid.  With cap > 0, give up (return None) once
    more than cap cells have been visited: used as a probe for a side that
    may be shut in a small pocket.
    """
    g = bytearray(b'\x01' * stride)
    g += chunk.translate(TAB_CELL)
    g += b'\x01' * stride
    s = start + stride
    t = target + stride
    g[s] = 1
    frontier = [s]
    dist = 0
    seen = 1
    while frontier:
        dist += 1
        nxt = []
        ap = nxt.append
        for p in frontier:
            n = p - 1
            if not g[n]:
                if n == t:
                    return dist
                g[n] = 1
                ap(n)
            n = p + 1
            if not g[n]:
                if n == t:
                    return dist
                g[n] = 1
                ap(n)
            n = p - stride
            if not g[n]:
                if n == t:
                    return dist
                g[n] = 1
                ap(n)
            n = p + stride
            if not g[n]:
                if n == t:
                    return dist
                g[n] = 1
                ap(n)
        if cap:
            seen += len(nxt)
            if seen > cap:
                return None
        frontier = nxt
    return -1


def bit_bfs(chunk, stride, s, e, open_cells):
    """Level BFS over the whole grid as one big integer.

    Bit i of the integer is one input byte (newlines included, as wall
    bits between rows), so the four neighbours of every frontier cell are
    four shifts.  Returns None to fall back to the cell BFS when the
    frontier stays narrow for many levels (a long corridor), where the
    per-level cost of shifting a grid-sized integer stops paying off.
    """
    bits = chunk.translate(TAB_BIT)
    length = len(bits)
    remaining = int(bits, 2)
    frontier = 1 << (length - 1 - s)
    ebit = 1 << (length - 1 - e)
    remaining ^= frontier
    dist = 0
    while frontier:
        dist += 1
        frontier = ((frontier << 1) | (frontier >> 1) |
                    (frontier << stride) | (frontier >> stride)) & remaining
        if frontier & ebit:
            return dist
        remaining ^= frontier
        if dist == 32 or dist == 128 or dist == 384 or dist == 1024:
            limit = 16 if dist == 32 else 24 if dist == 128 else 32 if dist == 384 else 64
            if frontier.bit_count() < limit and remaining.bit_count() * 5 > open_cells:
                return None
    return -1


def monotone(chunk, cols, sr, sc, er, ec):
    """True when a shortest (Manhattan-length) path exists.

    Such a path only moves towards the exit, so reachability propagates
    row by row from the start row to the exit row.  Each row is a bitset;
    the horizontal flood along a row is done by doubling shifts masked
    with runs of open cells.
    """
    dr = 1 if er > sr else -1
    dc = 1 if ec > sc else -1
    lines = chunk.translate(TAB_ROW).split(b'\n')
    sbit = 1 << (cols - 1 - sc)
    ebit = 1 << (cols - 1 - ec)
    reach = 0
    r = sr
    while True:
        line = lines[r]
        o = int(line, 2) if line.strip(b'0') else 0
        x = (reach | (sbit if r == sr else 0)) & o
        if dc > 0:
            x |= (x >> 1) & o
            m = o & (o >> 1)
            x |= (x >> 2) & m
            k = 4
            while k < cols:
                m &= m >> (k >> 1)
                x |= (x >> k) & m
                k <<= 1
        else:
            x |= (x << 1) & o
            m = o & (o << 1)
            x |= (x << 2) & m
            k = 4
            while k < cols:
                m &= m << (k >> 1)
                x |= (x << k) & m
                k <<= 1
        if not x:
            return False
        reach = x
        if r == er:
            return bool(reach & ebit)
        r += dr


def degree(chunk, rows, cols, stride, pos):
    r, c = divmod(pos, stride)
    d = 0
    if c > 0 and chunk[pos - 1] != 35:
        d += 1
    if c < cols - 1 and chunk[pos + 1] != 35:
        d += 1
    if r > 0 and chunk[pos - stride] != 35:
        d += 1
    if r < rows - 1 and chunk[pos + stride] != 35:
        d += 1
    return d


def solve(chunk):
    cols = chunk.find(b'\n')
    stride = cols + 1
    rows = len(chunk) // stride
    s = chunk.find(b'S')
    e = chunk.find(b'E')
    sr, sc = divmod(s, stride)
    er, ec = divmod(e, stride)
    manh = abs(er - sr) + abs(ec - sc)
    if manh == 1:
        return 1
    if rows == 1 or cols == 1:
        lo, hi = (s, e) if s < e else (e, s)
        return manh if chunk.find(b'#', lo, hi) < 0 else -1
    ds = degree(chunk, rows, cols, stride, s)
    de = degree(chunk, rows, cols, stride, e)
    if ds == 0 or de == 0:
        return -1
    walls = chunk.count(35)
    if walls == 0:
        return manh
    # A clear straight line or L-shaped route is a Manhattan path.
    clo, chi = (sc, ec) if sc < ec else (ec, sc)
    rlo, rhi = (sr, er) if sr < er else (er, sr)
    # Segments are inclusive of both ends so the corner cell is checked.
    if sr == er:
        if chunk.find(b'#', sr * stride + clo, sr * stride + chi + 1) < 0:
            return manh
    elif sc == ec:
        if chunk[rlo * stride + sc:(rhi + 1) * stride + sc:stride].find(b'#') < 0:
            return manh
    else:
        if (chunk.find(b'#', sr * stride + clo, sr * stride + chi + 1) < 0 and
                chunk[rlo * stride + ec:(rhi + 1) * stride + ec:stride].find(b'#') < 0):
            return manh
        if (chunk[rlo * stride + sc:(rhi + 1) * stride + sc:stride].find(b'#') < 0 and
                chunk.find(b'#', er * stride + clo, er * stride + chi + 1) < 0):
            return manh
    cells = rows * cols
    density = walls / cells
    # Probe the more enclosed end: if it is shut in a small pocket, the
    # answer is settled without searching the whole grid.
    if cells >= 20000 and density < 0.44 and min(ds, de) <= 2:
        if de <= ds:
            ans = cell_bfs(chunk, stride, e, s, cap=2048)
        else:
            ans = cell_bfs(chunk, stride, s, e, cap=2048)
        if ans is not None:
            return ans
    if (cells >= 12000 and density <= 0.42 and manh >= 32
            and sr != er and sc != ec):
        if monotone(chunk, cols, sr, sc, er, ec):
            return manh
    if cells < 20000 or density >= 0.34:
        if de < ds:
            return cell_bfs(chunk, stride, e, s)
        return cell_bfs(chunk, stride, s, e)
    ans = bit_bfs(chunk, stride, s, e, cells - walls)
    if ans is None:
        if de < ds:
            return cell_bfs(chunk, stride, e, s)
        return cell_bfs(chunk, stride, s, e)
    return ans


def main():
    indir = os.environ.get('MAKEFUN_INPUT_DIR', '/input')
    outdir = os.environ.get('MAKEFUN_OUTPUT_DIR', '/output')
    name = None
    for entry in os.listdir(indir):
        if entry.endswith('.in'):
            name = entry
            break
    with open(os.path.join(indir, name), 'rb') as f:
        data = f.read()
    answers = []
    for chunk in data.split(b'\n\n'):
        if not chunk:
            continue
        if not chunk.endswith(b'\n'):
            chunk += b'\n'
        answers.append(str(solve(chunk)))
    os.makedirs(outdir, exist_ok=True)
    with open(os.path.join(outdir, name[:-3] + '.out'), 'w') as f:
        f.write('\n'.join(answers) + '\n')


if __name__ == '__main__':
    main()
