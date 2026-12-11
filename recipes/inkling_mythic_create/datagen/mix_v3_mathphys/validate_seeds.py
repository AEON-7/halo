import sys, os, random, tempfile, numpy as np, collections
sys.path.insert(0, '/workspace/halo/mix_v3_mathphys/gen')
import simspecs, refsol
seeds = range(int(sys.argv[1])); keys = sys.argv[2:]
for key in keys:
    res = []
    for sd in seeds:
        p = simspecs.SPECS[key]['build'](random.Random(1000 + sd))['params']
        try:
            out = refsol.ref(key, p)
            with tempfile.TemporaryDirectory() as td:
                fp = os.path.join(td, 'l.npz'); np.savez(fp, **out); ok, det = simspecs.run_check(key, fp, p)
        except Exception as e:
            ok, det = False, f'REF-ERR {type(e).__name__}: {e}'
        res.append((ok, det, p))
    nok = sum(r[0] for r in res)
    print(f'{key:10s} {nok}/{len(res)} pass', flush=True)
    for ok, det, p in res:
        if not ok: print('    FAIL:', det, '| params:', {k: v for k, v in p.items() if not isinstance(v, (list, tuple))}, flush=True)
