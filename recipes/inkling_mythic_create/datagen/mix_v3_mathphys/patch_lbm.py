import re
p='gen/simspecs.py'; s=open(p).read()
old="""    ny = int(rng.choice([41, 51, 61])); nx = int(rng.choice([80, 120]))
    tau = round(rng.uniform(0.6, 1.2), 3); gforce = round(rng.uniform(1e-6, 1e-5), 8)
    steps = int(rng.choice([8000, 12000]))"""
new="""    ny = int(rng.choice([31, 41, 51])); nx = int(rng.choice([60, 80, 120]))
    tau = round(rng.uniform(0.7, 1.2), 3); gforce = round(rng.uniform(1e-6, 1e-5), 8)
    nu = (tau - 0.5) / 3.0; tmode = (ny / math.pi) ** 2 / nu          # slowest viscous mode decay time (steps)
    steps = int(math.ceil(6 * tmode / 1000.0) * 1000)                # >= 6 e-folds -> steady state to < 0.3%"""
assert old in s; s=s.replace(old,new)
old2="""    need(err < 0.08, f'velocity profile deviates {err:.3f} from the analytic Poiseuille parabola')"""
new2=old2+"""
    if 'steps' in p:
        need(0.9 * p['steps'] <= float(t[-1]) <= 1.02 * p['steps'] + 1, f"ran to t={float(t[-1]):.0f}, requested {p['steps']} steps")"""
assert old2 in s; s=s.replace(old2,new2)
for k,v in {'ising':240,'lbm':240,'toomre':180,'nbody':180,'logistic':120,'charged':120}.items():
    s=re.sub(rf"('{k}':\s+dict\(.*?tlimit=)\d+", rf"\g<1>{v}", s)
open(p,'w').write(s)
q='gen/run_sim.py'; t=open(q).read()
old3="""        code = extract_code(txt)
        if not code:"""
new3="""        code = extract_code(txt)
        if not code and mk != 'qwen':
            # reasoning model returned no script: fall back to the coder model, same attempt
            try:
                txt, info = orclient.chat(msgs, model_key='qwen', max_tokens=16000, temperature=0.6)
                code = extract_code(txt)
            except orclient.BudgetExceeded:
                return 'budget'
            except Exception:
                pass
        if not code:"""
assert old3 in t; t=t.replace(old3,new3); open(q,'w').write(t); print('patched')
