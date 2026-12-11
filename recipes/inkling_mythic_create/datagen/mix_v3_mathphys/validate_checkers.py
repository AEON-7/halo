import sys, os, random, tempfile, time, numpy as np
sys.path.insert(0, '/workspace/halo/mix_v3_mathphys/gen')
import simspecs, refsol
keys = sys.argv[1:] or [k for k in simspecs.SPECS if k not in ('sph', 'granular')]
for key in keys:
    rng = random.Random(7)
    task = simspecs.SPECS[key]['build'](rng); p = task['params']
    t0 = time.time()
    try:
        out = refsol.ref(key, p)
    except Exception as e:
        print(f'{key:10s} REF-ERROR {type(e).__name__}: {e}'); continue
    if out is None:
        print(f'{key:10s} (no ref)'); continue
    with tempfile.TemporaryDirectory() as td:
        fp = os.path.join(td, 'sim_log.npz'); np.savez(fp, **out)
        ok, det = simspecs.run_check(key, fp, p)
    print(f'{key:10s} {"PASS" if ok else "FAIL"} ({time.time()-t0:.1f}s) {det}', flush=True)
