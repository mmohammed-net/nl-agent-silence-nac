# Silence Is Not Non-Compliance: Endpoint-Agent Silence in Network Access Control

Simulation code, results, and figure for the IEEE Networking Letters manuscript
"Silence Is Not Non-Compliance: Endpoint-Agent Silence in Network Access Control"
(Muzzamil Mohammed, Independent Researcher).

When an endpoint posture agent falls silent, silence alone does not establish
non-compliance. This synthetic model compares immediate quarantine, time-to-live
(TTL) trust, and graduated restriction (a degraded tier, optionally with a
watchdog and corroboration checks) per silence episode.

## Contents

- `simulate_agent_silence.py` — simulation: ablation, false-flag (f) sweep and
  crossover, paired sensitivity (f×s, ρ×grace), partition-blind corroboration,
  and crash-only analytic validation.
- `results_agent_silence.json` — recorded output (means with 95% interval
  half-widths) used in the manuscript.
- `fig-agent-silence.pdf` / `fig-agent-silence.png` — manuscript figure.

The manuscript itself is not included in this repository.

## Reproduce

Requires Python 3 with NumPy.

```bash
python3 simulate_agent_silence.py
```

This regenerates `results_agent_silence.json` and prints a summary.

Protocol: 40 replicates of 8,000 synthetic silence episodes; replicate `r`
uses seed `42 + 1000*r` (r = 0..39). Episode mix: crash (45%, mean 6 h),
partition (30%, 2 h), blocked heartbeat (15%, 12 h), tamper-kill (10%, 48 h),
each exponential. Compliant at onset with π_c = 0.85 (0.10 for tamper),
drift μ = 0.01/h; grace g = 1 h, corroboration sensitivity s = 0.35,
false-flag rate f = 0.005/check, watchdog detection d_t = 0.80 (fires at
t = 1 h on tamper episodes still silent), residual-risk weight ρ = 0.15.
First corroboration check at t = 2 h, then hourly. These are assumed
operating points, swept in the code — not measurements from a testbed.

## Headline ablation (per silence episode)

| Policy | False quarantine | Unsafe-equivalent h | Degraded h |
|---|---:|---:|---:|
| TTL 24 h | 2.35% | 2.70 | 0 |
| Degraded only | 0% | 1.03 | 9.09 |
| Degraded + watchdog | 0.76% | 0.49 | 5.29 |
| Degraded + corroboration | 1.63% | 0.29 | 4.04 |
| Degraded + watchdog + corroboration | 2.28% | 0.26 | 3.63 |

The degraded tier supplies about two-thirds of the full policy's
unsafe-equivalent exposure reduction versus TTL 24 h at ρ = 0.15.
Above ≈0.52% corroboration false flags per check, the full policy's
false-quarantine rate exceeds TTL 24 h, favoring degraded-plus-watchdog
without corroboration when degraded hours are acceptable.
