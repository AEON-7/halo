# Eval environment
* Client side (math, tool-JSON, IFEval): python3 stdlib + `lm_eval[ifeval]` for the official IFEval checker. Talks to any OpenAI-compatible endpoint.
* `run_v4.py` (437 fresh domain holdouts) **executes model-written code** (RDKit, OpenMM, AutoDock Vina + Meeko, CadQuery, numpy/scipy, ngspice). These are NOT in the public Halo image.
  Install in the eval sandbox (downloads are allowed there): `pip install numpy scipy rdkit cadquery openmm vina meeko` and `apt-get install ngspice`; set `EVAL_PY` to that python.
  If packages are unavailable the sets still run but the executor-dependent items fail closed, which under-reports both models equally.
* Serve: Halo Inkling-2 vLLM image (`whitehalo setup --with-vllm-inkling2`) or `vllm/vllm-openai:inkling-2-mini`, `--served-model-name Inkling-2-Mini --language-model-only --max-model-len 16384 --no-enable-prefix-caching`.
