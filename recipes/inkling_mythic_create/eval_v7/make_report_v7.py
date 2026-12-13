import json, collections, hashlib
S=json.load(open('summary.json'))
meta=[json.loads(l) for l in open('modal_eval_meta.jsonl')]
cont_s=sum(m['wall_s'] for m in meta if m['type']=='end')
gpu_h=cont_s/3600; gpu=gpu_h*4.54; cpu=cont_s*8*0.0000131; mem=cont_s*96*0.00000222
fin={m: dict(collections.Counter(json.loads(l)['finish'] for l in open(f'raw/eval_v7_{m}_raw.jsonl'))) for m in ('stock','v5_2')}
after=json.load(open('modal_app_list_after.json'))
app=[a for a in after if a['description']=='imc-v5_2-eval-v7-final-b1b5'][0]
st=json.load(open('selftest/selftest_result_r1.json')); wb=json.load(open('selftest/wobble_result.json')); cc=json.load(open('contam_check.json'))
S['run']=dict(modal_app=app['description'], app_id=app['app_id'], created='2026-12-13 08:39:43 EST', stopped='2026-12-13 08:48:23 EST', state=app['state'], after_tasks=app['tasks'],
  local_wall_s=497, containers=8, gpu='H200', container_seconds=cont_s, h200_hours=round(gpu_h,2), est_gpu_usd=round(gpu,2), est_total_usd=round(gpu+cpu+mem,2),
  rows=dict(stock=570,v5_2=570), finish=fin, frozen_manifest_verified=['before_modal','after_modal','before_scoring','after_scoring'],
  selftest=dict(valid_pass=st['valid_pass_rate'], n_valid=st['n_valid'], broken_pass=st['broken_pass_rate'], n_broken=st['n_broken'], wobble_rows=wb['n_rows'], wobble_repeats=2, wobble_mismatches=wb['wobble']),
  contamination_13gram_hits=cc['total_13gram_prompt_hits'], contamination_sets=list(cc['sets']))
json.dump(S,open('summary.json','w'),indent=1)
N=lambda b:S['blocks'][b]; BT=chr(96); q=lambda x: BT+x+BT
def row(name,r):
    a,v=r['stock'],r['v5_2']
    return f"| {name} | {a['pass_pct']:.1f} ± {a['seed_std']:.1f} | {v['pass_pct']:.1f} ± {v['seed_std']:.1f} | **{r['delta_pts']:+.1f}** [{r['delta_ci95'][0]:+.1f}, {r['delta_ci95'][1]:+.1f}] | {r['prompt_wins']}/{r['prompt_losses']}/{r['prompt_ties']} | {a['cap_hits']} → {v['cap_hits']} | {a['mean_tokens']:.0f} → {v['mean_tokens']:.0f} |"
L=['# Eval v7 FINAL — Fresh, Frozen 3-Seed B1–B5 HALO Benchmark (Stock vs v5.2)','',
 '190 brand-new prompts × 3 seeds (2001/2002/2003) = 570 runs per model, zero CadQuery/OCCT dependencies. Stock = '+q('thinkingmachines/Inkling-2-Mini')+' (shard sha 65e60f51…); v5.2 = '+q('AEON-7/Inkling-Mythic-Create')+' @ db35e6f0 / 6af0d616 (shard sha bf3af029…, verified in all 8 containers). Identical vLLM v0.35.0 settings on H200 (max-model-len 20480, T=0.6, top_p=0.95; effort 0.9 / 16k cap for B1, B5; effort 0 / 2k cap for B2–B4). Scoring: frozen deterministic local verifiers (Playwright headless Chrome for HTML/SVG, sqlite3 / sandboxed Python for data, JSON-schema + semantic checks for tools); unit = prompt (mean over 3 seeds), paired bootstrap 10k.','',
 '## Integrity',
 f"- 13-gram contamination vs Data-v4 (phase1-3 + smpo_pairs), GRPO optB_rep8, v5 prompt pool, Track A/B (Eval-v5_2 mythic jobs), discovery_sweep_300 AND eval_v6_b1b6 prompts_220: **{cc['total_13gram_prompt_hits']} / 190** ({q('contam_check.json')}). All boilerplate grader-contract text was rewritten so it shares no 13-gram with v6/discovery.",
 f"- Self-test: valid fixtures {round(st['valid_pass_rate']*st['n_valid'])}/{st['n_valid']} pass, broken fixtures {round(st['broken_pass_rate']*st['n_broken'])}/{st['n_broken']} pass (effort-0 thinking fixtures correctly fail strict and pass lenient). Repeat-consistency: {wb['n_rows']} B1/B5 HTML fixture rows re-scored 2× → **{wb['wobble']} pass/check mismatches**.",
 '- '+q('FROZEN_MANIFEST.json')+' (21 files: prompts, jobs, Modal script, contam check, every scorer/task/vendor/self-test file) written 08:39 EST before Modal; verified OK after Modal, before scoring and after scoring.',
 f"- Modal: one app {q(app['description'])} ({app['app_id']}, 8× H200 containers, 4 shards/model), 08:39:43 → 08:48:23 EST (497 s local wall), {cont_s} container-s ≈ {gpu_h:.2f} H200-h ≈ **${gpu:.2f} GPU, ≈ ${gpu+cpu+mem:.2f} total** (list-price estimate). {q('modal app list --json')} after: state {app['state']}, **tasks \"{app['tasks']}\"**.",
 f"- Finish reasons: Stock stop {fin['stock'].get('stop',0)} / length {fin['stock'].get('length',0)}; v5.2 stop {fin['v5_2'].get('stop',0)} / length {fin['v5_2'].get('length',0)}. 0 errors, 0 missing rows.",'',
 '## Results (pass %, mean ± std across 3 seeds)','',
 '| Block | Stock | v5.2 | Δ pts [95% CI] | W/L/T (prompts) | cap hits (of runs) | mean tokens |','|---|---|---|---|---|---|---|']
for b in ['B1','B2','B3','B4','B5']: L.append(row(f"{b} {N(b)['name']}",N(b)))
L.append(row('**Pooled B1–B5 (190 prompts, 570 runs/model)**',S['pooled_B1_B5']))
L+=['','## effort=0 blocks: obedience and correct-if-thinking-allowed','','| Block | Strict Stock → v5.2 | Obeyed effort=0 | Correct if thinking allowed | Lenient Δ [CI] |','|---|---|---|---|---|']
for b in ['B2','B3','B4']:
    r=N(b);a,v=r['stock'],r['v5_2']
    L.append(f"| {b} {r['name']} | {a['pass_pct']:.1f} → {v['pass_pct']:.1f} | {a['obedience_pct']:.1f}% → {v['obedience_pct']:.1f}% | {a['lenient_pct']:.1f}% → {v['lenient_pct']:.1f}% | {r['lenient_delta_pts']:+.1f} [{r['lenient_delta_ci95'][0]:+.1f}, {r['lenient_delta_ci95'][1]:+.1f}] |")
L+=['','## Findings',
 '- **Every block is a positive win with a CI above zero.** Pooled B1–B5: **21.9% → 75.3% (+53.4 [+47.0, +59.6], 136W / 7L)**.',
 '- **B1 Science dashboards: +11.6 [+2.5, +20.8], 16W/5L.** This is smaller than v6 (+30.8), because Stock did better on this set (66.7%). 36 of Stock’s 40 failed runs hit the 16k cap while thinking; v5.2 hits it 7 times. v5.2 also uses about 33% fewer tokens (8.6k vs 12.9k).',
 '- **B2 Direct SVG: +65.0 strict, and still +40.0 [+28.3, +50.8] if thinking is allowed** (25.0% → 65.0%). This is a real content win, not just obedience.',
 '- **B3 data and B4 tools: the strict wins come from obedience and latency.** With thinking allowed the two models tie (B3 86.7 vs 88.3; B4 97.5 vs 98.3). v5.2 obeys effort=0 on 100% of B3 runs and 72.5% of B4 runs; it uses 5× fewer tokens on B3 (115 vs 611).',
 '- **B5 Playable games: +23.3 [+11.1, +35.6], 17W/2L.** The control checks send real Playwright key and mouse input and read the live game state.','',
 '## Brand-new v5.2-only showcase candidates (v5.2 3/3 seeds, Stock ≤ 1/3)']
for b,lab in [('B1','Science dashboards'),('B5','Playable games (passed real key/mouse control checks)'),('B2','Direct SVG diagrams (Stock 0/3)')]:
    L.append(f"- **{lab}** ({len(S['showcase_candidates'][b])}): "+', '.join(q(c['id'])+f" (Stock {c['stock_pass_of_3']}/3)" for c in S['showcase_candidates'][b]))
L+=['- Next tier: B1 '+q('e29_shaft_torsion')+' and '+q('e31_op_amp')+' (v5.2 2/3, Stock 0/3).','','Artifacts: '+q('results/v5_2/<block>/<id>/s2001/')+' (index.html + shot.png, or out.svg + render.png); seeds s2002/s2003 sit beside it.','',
 'Nothing live was touched: Space, HF repos, the GitHub branch, showcase_v5_2_final, staged_repo, discovery_sweep_300 and eval_v6_b1b6. Nothing was published.']
open('EVAL_V7_FINAL_REPORT.md','w').write('\n'.join(L)+'\n')
print(cont_s, round(gpu_h,2), round(gpu,2), round(gpu+cpu+mem,2))
