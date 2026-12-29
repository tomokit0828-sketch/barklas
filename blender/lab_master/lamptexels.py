"""Lamps keep their own pixels in the baked picture of the light.

The picture is half the size of the others, so at the rim of a lamp's island a pixel can be shared with the
dark part packed next to it, and the bake lets the last one win. Every pixel a lamp touches is written again,
with the colour the same lamp has elsewhere at the same value of `Core`."""
import numpy as np


def clean(obs, uvname, img, lamps, reach=.75):
    """obs: baked objects; lamps: names of glowing materials. Returns {material: (pixels touched, pixels changed)}."""
    N = img.size[0]; px = np.empty(N * N * 4, np.float32); img.pixels.foreach_get(px); px = px.reshape(N, N, 4); hits = {}
    for o in obs:
        me = o.data; at = me.attributes.get("Core")
        if at is None or uvname not in me.uv_layers: continue
        core = np.empty(len(me.vertices), np.float32); at.data.foreach_get("value", core); me.calc_loop_triangles(); T = me.loop_triangles; n = len(T); lo, ve, mi = np.empty(n * 3, np.int32), np.empty(n * 3, np.int32), np.empty(n, np.int32)
        T.foreach_get("loops", lo); T.foreach_get("vertices", ve); T.foreach_get("material_index", mi); uv = np.empty(len(me.loops) * 2, np.float32); me.uv_layers[uvname].data.foreach_get("uv", uv); P = uv.reshape(-1, 2)[lo.reshape(-1, 3)].astype(float) * N; C = core[ve.reshape(-1, 3)]
        for k, m in enumerate(me.materials):
            if m is None or m.name not in lamps: continue
            best = hits.setdefault(m.name, {})
            for t in np.where(mi == k)[0]:
                p = P[t]; a, b = np.floor(p.min(0) - reach).astype(int), np.ceil(p.max(0) + reach).astype(int); X, Y = np.meshgrid(np.arange(a[0], b[0]), np.arange(a[1], b[1])); q = np.stack([X.ravel(), Y.ravel()], 1); c = q + .5
                d = np.full(len(q), 1e9); v = np.zeros(len(q))
                for i in range(3):                         # nearest point on the three edges
                    e = p[(i + 1) % 3] - p[i]; s = np.clip(((c - p[i]) @ e) / max(e @ e, 1e-12), 0, 1); r = np.hypot(*(c - p[i] - s[:, None] * e).T); w = r < d; d[w] = r[w]; v[w] = (C[t, i] + s * (C[t, (i + 1) % 3] - C[t, i]))[w]
                e1, e2 = p[1] - p[0], p[2] - p[0]; D = e1[0] * e2[1] - e1[1] * e2[0]
                if abs(D) > 1e-9:
                    g = c - p[0]; u1, u2 = (g[:, 0] * e2[1] - g[:, 1] * e2[0]) / D, (e1[0] * g[:, 1] - e1[1] * g[:, 0]) / D; w = (u1 >= 0) & (u2 >= 0) & (u1 + u2 <= 1); d[w] = 0; v[w] = (C[t, 0] * (1 - u1 - u2) + C[t, 1] * u1 + C[t, 2] * u2)[w]
                for j in np.where(d < reach)[0]:
                    x, y = q[j] % N
                    if (x, y) not in best or d[j] < best[x, y][0]: best[x, y] = (d[j], v[j])
    out = {}
    for name, best in hits.items():
        if not best: continue
        xy = np.array(list(best)); dv = np.array(list(best.values())); col = px[xy[:, 1], xy[:, 0], :3]; bins = np.clip((dv[:, 1] * 24).round().astype(int), 0, 24); inside = dv[:, 0] == 0
        have = [b for b in range(25) if ((bins == b) & inside).sum() >= 3]
        if not have: have = [b for b in range(25) if (bins == b).any()]; inside[:] = True
        lut = np.array([np.median(col[(bins == b) & inside], 0) for b in have]); new = np.stack([np.interp(dv[:, 1] * 24, have, lut[:, c]) for c in range(3)], 1)
        ch = np.abs(new - col).max(1) > .12; px[xy[ch, 1], xy[ch, 0], :3] = new[ch]; out[name] = (len(xy), int(ch.sum()))
    img.pixels.foreach_set(px.ravel()); img.update(); return out
