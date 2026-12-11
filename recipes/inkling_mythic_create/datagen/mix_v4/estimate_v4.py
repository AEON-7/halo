#!/usr/bin/env python3
"""H200 time/cost estimate for mix_v4 (pure arithmetic, no Modal calls). Token counts from /workspace/halo/mix_v4/final_v4/BUILD_V4.json.
MEASURED (this project's H200 runs): P1 8192 x ga16 @ 47.7 s/step (fill .95 -> ~2,610 tok/s), peak 84.2 GB; P2 16384 x ga8 @ 41 s/step
(fill .90 -> ~2,880 tok/s), peak 119.2 GB / 126 reserved; SMPO ~2.0 s/pair; GRPO gen 80 prompts x K8 in 224 s; ogrpo ~1.1 s/group.
ASSUMED (not measured; the 32k smoke measures them): 32k with activation_offloading 2,100 tok/s expected / 1,400 worst; 24k 2,400 / 1,700."""
import json, os, math
B = json.load(open(os.environ.get('BUILD', '/workspace/halo/mix_v4/final_v4/BUILD_V4.json')))
H200 = 6.39; H200_192G = H200 + 64 * 0.00000222 * 3600          # +64 GiB host RAM for offloaded activations
CPU32 = 32 * 0.047 + 64 * 0.008
T = B['tokens']
def sft(tokens, L, fill, ga, tps, tps_worst, eval_every, eval_s, fixed_h=0.12):
    packed = math.ceil(tokens / (L * fill)); steps = math.ceil(packed / ga)
    ev = math.ceil(steps / eval_every) * eval_s / 3600
    return dict(tokens=tokens, packed_rows=packed, steps=steps, expected_h=round((tokens / tps / 3600 + ev + fixed_h) * 1.10, 2),
                worst_h=round((tokens / tps_worst / 3600 + ev + fixed_h) * 1.25, 2))
S = {}
S['P1_8k'] = sft(T['phase1'], 8192, 0.95, 16, 2610, 2350, 100, 120)
S['P2_16k'] = sft(T['phase2'], 16384, 0.90, 8, 2880, 2500, 50, 120)
S['P3_32k'] = sft(T['phase3_32k'], 32768, 0.85, 4, 2100, 1400, 25, 150)
S['P3_24k_fallback'] = sft(T['phase3_24k'], 24576, 0.85, 4, 2400, 1700, 25, 150)
S['TOPUP16'] = sft(T['topup16'], 16384, 0.90, 8, 2880, 2500, 50, 120)
S['TOPUP32'] = dict(S['P3_32k'])
S['SMOKE32'] = dict(expected_h=0.45, worst_h=0.75)
for k, v in S.items():
    r = H200_192G if k in ('P3_32k', 'P3_24k_fallback', 'TOPUP32', 'SMOKE32') else H200
    v['expected_$'] = round(v['expected_h'] * r, 2); v['worst_$'] = round(v['worst_h'] * r, 2)
# ---- post-SFT ----
n_pairs = B['counts']['pairs_train_v4.jsonl']; g = B['grpo_v3_prompts']; n_v2 = B['counts']['prompts_train_v4.jsonl'] - sum(g.values())
PROJ = dict(math_v=int(os.environ.get('PROJ_MATH', 270)), phys_v=int(os.environ.get('PROJ_PHYS', 105)), physsim=int(os.environ.get('PROJ_SIM', 590)))
def post(nsim, nother, sim_factor):
    A = dict(expected_h=round(0.2 + n_pairs * 2.0 / 3600, 2), worst_h=round(0.35 + n_pairs * 3.5 / 3600, 2))
    per = 224 / 80 / 2                                                   # s per prompt (v2 mix, expected)
    B1 = dict(expected_h=round(0.2 + ((n_v2 + nother) * per + nsim * per * sim_factor) * 1.05 / 3600, 2),
              worst_h=round(0.3 + ((n_v2 + nother) * per * 2 + nsim * per * sim_factor * 2) * 1.05 / 3600, 2))
    B2 = dict(expected_h=round(0.5 + nsim * 8 * 30 / 32 / 3600, 2), worst_h=round(1.0 + nsim * 8 * 60 / 32 / 3600, 2))
    B3 = dict(expected_h=round(0.25 + ((n_v2 + nother) * 1.1 + nsim * 1.1 * sim_factor) / 3600, 2),
              worst_h=round(0.45 + ((n_v2 + nother) * 2.5 + nsim * 2.5 * sim_factor) / 3600, 2))
    out = {'A_smpo': A, 'B1_gen': B1, 'B2_score_cpu32': B2, 'B3_ogrpo': B3}
    for k, v in out.items():
        r = CPU32 if k.startswith('B2') else H200; v['expected_$'] = round(v['expected_h'] * r, 2); v['worst_$'] = round(v['worst_h'] * r, 2)
    out['total'] = {k: round(sum(v[k] for v in out.values()), 2) for k in ('expected_h', 'worst_h', 'expected_$', 'worst_$')}
    return out
PO_now = post(g.get('physsim', 0), g.get('math_v', 0) + g.get('phys_v', 0), 2.0)
PO_proj = post(PROJ['physsim'], PROJ['math_v'] + PROJ['phys_v'], 2.0)
PO_proj_4k = post(PROJ['physsim'], PROJ['math_v'] + PROJ['phys_v'], 1.6)   # counterfactual: sim completions capped at 4096
def tot(keys, post_):
    e = sum(S[k]['expected_$'] for k in keys) + post_['total']['expected_$']; w = sum(S[k]['worst_$'] for k in keys) + post_['total']['worst_$']
    eh = sum(S[k]['expected_h'] for k in keys) + post_['total']['expected_h']; wh = sum(S[k]['worst_h'] for k in keys) + post_['total']['worst_h']
    return {'expected_h': round(eh, 2), 'worst_h': round(wh, 2), 'expected_$': round(e, 2), 'worst_$': round(w, 2)}
rep = dict(rates={'H200_$h': H200, 'H200_192GiB_$h': round(H200_192G, 2), 'CPU32_$h': round(CPU32, 2)}, sft=S,
           post_now=PO_now, post_projected=PO_proj, grpo_8k_sim_cap_delta_vs_4k={k: round(PO_proj['total'][k] - PO_proj_4k['total'][k], 2) for k in PO_proj['total']},
           projected_grpo_v3_prompts=PROJ,
           RUN_A_topup_recommended=dict(stages='SMOKE32 -> TOPUP16 -> TOPUP32 -> SMPO -> GRPO', **tot(['SMOKE32', 'TOPUP16', 'TOPUP32'], PO_proj)),
           RUN_B_full_reproduce=dict(stages='P1 -> P2 -> P3(32k) -> SMPO -> GRPO (judges retrain, from stock)', **tot(['P1_8k', 'P2_16k', 'P3_32k'], PO_proj)),
           memory_32k={'measured_8k_GB': 84.2, 'measured_16k_GB': 119.2, 'linear_fit': '49.3 GB + 4.27 GB per 1k tokens',
                       'no_offload_32k_GB': round(49.3 + 4.27 * 32.768, 0), 'with_activation_offloading_32k_GB': '~120-135 (estimate; logits ~13 GB bf16 + ~26 GB fp32 loss path stay on GPU)',
                       'with_offload_24k_GB': '~100-110', 'H200_GB': 141, 'levers_unavailable': 'Ulysses CP (Inkling refused in model_rules.py), Liger fused-linear-CE (Inkling head excluded)'},
           modal_budget={'spent_so_far_$': 51.32, 'stop_$': 140, 'cap_$': 150})
print(json.dumps(rep, indent=1))
if os.environ.get('WRITE', '1') == '1':
    json.dump(rep, open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'estimate_v4.json'), 'w'), indent=1)
