from os import listdir, _exit
from _bisect import bisect_right

_cache = {}


def _packed(fields, fb):
    key = (fields, fb)
    got = _cache.get(key)
    if got is None:
        rep = int.from_bytes((b"\x01" + b"\0" * ((fb >> 3) - 1)) * fields, "little")
        got = (rep, rep << (fb - 1), (1 << (fields * fb)) - 1)
        _cache[key] = got
    return got


def _cap_dp(items, cap, total_v):
    fb = max(16, (total_v.bit_length() + 9) // 8 * 8)
    rep, hi, full = _packed(cap + 1, fb)
    dp = 0
    for w, v in items:
        cand = ((dp + v * rep) << (w * fb)) & full
        mask = ((dp | hi) - cand) & hi
        dp = cand ^ ((dp ^ cand) & (mask - (mask >> (fb - 1))))
    return dp >> (cap * fb)


def _val_dp(items, cap, total_v):
    fb = max(16, ((cap + (1 << 40)).bit_length() + 9) // 8 * 8)
    rep, hi, full = _packed(total_v + 1, fb)
    inf_pack = rep << (fb - 2)
    dp = inf_pack ^ (1 << (fb - 2))
    for w, v in items:
        shift = v * fb
        cand = (((dp + w * rep) << shift) & full) | (inf_pack & ((1 << shift) - 1))
        mask = ((dp | hi) - cand) & hi
        dp = dp ^ ((dp ^ cand) & (mask - (mask >> (fb - 1))))
    raw = dp.to_bytes((total_v + 1) * (fb >> 3), "little")
    step = fb >> 3
    for val in range(total_v, -1, -1):
        off = val * step
        if int.from_bytes(raw[off:off + step], "little") <= cap:
            return val
    return 0


def _mitm(items, cap):
    half = len(items) // 2
    lw = [0]
    lv = [0]
    for w, v in items[:half]:
        lw += [x + w for x in lw]
        lv += [y + v for y in lv]
    rw = [0]
    rv = [0]
    for w, v in items[half:]:
        rw += [x + w for x in rw]
        rv += [y + v for y in rv]
    fw = []
    fv = []
    best = -1
    for w, v in sorted(zip(rw, rv)):
        if v > best and w <= cap:
            fw.append(w)
            fv.append(v)
            best = v
    br = bisect_right
    return max([y + fv[br(fw, cap - x) - 1] for x, y in zip(lw, lv) if x <= cap])


def _bnb(items, cap, limit=40000):
    deco = sorted(((v / w, w, v) for w, v in items), reverse=True)
    ws = [d[1] for d in deco]
    vs = [d[2] for d in deco]
    n = len(ws)
    pref_w = [0] * (n + 1)
    pref_v = [0] * (n + 1)
    for i in range(n):
        pref_w[i + 1] = pref_w[i] + ws[i]
        pref_v[i + 1] = pref_v[i] + vs[i]
    rem = cap
    best = 0
    for w, v in zip(ws, vs):
        if w <= rem:
            rem -= w
            best += v
    stack = [(0, cap, 0)]
    nodes = 0
    br = bisect_right
    while stack:
        i, rem, val = stack.pop()
        nodes += 1
        if nodes > limit:
            return None
        if i == n:
            if val > best:
                best = val
            continue
        j = br(pref_w, pref_w[i] + rem, i + 1) - 1
        bound = val + pref_v[j] - pref_v[i]
        if j < n:
            bound += vs[j] * (rem - (pref_w[j] - pref_w[i])) // ws[j]
        if bound <= best:
            continue
        w = ws[i]
        stack.append((i + 1, rem, val))
        if w <= rem:
            stack.append((i + 1, rem - w, val + vs[i]))
    return best


def _dp_dispatch(items, cap, total_v):
    if cap <= total_v:
        return _cap_dp(items, cap, total_v)
    return _val_dp(items, cap, total_v)


def _core_solve(items, cap):
    deco = sorted(((v / w, w, v) for w, v in items), reverse=True)
    rem = cap
    lb = 0
    break_wv = None
    for ratio, w, v in deco:
        if w <= rem:
            rem -= w
            lb += v
        elif break_wv is None:
            break_wv = (w, v)
    if break_wv is None:
        return lb
    bw, bv = break_wv
    ub = bv * cap
    rs = []
    for ratio, w, v in deco:
        r = v * bw - bv * w
        rs.append(r)
        if r > 0:
            ub += r
    gap = ub - lb * bw
    if gap <= 0:
        return lb
    fixed_v = 0
    fixed_w = 0
    core = []
    core_v = 0
    core_w = 0
    for (ratio, w, v), r in zip(deco, rs):
        if r >= gap:
            fixed_v += v
            fixed_w += w
        elif -r < gap:
            core.append((w, v))
            core_v += v
            core_w += w
    if fixed_w > cap:
        return None
    core_cap = cap - fixed_w
    if core_w <= core_cap:
        return max(lb, fixed_v + core_v)
    if len(core) <= 34:
        got = _bnb(core, core_cap)
        if got is None:
            got = _mitm(core, core_cap)
    else:
        got = _dp_dispatch(core, core_cap, core_v)
    return max(lb, fixed_v + got)


def _solve(items, cap, total_w, total_v):
    if total_w <= cap:
        return total_v
    n = len(items)
    if cap <= 128:
        if n > 512:
            keeps = [0] + [cap // w for w in range(1, cap + 1)]
            groups = [[] for _ in range(cap + 1)]
            thr = [-1] * (cap + 1)
            br = bisect_right
            for w, v in items:
                if v > thr[w]:
                    g = groups[w]
                    g.insert(br(g, v), v)
                    if len(g) > keeps[w]:
                        del g[0]
                    if len(g) == keeps[w]:
                        thr[w] = g[0]
            items = []
            for w in range(1, cap + 1):
                items += [(w, v) for v in groups[w]]
        return _cap_dp(items, cap, total_v)
    if n >= 13:
        got = _core_solve(items, cap)
        if got is not None:
            return got
    if n <= 30 and cap > 4096 and total_v > 4096:
        got = _bnb(items, cap)
        if got is not None:
            return got
        return _mitm(items, cap)
    return _dp_dispatch(items, cap, total_v)


class _Ctx:
    object_hook = None
    object_pairs_hook = None
    parse_int = int
    parse_float = float
    strict = True
    memo = {}

    @staticmethod
    def parse_constant(x):
        return 0


_TABLE = bytes.maketrans(b" \n", b",,")


def _parse(data):
    if len(data) > 100000:
        try:
            from _json import make_scanner
            text = b"[" + data.translate(_TABLE).rstrip(b",") + b"]"
            return make_scanner(_Ctx)(text.decode(), 0)[0]
        except Exception:
            pass
    return list(map(int, data.split()))


def main():
    name = listdir("/input")[0]
    with open("/input/" + name, "rb") as fh:
        nums = _parse(fh.read())
    out = []
    pos = 1
    for _ in range(nums[0]):
        n = nums[pos]
        cap = nums[pos + 1]
        pos += 2
        end = pos + (n << 1)
        ws = nums[pos:end:2]
        vs = nums[pos + 1:end:2]
        pos = end
        if sum(ws) <= cap:
            out.append(str(sum(vs)))
            continue
        items = []
        total_w = 0
        total_v = 0
        for w, v in zip(ws, vs):
            if w <= cap and v:
                items.append((w, v))
                total_w += w
                total_v += v
        if total_w <= cap:
            out.append(str(total_v))
        elif cap <= 128 and len(items) <= 512:
            out.append(str(_cap_dp(items, cap, total_v)))
        else:
            out.append(str(_solve(items, cap, total_w, total_v)))
    with open("/output/" + name[:-3] + ".out", "w") as fh:
        fh.write("\n".join(out) + "\n")


main()
_exit(0)
