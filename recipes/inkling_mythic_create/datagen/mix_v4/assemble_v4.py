#!/usr/bin/env python3
"""Assemble mix_v3_mathphys deliverables from the attempt logs (safe to re-run any time -> incremental batches).
Re-verifies every row from its stored response with the FINAL verifiers, cleans, decontaminates, and writes:
  final/sft_{math_v,phys_v,phys_sim_v}.jsonl (+ meta_*.jsonl), final/sft_all.jsonl, final/meta_all.jsonl
  final/smpo_pairs.jsonl   final/grpo_prompts.jsonl   eval_holdout/*_holdout.jsonl   final/BUILD_REPORT.json"""
import os, sys, json, re, hashlib, random, collections, importlib.util, time
ROOT = '/workspace/halo/mix_v3_mathphys'; sys.path.insert(0, ROOT + '/gen')
from answer_check import last_boxed, strict_equal
import simspecs
spec = importlib.util.spec_from_file_location('rp', f'{ROOT}/gen/run_phys.py'); RP = importlib.util.module_from_spec(spec)
_argv = sys.argv; sys.argv = sys.argv[:1]; spec.loader.exec_module(RP); sys.argv = _argv
import sympy as sp
F = '/workspace/halo/mix_v4/v3_short'; EH = '/workspace/halo/mix_v4/eval_holdout_v3'; os.makedirs(F, exist_ok=True); os.makedirs(EH, exist_ok=True)
GEN_LIC = {'deepseek': 'MIT (generator weights)', 'xiaomi': 'MIT (generator weights)', 'qwen': 'Apache-2.0 (generator weights)'}
def lic(m): return next((v for k, v in GEN_LIC.items() if m.startswith(k)), 'UNKNOWN')
def jl(p): return [json.loads(l) for l in open(p)] if os.path.exists(p) else []
def h(s): return hashlib.sha1(s.encode()).hexdigest()[:10]
RAMBLE = re.compile(r'\b(wait|hmm+|actually,? let me|let me re-?(check|think|do|compute)|i made an error|on second thought)\b', re.I)
LEAK = re.compile(r'(previous (attempt|version|script)|earlier (attempt|version)|the (automatic |physics )?check (failed|reported)|'
                  r'corrected (version|script|answer)|i (have |\'ve )?fixed|fix(ed)? the (bug|issue|error)|you ran|your feedback|as noted in the feedback)', re.I)
BANNED = ('openai', 'gpt', 'anthropic', 'claude', 'google', 'gemini', 'gemma', 'x-ai', 'grok', 'meta-llama', 'llama')
tok = None
def ntok(s):
    global tok
    if tok is None:
        from tokenizers import Tokenizer; tok = Tokenizer.from_file('/workspace/halo/audit/tok/tokenizer.json')
    return len(tok.encode(s).ids)
CONSTRAINT_LINES = ["Constraints: headless, numpy/scipy only, must finish within {tl} s on one CPU core.",
                    "It has to run without a display using only numpy and scipy, in under {tl} seconds on a single core.",
                    "Only numpy and scipy are available; no plotting. Runtime budget: {tl} s, one core.",
                    "Keep it headless (numpy + scipy, no plots) and under {tl} s of single-core runtime."]
rep = dict(generated_at=time.ctime(), families={}, decon={}, holdout={}, smpo={}, grpo={})

# ---------------- MATH_V ----------------
def math_rows(split):
    out, pairs, grpo, stats = [], [], [], collections.Counter()
    for r in jl(f'{ROOT}/data/math/attempts_{split}.jsonl'):
        if 'solutions' not in r: stats['error'] += 1; continue
        stats['tasks'] += 1
        sols = r['solutions']
        for s in sols: s['ok2'] = s['boxed'] is not None and strict_equal(r['gold'], s['boxed'])
        good = [s for s in sols if s['ok2'] and not RAMBLE.search(s['response']) and len(s['response']) < 4000]
        bad = [s for s in sols if not s['ok2'] and s['boxed'] is not None]
        assert not any(b in s['model'].lower() for s in sols for b in BANNED)
        both = all(s['ok2'] for s in sols)
        stats['both_agree_gold'] += both
        gold_tex = sp.latex(sp.sympify(r['gold']))
        base = dict(id=f"mathv-{split}-{h(r['question'])}", gen_id=r['gen_id'], topic=r['topic'], question=r['question'], gold=r['gold'], gold_latex=gold_tex)
        if both and good:
            ch = min(good, key=lambda s: len(s['response']))
            out.append(dict(base, answer=ch['response'].strip(), model=ch['model']))
        if good and bad:
            pairs.append(dict(id=f"smpo-mathv-{h(r['question'])}", kind='math_v', sub=r['gen_id'], src_id=base['id'],
                              prompt=[{'role': 'user', 'content': r['question']}],
                              chosen=[{'role': 'assistant', 'content': good[0]['response'].strip()}],
                              rejected=[{'role': 'assistant', 'content': bad[0]['response'].strip()}],
                              reasoning_effort='none', chosen_model=good[0]['model'], rejected_model=bad[0]['model']))
        grpo.append(dict(id=f"grpo-{base['id']}", family='math_v', prompt=[{'role': 'user', 'content': r['question']}],
                         answer=r['gold'], answer_latex=gold_tex, gen_id=r['gen_id'], solver_agree=sum(s['ok2'] for s in sols),
                         reasoning_effort='none'))
    return out, pairs, grpo, stats

# ---------------- PHYS_V ----------------
def phys_ok(r, s):
    if r.get('mc'): return RP.mc_ok(s['boxed'], r['letter'], r['gold'], r['unit'], r['tol'])
    v = RP.parse_q(s['boxed'], r['unit']); return v is not None and abs(v - r['gold']) <= r['tol'] * abs(r['gold']) + 1e-15
def phys_rows(split):
    out, pairs, grpo, stats = [], [], [], collections.Counter()
    for r in jl(f'{ROOT}/data/phys/attempts_{split}.jsonl'):
        if 'solutions' not in r: stats['error'] += 1; continue
        stats['tasks'] += 1
        sols = r['solutions']
        for s in sols: s['ok2'] = phys_ok(r, s)
        good = [s for s in sols if s['ok2'] and not RAMBLE.search(s['response']) and len(s['response']) < 3500]
        bad = [s for s in sols if not s['ok2'] and s['boxed'] is not None]
        both = all(s['ok2'] for s in sols); stats['both_agree_gold'] += both
        base = dict(id=f"physv-{split}-{h(r['question'])}", fid=r['fid'], area=r['area'], question=r['question'], gold=r['gold'],
                    unit=r['unit'], tol=r['tol'], mc=bool(r.get('mc')), letter=r.get('letter'))
        if both and good:
            ch = min(good, key=lambda s: len(s['response']))
            out.append(dict(base, answer=ch['response'].strip(), model=ch['model']))
        if good and bad:
            pairs.append(dict(id=f"smpo-physv-{h(r['question'])}", kind='phys_v', sub=r['fid'], src_id=base['id'],
                              prompt=[{'role': 'user', 'content': r['question']}],
                              chosen=[{'role': 'assistant', 'content': good[0]['response'].strip()}],
                              rejected=[{'role': 'assistant', 'content': bad[0]['response'].strip()}],
                              reasoning_effort='none', chosen_model=good[0]['model'], rejected_model=bad[0]['model']))
        grpo.append(dict(id=f"grpo-{base['id']}", family='phys_v', prompt=[{'role': 'user', 'content': r['question']}],
                         gold=r['gold'], unit=r['unit'], tol=r['tol'], mc=bool(r.get('mc')), letter=r.get('letter'),
                         fid=r['fid'], solver_agree=sum(s['ok2'] for s in sols), reasoning_effort='none'))
    return out, pairs, grpo, stats

# ---------------- PHYS_SIM_V ----------------
FENCE = re.compile(r"```(?:python|py)?\s*\n(.*?)```", re.S)
def sim_user(r):
    rng = random.Random(r['task_id'])
    tl = int(simspecs.SPECS[r['key']]['tlimit'] * 0.6)
    return r['prompt'] + '\n' + rng.choice(CONSTRAINT_LINES).format(tl=tl)
def sim_rows():
    by = collections.defaultdict(list)
    for r in jl(f'{ROOT}/data/sim/attempts_train.jsonl'):
        if 'response' in r: by[r['task_id']].append(r)
    out, pairs, grpo, stats = [], [], [], collections.Counter()
    for tid, atts in by.items():
        atts.sort(key=lambda a: a['attempt'])
        if not any(a.get('final') for a in atts): continue
        stats['tasks'] += 1
        a0 = atts[0]; user = sim_user(a0)
        passed = [a for a in atts if a.get('ok')]
        fails = [a for a in atts if not a.get('ok') and a.get('cls') in ('physics', 'crash', 'timeout') and FENCE.search(a['response'] or '')]
        stats['pass_first_try'] += bool(a0.get('ok')); stats['pass_any'] += bool(passed)
        for a in atts:
            if not a.get('mined'): stats['cls_' + str(a.get('cls'))] += 1
        clean = None
        if passed:
            p = passed[0]; txt = (p['response'] or '').strip()
            nblocks = len(FENCE.findall(txt))
            if nblocks != 1: stats['drop_multi_or_no_block'] += 1
            elif LEAK.search(txt): stats['drop_feedback_leak'] += 1
            elif len(txt) > 24000: stats['drop_too_long'] += 1
            else: clean = txt
        base_id = f"psimv-{h(user)}"
        if clean:
            out.append(dict(id=base_id, key=a0['key'], topic=a0['topic'], question=user, answer=clean, model=passed[0]['model'],
                            check=passed[0]['detail'], runtime=passed[0]['runtime'], repaired=passed[0]['attempt'] > 0, params=a0['params']))
            if fails:
                f0 = fails[0]
                pairs.append(dict(id=f"smpo-psimv-{h(user)}", kind='physsim', sub=a0['key'], src_id=base_id,
                                  prompt=[{'role': 'user', 'content': user}],
                                  chosen=[{'role': 'assistant', 'content': clean}],
                                  rejected=[{'role': 'assistant', 'content': f0['response'].strip()}],
                                  rejected_failure=f"{f0['cls']}: {f0['detail'][:200]}", same_model=f0['model'] == passed[0]['model'],
                                  reasoning_effort='none', chosen_model=passed[0]['model'], rejected_model=f0['model']))
        grpo.append(dict(id=f"grpo-{base_id}", family='physsim', key=a0['key'], params=a0['params'],
                         tlimit=simspecs.SPECS[a0['key']]['tlimit'], prompt=[{'role': 'user', 'content': user}],
                         gen_pass=bool(passed), gen_first_try=bool(a0.get('ok')), reasoning_effort='none'))
    return out, pairs, grpo, stats

import physgen
BOILER = [re.escape(physgen.CONST), re.escape('Use standard values of physical constants.'),
          r'Save the log as sim_log\.npz with arrays:[^\n]*', r'Answer with the letter of the correct option in \\boxed\{\}\.'] + \
         [re.escape(c).replace(re.escape('{tl}'), r'\d+') for c in CONSTRAINT_LINES]
def core(t):
    for b in BOILER: t = re.sub(b, ' ', t)
    return re.sub(r'\s+', ' ', t).strip()

def to_sft(r, fam, skill):
    msgs = [{'role': 'user', 'content': r['question'], 'reasoning_content': ''},
            {'role': 'assistant', 'content': r['answer'], 'reasoning_content': ''}]
    row = dict(id=r['id'], messages=msgs, tools=None, reasoning_effort='none')
    nt = ntok(r['question']) + ntok(r['answer']); na = ntok(r['answer'])
    meta = dict(id=r['id'], src='mix_v3_mathphys', family=fam, skill=skill, generator=r['model'], license=lic(r['model']),
                judge_score='verified', n_tokens=str(nt), n_trained=str(na), tier='T0', split='train', reasoning_effort='none',
                verifier={'MATH_V': 'sympy exact + 2-solver agreement', 'PHYS_V': 'pint unit-converted tolerance + 2-solver agreement',
                          'PHYS_SIM_V': 'executed headless + physics checker'}[fam],
                sub=r.get('gen_id') or r.get('fid') or r.get('key'))
    return row, meta

if __name__ == '__main__':
    import decon as D
    M, Mp, Mg, Ms = math_rows('train'); P, Pp, Pg, Ps = phys_rows('train'); S, Sp, Sg, Ss = sim_rows()
    MH, _, _, MHs = math_rows('holdout'); PH, _, _, PHs = phys_rows('holdout')
    SH = jl(f'{EH}/phys_sim_v_holdout.jsonl')
    # ---- holdouts (only items whose question was validated: both solvers matched gold / ref solver passed) ----
    hold = {'math_v': [dict(id=r['id'], family='MATH_V', prompt=r['question'], gold=r['gold'], gold_latex=r['gold_latex'], gen_id=r['gen_id'],
                            topic=r['topic']) for r in MH],
            'phys_v': [dict(id=r['id'], family='PHYS_V', prompt=r['question'], gold=r['gold'], unit=r['unit'], tol=r['tol'], mc=r['mc'],
                            letter=r['letter'], fid=r['fid'], area=r['area']) for r in PH],
            'phys_sim_v': SH}
    dc = D.Decon(extra_holdout_texts=[core(x['prompt']) for v in hold.values() for x in v])
    dc_hold = D.Decon()
    for k, v in hold.items():   # holdouts must be clean vs public benches too
        res = dc_hold.check([core(x['prompt']) for x in v]) if v else []
        keep = [x for x, (drop, why, _) in zip(v, res) if not drop]
        rep['holdout'][k] = dict(n_validated=len(v), n_after_decon=len(keep), dropped=[why for (drop, why, _) in res if drop][:20])
        with open(f'{EH}/{k}_holdout.jsonl', 'w') as f:
            for x in keep: f.write(json.dumps(x) + '\n')
    # ---- train: decon + exact-prompt dedup ----
    seen = set(); fam_rows = {}
    allpairs = []; allgrpo = []
    for fam, skill, rows, pairs, grpo, st in (('MATH_V', 'math', M, Mp, Mg, Ms), ('PHYS_V', 'physics', P, Pp, Pg, Ps),
                                              ('PHYS_SIM_V', 'physics_simulation', S, Sp, Sg, Ss)):
        texts = [core(r['question']) for r in rows]
        res = dc.check(texts) if texts else []
        drops = collections.Counter(); keep = []; bad_ids = set()
        for r, (drop, why, _) in zip(rows, res):
            key = hashlib.md5(r['question'].strip().lower().encode()).hexdigest()
            if drop: drops[why.split(' (')[0]] += 1; bad_ids.add(r['id']); continue
            if key in seen: drops['exact-prompt dup'] += 1; bad_ids.add(r['id']); continue
            seen.add(key); keep.append(r)
        # pairs / grpo prompts get the same decon verdict (same prompts); prompts without SFT rows are checked separately
        ptexts = [core(p['prompt'][0]['content']) for p in pairs] + [core(g['prompt'][0]['content']) for g in grpo]
        pres = dc.check(ptexts) if ptexts else []
        pk = [p for p, (d, _, _) in zip(pairs, pres[:len(pairs)]) if not d]
        gk = [g for g, (d, _, _) in zip(grpo, pres[len(pairs):]) if not d]
        sft_ids = {r['id'] for r in keep}
        for g in gk: g['in_sft'] = g['id'][5:] in sft_ids
        allpairs += pk; allgrpo += gk
        fam_rows[fam] = (keep, skill)
        rep['families'][fam] = dict(gen_stats=dict(st), verified_rows=len(rows), after_decon=len(keep),
                                    pass_rate=round(st.get('both_agree_gold', st.get('pass_any', 0)) / max(1, st['tasks']), 3),
                                    smpo_pairs=len(pk), grpo_prompts=len(gk))
        rep['decon'][fam] = dict(drops)
    rep['families']['PHYS_SIM_V']['pass_rate_first_try'] = round(Ss['pass_first_try'] / max(1, Ss['tasks']), 3)
    rep['families']['PHYS_SIM_V']['pass_rate_with_repair'] = round(Ss['pass_any'] / max(1, Ss['tasks']), 3)
    # ---- write ----
    allsft, allmeta = [], []
    for fam, (rows, skill) in fam_rows.items():
        lo = fam.lower()
        with open(f'{F}/sft_{lo}.jsonl', 'w') as fs, open(f'{F}/meta_{lo}.jsonl', 'w') as fm:
            for r in rows:
                row, meta = to_sft(r, fam, skill)
                fs.write(json.dumps(row) + '\n'); fm.write(json.dumps(meta) + '\n'); allsft.append(row); allmeta.append(meta)
        rep['families'][fam]['sub_counts'] = dict(collections.Counter(r.get('gen_id') or r.get('fid') or r.get('key') for r in rows))
    with open(f'{F}/sft_all.jsonl', 'w') as f:
        for r in allsft: f.write(json.dumps(r) + '\n')
    with open(f'{F}/meta_all.jsonl', 'w') as f:
        for r in allmeta: f.write(json.dumps(r) + '\n')
    with open(f'{F}/smpo_pairs.jsonl', 'w') as f:
        for r in allpairs: f.write(json.dumps(r) + '\n')
    with open(f'{F}/grpo_prompts.jsonl', 'w') as f:
        for r in allgrpo: f.write(json.dumps(r) + '\n')
    rep['totals'] = dict(sft=len(allsft), smpo_pairs=len(allpairs), grpo_prompts=len(allgrpo),
                         sft_tokens=sum(int(m['n_tokens']) for m in allmeta), sft_trained_tokens=sum(int(m['n_trained']) for m in allmeta),
                         smpo_by_kind=dict(collections.Counter(p['kind'] for p in allpairs)),
                         grpo_by_family=dict(collections.Counter(g['family'] for g in allgrpo)))
    sp_ = json.load(open(f'{ROOT}/logs/spend.json')); rep['spend_usd'] = dict(total=sp_['total_usd'], by_tag=sp_.get('by_tag'), by_model={k: v['usd'] for k, v in sp_['by_model'].items()})
    json.dump(rep, open(f'{F}/BUILD_REPORT.json', 'w'), indent=2)
    print(json.dumps({k: rep[k] for k in ('totals', 'decon', 'holdout', 'spend_usd')}, indent=1)[:3000])
    for fam, d in rep['families'].items(): print(fam, {k: v for k, v in d.items() if k != 'sub_counts'})
