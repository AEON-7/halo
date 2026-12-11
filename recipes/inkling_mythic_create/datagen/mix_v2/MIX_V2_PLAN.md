# Mix v2 plan: "An Inkling that builds things you can run"

Track: ft-inkling / Inkling-Mythic-Create.
Written Mon 2026-12-07 ~3:30 AM ET. Planning only. Nothing trained, spent, published, or pushed.
Deadline: Sun Dec 13, 11:59 PM PT = Mon Dec 14, 2:59 AM ET.
Decisions driving this: AEON t452u (drop ComfyUI from competition; keep for personal project),
t453u (drop YuE2 the same way; pivot to build-things-you-can-run + AI-for-science molecules).

## 0. What changes from final_v1

| Action | What | Rows (train) | Trained tokens | Publish? |
|---|---|---:|---:|---|
| REMOVE to private set | All ComfyUI (CG_*, CM_*, CD_*, NF_*, MV_*; skills comfyui / comfyui_newfam / comfyui_mv_hybrid) | 11,572 | 13,713,940 | NEVER |
| REMOVE to private set | All YuE2 (YUE2_*; skill yue2) | 1,945 | 1,011,025 | NEVER |
| KEEP | coding, cyber, reasoning, physics, tool_calling, soft_refusal, law_tax, pcb_spice, cad_3dprint, mystical_pd, music_theory | 38,147 | 40,205,895 | yes (HF) |
| ADD | Machine-verified "build" scale-up + molecular AI-for-science families | ~12,000 target | ~13.0M target | yes (HF) |
| TARGET v2 | | ~50,150 | ~53.2M | |

Private set path (do not delete; do not rewrite /home/albert paths):
- gb10-01: `~/halo_data/private_sets/comfy_yue2_v1/` (+ SHA256SUMS, MIX_MANIFEST_private.json)
- box copy: `/workspace/halo/private_sets/comfy_yue2_v1/`
Move = copy rows by skill/family filter from final_v1 meta + train shards, then rebuild competition mix without them. Personal-project only.

Theme for the competition entry and writeup:
> An Inkling that builds things you can run — code, CAD, circuits, physics sims, and molecular systems — and does not loop.

Every NEW row's assistant output must pass a machine verifier. Soft extras (law, mystical, music theory, soft-refusal, cyber) stay as-is from keep set.

## 1. Mix v2 target table

### 1.1 Kept skills (from final_v1, unchanged rows)

| Skill | Families | Train rows | Trained tok | Role in v2 |
|---|---|---:|---:|---|
| coding | GO JS PYA PYB RS SHELL TS GEN_* | 12,476 | 20,712,317 | Core "builds" — scale further below |
| cyber_defense | CY CYH CYR GEN_CYBER | 5,265 | 6,069,794 | Keep (extra) |
| reasoning | RSN (stock Inkling self-distill, effort high) | 5,098 | 4,519,371 | ~10% of final rows; loop-fix signal |
| physics | PH | 5,287 | 3,320,899 | Core — scale sim-code below |
| tool_calling | TC TCA GEN_TOOLJSON | 2,107 | 1,625,680 | Keep / light scale |
| soft_refusal | SOFT | 1,989 | 1,229,949 | Keep (extra) |
| law_tax | LAW GEN_LAW | 2,275 | 1,080,217 | Keep (extra) |
| pcb_spice | PCBC SPICE | 1,489 | 607,337 | Core — scale |
| cad_3dprint | CAD GEN_SCAD | 1,054 | 604,661 | Core — scale |
| mystical_pd | PD_* | 620 | 345,299 | Keep (extra, small) |
| music_theory | ABC | 487 | 90,371 | Keep (extra, small) |
| **KEEP TOTAL** | | **38,147** | **40,205,895** | |

### 1.2 New families (fill the freed ~25%)

| Family ID | Skill | Target keep rows | Est. trained tok | Generator (whitelist) | Verifier (must pass) | Expected pass rate | Raw to generate |
|---|---|---:|---:|---|---|---:|---:|
| MOL_RDKIT | mol_chem | 2,200 | 1.6M | DeepSeek V4.1 Flash / MiMo flash | RDKit `MolFromSmiles` sanitize; descriptors within tol of recomputed; invalid SMILES correctly rejected | 70% | ~3,150 |
| MOL_CONF | mol_chem | 1,200 | 1.1M | DeepSeek / MiMo | EmbedMolecule succeeds (or documented fail); MMFF/UFF energy finite; energy after opt ≤ energy before | 55% | ~2,200 |
| MOL_RENDER | mol_render | 1,500 | 1.4M | DeepSeek / Qwen3-coder | Script runs headless; writes non-empty PNG/SVG (≥1 KB); optional STL/PDB also valid | 50% | ~3,000 |
| MOL_DOCK | mol_dock | 1,800 | 2.0M | DeepSeek / GLM-5.4 (harder) | meeko prep OK; vina dock finishes; top score finite and < 0; pose centroid inside pocket box | 45% | ~4,000 |
| MOL_MD | mol_md | 900 | 1.1M | DeepSeek / GLM | OpenMM minimize: E_after < E_before, both finite; short MD 100–500 steps no NaN | 50% | ~1,800 |
| MOL_KINETICS | mol_kinetics | 1,400 | 1.0M | DeepSeek / MiMo | scipy/numpy ODE integrates; occupancy → analytic Hill/Langmuir within tol; no negative conc. | 65% | ~2,150 |
| MOL_MIX | mol_mix | 700 | 0.7M | DeepSeek | Multi-ligand / competitive-binding or simple cell model runs; mass balance / bounds hold | 50% | ~1,400 |
| CODE_X | coding | 1,500 | 2.2M | DeepSeek / Qwen3-coder | Extracted code + tests pass in network-none sandbox (exec filter) | 55% | ~2,750 |
| PHYS_SIM | physics | 800 | 1.0M | DeepSeek | Numeric sim runs; conservation / known invariant within tol; optional plot file non-empty | 55% | ~1,450 |
| CAD_X | cad_3dprint | 600 | 0.5M | DeepSeek / Qwen3-coder | CadQuery or OpenSCAD → solid; bbox/volume within spec; watertight STL | 60% | ~1,000 |
| PCB_X | pcb_spice | 400 | 0.4M | DeepSeek | ngspice .op/.tran finishes; measured R/C/gain within tol | 60% | ~670 |
| **ADD TOTAL** | | **~12,000** | **~13.0M** | | | **~55% blended** | **~23,570 raw** |

### 1.3 Final v2 shape (target)

| | Rows | Trained tok | Share of tokens |
|---|---:|---:|---:|
| Keep | 38,147 | 40.2M | 76% |
| New molecular (MOL_*) | 9,700 | 8.9M | 17% |
| New build scale (CODE/PHYS/CAD/PCB) | 3,300 | 4.1M | 8% |
| **final_v2** | **~50,150** | **~53.2M** | 100% |
| Reasoning share of rows | ~5,100 / 50,150 ≈ **10.2%** | (unchanged RSN set) | |

Phase cuts stay the same (phase1 ≤8k, phase2 8k–16k). Expect fewer T2/T3 rows without ComfyUI long graphs → phase2 shorter.

## 2. Molecular task design (AI-for-science)

Frame every prompt as **computational screening / simulation scaffolding**, never clinical advice or dosing.

### 2.1 Inputs the model accepts
- SMILES / SELFIES / InChI
- PDB ID + chain / hetero ID (structures downloaded at verify time from RCSB; public)
- Receptor shortlist for demos and many rows: 5-HT2A (7WC4), D2 (6CM4), GABA-A (6HUJ or similar), mu-opioid (5C1M), NMDA (7EOS or GluN1/2B public entries) — pinned PDB IDs in the data code
- Optional: mixture of 2–3 SMILES + simple assay protocol

### 2.2 Outputs it must write (verified)
1. Valid chemistry code (RDKit) that builds/sanitizes and reports descriptors
2. 3D conformer + export PDB/SDF
3. Visualization code (py3Dmol HTML, VTK offscreen PNG, three.js snippet, or Blender bpy when available) producing a real image
4. Docking script (meeko + AutoDock Vina / smina) into a named receptor pocket
5. Short OpenMM minimize / MD
6. Binding-occupancy / Hill / competitive-binding / simple PK-PD ODE models with plots

### 2.3 License rules for sources (full train set must be published on HF)

| Source | License | Use in published mix |
|---|---|---|
| RCSB PDB structures | wwPDB / public redistribution of coordinates | YES — download by ID at gen/verify time; cite PDB ID in row |
| PubChem compound SMILES | Public domain | YES — prefer as ligand pool |
| ChEMBL | CC BY-SA 3.0 | YELLOW — do NOT dump ChEMBL assay text/tables into rows (SA would taint HF release). OK to use IDs privately to pick ligands, then regenerate answers from PubChem SMILES + our docking scores |
| DrugBank | Restricted / NC-leaning | RED — exclude entirely |
| ZINC20 | Custom; check subset | Prefer PubChem; if used, only permissive slices + attribution |
| Our docking/MD numbers | Generated by us | YES — they are the ground truth the verifier re-checks |
| RDKit / OpenMM / Vina / meeko / CadQuery | BSD / MIT / Apache / LGPL tools | Tools only; not redistributed as weights |

## 3. Tool feasibility (smoked this session on the box)

Box = x86_64 Linux, Python 3.12 venv via `uv` under `/tmp/molsmoke` (throwaway). No sudo. gb10-01 SSH not reachable from the box this turn (ARM64 TBD).

| Tool | Box result | How | Notes for gb10-01 (ARM64) |
|---|---|---|---|
| **rdkit** 2026.9.3 | PASS | `uv pip` | Wheels exist for aarch64; confirm on box |
| **openmm** 8.6.1 + openmmtools | PASS | `uv pip`; CPU platform; alanine-dipeptide min + 500 steps | aarch64 wheels usually OK |
| **vina** 1.2.7 + meeko + gemmi + prody | PASS | Full serotonin → 5-HT2A (7WC4) dock; top score **−7.24 kcal/mol** in ~2 s | vina manylinux often x86_64-only — may need conda-forge or local build on GB10; **run docking verify on box/x86 or Modal CPU** |
| **py3Dmol** | Install OK | Viewer (HTML); not required for headless PNG | Fine anywhere |
| **cadquery** + **vtk** | PASS | Solid export STL/STEP; offscreen VTK PNG of ball-stick molecule **51 KB** | VTK wheels: check aarch64; CadQuery often OK |
| **scipy / numpy** ODE Hill | PASS | Occupancy → analytic Langmuir within 1e-3 | Fine |
| **ngspice** 44.2 | PASS | Extracted `.deb` to local prefix (no sudo); `.op` on RC circuit OK | apt on GB10 if allowed; else verify on box |
| **openscad** | BLOCKED here | Needs many Qt/GL libs | Prefer CadQuery for new CAD_X; OpenSCAD verify on a machine with apt |
| **openbabel** CLI | Partial | Binary extracts; plugin path fussy | RDKit covers SMILES↔PDB; skip obabel dependency |
| **pymol-open-source** | Not installed | apt candidate | Skip; VTK/RDKit enough |
| **blender / bpy** | No | bpy wants cp311/cp313 mismatch with our 3.12 | Skip for training verify; optional demo later |

Recommendation: **primary verify farm = this box (or Modal CPU) for docking/MD/render**; GB10s for model inference eval. Install a persistent venv under `/workspace/halo/verifiers/molvenv` when AEON greenlights (not done this turn — /workspace is 94% full; use `/tmp` or clean space first).

## 4. Eval sets for the one eval command

Must be auto-scored, licensable, stock-vs-trained, finish ~3 h on H200 for 3 seeds × 2 models.

### 4.1 Keep (from prior plan, minus ComfyUI)
- Math: GSM8K test 1,319 + MATH-500 (public)
- Coding: Polyglot-136 + own unit-test set
- Tool JSON: 300 held-out
- CAD: cadqueryeval slice (~300)
- Physics: PHYBench 300
- General (local emphasis; publishable subset for command): IFEval, MMLU-Pro slice

### 4.2 Drop from competition eval command
- ComfyBench / loadable-workflow suite
- YuE2 / music-video checks

### 4.3 Add (new, publishable)
| Eval set | N | Score | License |
|---|---:|---|---|
| `mol_rdkit_holdout` | 200 | % valid SMILES handled + descriptor MAE vs RDKit | Our prompts; PubChem SMILES |
| `mol_dock_holdout` | 80 | % docks that finish with score < 0 and pose-in-box (pinned PDBs) | PDB public; our scripts |
| `mol_kinetics_holdout` | 100 | % ODEs that match analytic / pass bounds | Ours |
| `mol_render_holdout` | 60 | % scripts producing ≥1 KB image | Ours |
| `build_sim_holdout` | 80 | Physics/CAD/PCB exec+invariant checks | Ours |

Publish eval data on HF next to train (or pin public benchmarks + our JSONL). GPQA / SORRY stay local-only (not in the one command).

## 5. Showcase demos (before/after)

1. **Any SMILES → 3D + dock + occupancy**  
   Prompt: given psilocin / serotonin / caffeine SMILES, write RDKit+VTK render, dock into 5-HT2A (7WC4), plot Hill occupancy curve.  
   Pass: PNG exists, vina score < 0, curve matches Langmuir. Stock vs trained side-by-side.
2. **Double pendulum / vortex street / gear pair / phone stand** — keep from prior plan (CPU).
3. **Agent fixes failing tests** — angelX sealed (tool JSON).
4. **ComfyUI + YuE2 music video** — personal project only; not in submission, not on HF.

Story line for writeup: *computational science lab in a 3.4B-active model* — not "runs a studio."

## 6. Generation method, cost, wall time

- **Generators (whitelist only):** `deepseek/deepseek-v4.1-flash` ($0.05/$0.48), `xiaomi/mimo-v2.6-flash` ($0.14/$0.28), `qwen/qwen3-coder` / `qwen3.8-27b`, `z-ai/glm-5.4` for hard dock/MD. Stock Inkling for on-policy reasoning if Spark free. **Never** OpenAI / Anthropic / Google / xAI / Meta-Llama / MiniMax / non-Apache Mistral outputs.
- **Pipeline:** prompt templates → OpenRouter parallel (high concurrency) → parse code fences → run verifier → keep only PASS → judge score ≥4 → decontam vs holdouts → pack into tiers.
- **OpenRouter estimate:** ~23.6k raw gens × ~900 in / ~1600 out ≈ **~$18** on DeepSeek flash (reject-inclusive). Budget headroom to **$30** if GLM share rises. MIX_PLAN had ~$96 OR left earlier; confirm live balance before launch.
- **Wall time:** 1–1.5 days calendar with heavy parallelism (verify is the bottleneck for docking; farm on box CPU, ~2–4 s/dock). Cad/code/kinetics faster.
- **Training impact:** ~53.2M trained tok vs 54.9M → **~10.5 h H200, ~$67** (was 10.8 h / $69). Expected Modal total still ~**$97** (smoke $6 + train $67 + official $24). Hard stop $140.

## 7. Timeline impact (ET) to Dec 13

Insert before HF upload / H200 smoke:

| When | Step | Gate |
|---|---|---|
| Mon AM | Freeze private comfy_yue2_v1 copy + SHA256SUMS (local) | — |
| Mon | AEON picks molecular scope + licenses (this plan's open decisions) | **NEW gate M1** |
| Mon–Tue | Generate + verify MOL_* and build scale-up on OpenRouter + box | OR spend |
| Tue | Rebuild final_v2, decontam, checksums, reasoning still ~10% | — |
| Tue/Wed | Private HF upload of final_v2 | Gate 2 |
| Wed | H200 smoke then full train (shorter phase2 likely) | Gate 3 |
| Thu | Validation matrix (swap ComfyUI → mol/build evals) | Gate 4 |
| Thu–Fri | Official check; demos; writeup | |
| Sat | Lovable / polish | Gate 9 |
| Sun | Final push | Gate 10 |

Insurance submission Thu Dec 10 is tighter if gen slips — then slip insurance to Fri and keep Sun cutoff. Training itself is slightly cheaper/faster without long ComfyUI rows.

## 8. Open decisions for AEON

1. **Confirm mix v2 direction** (this plan): drop ComfyUI+YuE2 from competition; fill with mol + build-things.
2. **Receptor set** for published rows: OK to use 5-HT2A, D2, GABA-A, mu-opioid, NMDA PDB IDs in the public train set? (computational framing only)
3. **ChEMBL policy:** exclude assay text (recommended) vs publish a SA-licensed slice.
4. **OpenRouter spend** up to ~$30 for mix v2 gen (from OR credits, not Modal).
5. **Verify farm:** approve installing a persistent mol verifier venv (needs ~2–4 GB disk; /workspace currently 94% — free space or use another disk first).
6. **gb10-01 docking:** accept x86 box as verifier source of truth if vina wheels missing on ARM.
7. **Private set location** OK as `~/halo_data/private_sets/comfy_yue2_v1` + box mirror?
8. **Path scrub** still deferred (AEON said hold); personal set keeps `/home/albert` paths.
9. **Dating/intimacy soft-refusal rows** stay (already decided).
10. Whether to still list ComfyUI/YuE2 anywhere in the writeup as "out of scope / personal" or omit entirely.

## 9. Explicit non-actions this turn

- No training, Modal, HF upload, git push, path rewrites, or deletion of ComfyUI/YuE2 rows.
- No private-set move executed yet (waits on decision 7).
- No OpenRouter spend.


## 10. Build status (live)

Updated Mon 2026-12-07 (America/New_York). Staging only — no HF publish, no train, no push.

| Metric | Value |
|---|---|
| Disk freed | 2.35 GiB (then refilled by work; staging lives on /tmp) |
| Verifier venv | `/tmp/halo_verifiers/molvenv` — RDKit/OpenMM/Vina/CadQuery/VTK/ngspice PASS |
| Private set | `/workspace/halo/private_sets/comfy_yue2_v1` (13,517 train + 140 dev; SHA256SUMS) |
| Borrow survey | `BORROW_SOURCES.md` |
| New verified rows | **6557** (54.6% of 12k target) |
| Staging train total | **44704** |
| Reasoning row % | **11.4%** |
| OR spend | **$0.0054** / $30 cap (21 calls) |
| Staging path | `/tmp/halo_mix_v2/staging/final_v2` |

### New family counts (verified)
```
{
  "CODE_X": 5441,
  "MOL_RDKIT": 80,
  "MOL_CONF": 74,
  "MOL_KINETICS": 244,
  "MOL_MIX": 365,
  "MICRO_GROWTH": 114,
  "MOL_RENDER": 74,
  "PHYS_SIM": 34,
  "PCB_X": 12,
  "MOL_MD": 5,
  "CAD_X": 24,
  "MOL_DOCK": 90
}
```

### Still needed to hit ~12k new
- More MOL_DOCK (GABA-A 6HUJ, NMDA 7EOS) and MOL_MD ligand-parameterized
- More PHYS_SIM / CAD_X / PCB_X via OpenRouter (budget remains ~$29.99)
- Optional: Mol-Instructions prompt seeds → regenerate answers
- gb10-01 private mirror when SSH works

## 9. final_v2 READY (2026-12-07 ~6:05 AM ET)

Assembled, gated, phase-split, configs written, eval holdouts + demos drafted. **Not trained / not published.**

### 9.1 Actual mix (not just targets)
| | rows | notes |
|---|---:|---|
| keep (no Comfy/YuE2) | 38,147 | final_v1 filter |
| new verified | 11,745 | gold + Mol-Instr seeds + CODE_X; reasoning 10% of new |
| **train_total** | **49,892** | |
| trained_tokens_est | ~41.8M | |

**New by family:** MOL_RDKIT 3600 · CODE_X 3300 · MICRO 1000 · CAD_X 800 · PCB_X 521 · MOL_MIX 477 · MOL_CONF 468 · PHYS_SIM 467 · MOL_KINETICS 344 · MOL_DOCK 320 · MOL_RENDER 297 · MOL_MD 151

### 9.2 Train estimate
- Phase1: 49,286 rows / **417 steps** / 5.79 h
- Phase2 mix: 606 long + 1500 reg / **69 steps** / 1.15 h
- Total GPU ~**8.72 h**, train ~**$56** (〜$70 if 25% slower); Modal expected with smoke+official ~**$86** (stop $140)

### 9.3 Configs (v1 untouched)
- `cfg_phase1_v2.yaml`, `cfg_h200_smoke_v2.yaml`
- `cfg_phase2_v2.yaml`, `cfg_h200_smoke_p2_v2.yaml`
- Data paths: `/mnt/halo/data/final_v2/` and `final_v2_p2/`

### 9.4 Eval command (new families)
`bash /workspace/halo/mix_v2_build/eval/eval.sh <model_url> <tag> <seed>`  
Holdouts (560): rdkit 200, build_sim 156, kinetics 54, render 50, code_x 50, dock 25, md 25 — prompt-hash deconned vs train.  
Still pair with public GSM8K/MATH/Polyglot/tool-JSON/PHYBench/CAD. ComfyBench dropped.

### 9.5 Demos
`plans/mix_v2/demos/`: SMILES→dock→Hill · Verlet energy · CadQuery phone stand.

### 9.6 AEON decisions to launch
1. Green-light smoke then full H200 train
2. Private HF account + repo name
3. Optional gb10 SSH mirror / optional remaining OR
4. Later: public / push / final_review
