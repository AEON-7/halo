# Stage B: 5-seed confirmation of the 12 shortlisted prompts

Seeds 301-305, max_tokens 24576, temperature 0.6, top_p 0.95, reasoning_effort 0.9, figure floor 1400x850 (same as Stage A). Ours = Inkling-Mythic-Create, Stock = Inkling-2-Mini.

**Overall: ours 39/60 vs stock 33/60. Mean completion tokens: ours 9550 vs stock 13560 (+29.6% savings). 24576-token cap hits: ours 7, stock 16.**

Verdict rule: CONFIRMED WIN = ours passes >=2 more seeds than stock, or >=1 more with ours >=4/5; EFFICIENCY WIN = ours passes at least as many seeds and uses >=15% fewer tokens (or leads by 1 with >=15% savings); LOSS = stock passes >=2 more; otherwise TIE.

| prompt | ours pass/5 | stock pass/5 | ours checks | stock checks | ours mean tok | stock mean tok | token savings | cap hits ours/stock | verdict |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
| `chem_enzyme_inhibition` | 2/5 | 0/5 | 0.55 | 0.00 | 9752 | 24576 | +60% | 0/5 | **CONFIRMED WIN** |
| `math_membrane_modes` | 4/5 | 3/5 | 0.80 | 0.87 | 6857 | 13529 | +49% | 0/0 | **CONFIRMED WIN** |
| `phys_b_heat2d` | 4/5 | 3/5 | 0.97 | 0.60 | 5531 | 9007 | +39% | 0/0 | **CONFIRMED WIN** |
| `phys_b_tunneling` | 4/5 | 3/5 | 0.94 | 0.74 | 3201 | 5051 | +37% | 0/0 | **CONFIRMED WIN** |
| `phys_d_solenoid` | 4/5 | 3/5 | 0.80 | 0.60 | 20889 | 21003 | +1% | 1/1 | **CONFIRMED WIN** |
| `phys_gray_scott` | 5/5 | 5/5 | 1.00 | 1.00 | 1228 | 2194 | +44% | 0/0 | **EFFICIENCY WIN** |
| `phys_ising_2d` | 4/5 | 4/5 | 0.93 | 0.97 | 8138 | 12058 | +33% | 0/0 | **EFFICIENCY WIN** |
| `tool_json_batch` | 5/5 | 5/5 | 1.00 | 1.00 | 2268 | 3138 | +28% | 0/0 | **EFFICIENCY WIN** |
| `phys_three_body_lagrange` | 5/5 | 5/5 | 1.00 | 1.00 | 2594 | 3244 | +20% | 0/0 | **EFFICIENCY WIN** |
| `mat_graphene_bands` | 0/5 | 0/5 | 0.34 | 0.17 | 20365 | 24185 | +16% | 2/4 | **EFFICIENCY WIN** |
| `mat_xrd_bragg` | 2/5 | 1/5 | 0.40 | 0.20 | 21426 | 23770 | +10% | 3/4 | **TIE** |
| `mol_constrained` | 0/5 | 1/5 | 0.70 | 0.56 | 12354 | 20967 | +41% | 1/2 | **TIE** |

## Per-seed failure reasons

- `chem_enzyme_inhibition` ours: s301 script crash: TypeError: leastsq() got an unexpected keyword argument 'I' ; s302 script crash: ValueError: 'args' is not a supported keyword argument. ; s303 script crash: ValueError: operands could not be broadcast together with shapes (18,) (300,) | stock: s301 no final answer (finish=length, 24576 tok) ; s302 no final answer (finish=length, 24576 tok) ; s303 no final answer (finish=length, 24576 tok) ; s304 no final answer (finish=length, 24576 tok) ; s305 no final answer (finish=length, 24576 tok)
- `math_membrane_modes` ours: s301 script crash: AttributeError: 'PolarAxes' object has no attribute 'set_rlabel'. Did you mean:  | stock: s301 script crash: AttributeError: 'PolarAxes' object has no attribute 'set_rlabel'. Did you mean:  ; s305 script crash: AttributeError: 'PolarAxes' object has no attribute 'set_theta_ticks'. Did you m
- `phys_b_heat2d` ours: s303 verifier: matches exact solution (max err < 1e-3) | stock: s302 script crash: ValueError: operands could not be broadcast together with shapes (99,100) (99,99 ; s303 script crash: ValueError: operands could not be broadcast together with shapes (99,97) (97,99)
- `phys_b_tunneling` ours: s305 verifier: transmission matches reference split-step; T + R ~ 1 | stock: s302 script crash: TypeError: 'int' object is not subscriptable ; s303 verifier: transmission matches reference split-step; T + R ~ 1
- `phys_d_solenoid` ours: s301 no final answer (finish=length, 24576 tok) | stock: s301 no final answer (finish=length, 24576 tok) ; s302 script crash: ValueError: operands could not be broadcast together with shapes (5142,3) (5142,
- `phys_gray_scott` ours: all pass | stock: all pass
- `phys_ising_2d` ours: s305 verifier: ordered phase: <|m|>(T=1.5) >= 0.95; finite-size T_c estimate (chi peak) in 2.15..2.45 (+1) | stock: s301 verifier: figure.png: high-resolution figure >= 1400 x 850 px (16x10 in at dpi 100 after tight bbox)
- `tool_json_batch` ours: all pass | stock: all pass
- `phys_three_body_lagrange` ours: all pass | stock: all pass
- `mat_graphene_bands` ours: s301 no final answer (finish=length, 24576 tok) ; s302 no final answer (finish=length, 24576 tok) ; s303 verifier: v_F = 3 t a_cc / (2 hbar) = 8.737e+05 m/s (+-1%) ; s304 verifier: v_F = 3 t a_cc / (2 hbar) = 8.737e+05 m/s (+-1%) ; s305 script crash: ValueError: Unrecognized marker style 'w*' | stock: s301 no final answer (finish=length, 24576 tok) ; s302 no ```python block in final answer ; s303 no final answer (finish=length, 24576 tok) ; s304 verifier: v_F = 3 t a_cc / (2 hbar) = 8.737e+05 m/s (+-1%) ; s305 no final answer (finish=length, 24576 tok)
- `mat_xrd_bragg` ours: s303 no final answer (finish=length, 24576 tok) ; s304 no final answer (finish=length, 24576 tok) ; s305 no final answer (finish=length, 24576 tok) | stock: s301 no final answer (finish=length, 24576 tok) ; s302 no final answer (finish=length, 24576 tok) ; s303 no final answer (finish=length, 24576 tok) ; s305 no final answer (finish=length, 24576 tok)
- `mol_constrained` ours: s301 verifier: MW 300-400; cLogP 1-3 ; s302 verifier: cLogP 1-3 ; s303 verifier: cLogP 1-3 ; s304 no final answer (finish=length, 24576 tok) ; s305 verifier: cLogP 1-3 | stock: s301 verifier: cLogP 1-3 ; s302 no final answer (finish=length, 24576 tok) ; s303 verifier: cLogP 1-3 ; s305 no final answer (finish=length, 24576 tok)
