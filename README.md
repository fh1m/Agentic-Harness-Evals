# Agentic Harness · Evidence checks

Two small Python tools from my coding-agent workflow. One finds the exact lines behind a claim. The other checks whether a robot trajectory meets the limits the operator chose.

![Position error on three synthetic samples. RMSE passes, peak error fails.](trace.svg)

The last estimate misses its target by 50 cm. The first two are exact, so the root mean square error is just under 29 cm. A system that checked only the 30 cm RMSE limit would accept the run.

## Try the failure first

Run from the repository root with Python 3.11+ on Linux. Both checks run offline with the standard library.

```sh
python3 harness.py robot-evidence examples/trace.csv --frame odom \
  --max-gap-ns 50000000 --max-rmse-m 0.30 --max-error-m 0.40
```

Expect exit code **1** and a single failure, `max-error`. Change the peak limit to `0.50` and the same input passes with exit code **0**. Keep the input digest when comparing results. The trace is synthetic, and the example limits are for this fixture only.

[The scorer](robot_evidence.py) checks frame IDs, monotonic time, finite coordinates, sample count, span, gaps and 3D error. It assumes the reference and estimate are already aligned. A pass says nothing about how a reference was obtained or whether a robot is safe to operate.

## Find the observation

```sh
python3 harness.py cite examples/run.md --term observed --term drift
python3 -m unittest discover -s tests -v
```

The match is line 3. An agent can cite the file, line and SHA-256 digest, then inspect the surrounding text. A planned check on line 2 also mentions drift.

[The retrieval fixture](tests/test_retrieval.py) puts three observations among 18 plans. Each plan repeats the topic, and each mentions an unrelated observation on another line. Requiring both terms on one line finds all three targets without returning a plan. This deliberately small test measures literal matching. Paraphrases need a different search method, and a line containing both terms can still be wrong.

## Scope

This public edition contains the [literal search](evidence.py), [position scorer](robot_evidence.py), the relevant [path check](work.py), a standalone command line and reproducible tests. The full harness coordinates work across OMP, Claude Code and Codex. These examples need no agent session, account or robot. They evaluate local artifacts independently of what an agent reports.

[Muhammad Fahim Faisal](https://fh1m.me/) · [Mongla](https://github.com/fh1m/mongla_ws) · [Durbin](https://github.com/fh1m/durbin)


## Licence

[MIT](LICENSE). Use it, change it, and keep my name on it.
