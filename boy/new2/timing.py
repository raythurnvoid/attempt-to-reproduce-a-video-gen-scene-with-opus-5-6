"""When the Boy shows which whole pose. Keys: frame -> share of each pose. Between two keys the shares move softly."""
import numpy as np

SHOT3 = {53: dict(up=1.), 57: dict(up=.95), 64: dict(oh=.75), 70: dict(oh=1.), 84: dict(oh=.95)}
SHOT6 = {251: dict(oh=1.), 253: dict(oh=1.), 254: dict(shut=1.), 255: dict(shut=.35, smile=.65), 257: dict(smile=1.), 258: dict(smile=.25, onset=.75), 259: dict(onset=.95, laugh=.05), 260: dict(onset=.6, laugh=.4), 261: dict(onset=.2, laugh=.8),
         262: dict(laugh=.97), 266: dict(laugh=1.), 270: dict(onset=.12, laugh=.88), 276: dict(laugh=1.), 281: dict(onset=.10, laugh=.90), 286: dict(laugh=.98), 292: dict(onset=.12, laugh=.88), 297: dict(laugh=.98), 301: dict(onset=.1, laugh=.9)}
NAMES = ('up', 'oh', 'shut', 'smile', 'onset', 'laugh')


def at(f):
    keys = SHOT3 if f < 85 else SHOT6
    fs = sorted(keys)
    f = min(max(f, fs[0]), fs[-1])
    return {n: float(np.interp(f, fs, [keys[k].get(n, 0.) for k in fs])) for n in NAMES}
