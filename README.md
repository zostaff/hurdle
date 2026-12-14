![Hurdle. How much Sharpe survives 144 tries? Synthetic DSR surface and trial ledger.](assets/cover.png)

# hurdle

[![CI](https://github.com/zostaff/hurdle/actions/workflows/ci.yml/badge.svg)](https://github.com/zostaff/hurdle/actions/workflows/ci.yml)
[![PyPI distribution](https://img.shields.io/badge/PyPI-hurdle--quant-7028AD)](https://pypi.org/project/hurdle-quant/)

**Trial ledger + Deflated Sharpe gate for AI quant agents.** The best of 144 synthetic noise strategies has an annual Sharpe of **1.98**. The expected best Sharpe from luck is **1.89**. After deflation the DSR is **0.55**, and the gate returns **COOKED**.

Every backtest spends another trial. Log each idea's daily returns, including failures, and hurdle measures how many ideas went into selecting the winner. It uses that history to estimate the luck hurdle, deflate the observed Sharpe and test how often the in-sample winner finishes in the bottom half out of sample. Agents and CI can act on the exit code. All calculations, files and terminal graphics stay local.

## Run the synthetic experiment

Python 3.10 or later. From a checkout, install the package and optional graphics support:

```sh
python -m pip install -e '.[plots]'
hurdle demo
hurdle telemetry hurdle-demo/best_of_144_noise.csv
```

```text
hurdle 0.1.0 | demo | 3 bundled tapes | 504 bars x 144 trials each | seeded
wrote hurdle-demo/best_of_144_noise.csv
wrote hurdle-demo/pairs_real_edge.csv
wrote hurdle-demo/trend_mild_edge.csv

tape                    SR    SR0    DSR    PBO   verdict
------------------------------------------------------------------
best_of_144_noise     1.98   1.89   0.55   0.57   COOKED
pairs_real_edge       3.41   2.03   0.97   0.09   SURVIVED
trend_mild_edge       2.96   1.98   0.91   0.23   COOKED
```

All three tapes are seeded synthetic daily returns. Each has 504 observations and 144 trials. The noise tape has no planted drift. The other two add a fixed drift to a single seeded column.

![Terminal capture at 102 columns and 47 rows, showing a plasma DSR surface, planning heatmaps, metric bars and the COOKED verdict.](assets/telemetry.png)

The green line marks Gaussian DSR 0.95. The cyan marker reports the empirical audit. The right panels show expected maximum Sharpe, forward Sharpe required for a target t-statistic, and annual spread cost. Use `--png panels.png` to export the four-panel figure. Kitty and iTerm2 can display it inline. Other color terminals use a DSR frontier and half-block heatmaps. `--gfx none` reserves the panel space. The dashboard defaults to a static frame. Use `--animate` for a progressive reveal and `--no-clear` to retain scrollback.

## Put the gate in a research loop

```sh
hurdle log hurdle-demo/best_of_144_noise.csv --tag synthetic-noise
hurdle ledger
hurdle gate hurdle-demo/best_of_144_noise.csv --ledger
```

```text
COOKED  DSR 0.55 < 0.95 | PBO 0.57 > 0.50
```

Gate stdout contains one verdict line. With `--ledger`, stderr reports the ledger count and how many same-length trials entered CSCV. Exit **0** means SURVIVED, **1** means COOKED, and **2** means bad input or usage. The default thresholds are DSR ≥ 0.95 and PBO ≤ 0.50. Both must pass when PBO is available. Ordinary `audit` returns 0 for either verdict. Add `--strict` to enforce the gate.

```sh
hurdle audit hurdle-demo/best_of_144_noise.csv
```

```text
hurdle 0.1.0 | audit | best_of_144_noise.csv | selected trial_021 | T=504 bars | N=144 trials
  observed Sharpe (ann)      1.98  best of 144, in-sample
  SR0 luck hurdle (ann)      1.89  E[max SR | N=144]
  Deflated Sharpe Ratio      0.55  pass line 0.95
  PBO (CSCV, S=16)           0.57  CSCV | COOKED > 0.50
  haircut Sharpe             0.09  SR - SR0, floor 0
  t-stat                     2.80  504 bars
  spread cost drag          3.53%  turnover 0.35 | 2.0 bps
VERDICT  COOKED  DSR 0.55 < 0.95 | PBO 0.57 > 0.50 | edge indistinguishable from luck
```

## Inputs and ledger

Use a header row and one column per trial. Each row is a daily simple return in decimal units. An optional first column named `date` is retained for display; audit JSON includes the first and last dates. Supply at least 60 finite observations in every column. Ragged rows, repeated names and constant series are errors. An empty trial header receives `trial_001` or the prefix from `log --name`. Select a column by name using `--select NAME`. The default `best` selects the highest in-sample Sharpe, breaking ties by input order.

`hurdle log` stores a UTC timestamp, SHA-256 digest, moments, per-period Sharpe, source and tag in `.hurdle/ledger.jsonl`, alongside float64 arrays under `series/`. Identical little-endian float64 bytes count once, including across filenames and tags. A local file lock serializes writers. Repeated imports can safely resume. Keep one ledger per comparable research population. Override its location with `--ledger-dir DIR` or `HURDLE_DIR`.

With `--ledger`, all recorded Sharpes determine N and its empirical variance. CSCV uses every recorded series of the selected length. Align their dates before logging. When PBO is unavailable the gate uses DSR alone and emits a warning. A single observed trial has zero luck hurdle. Analytic planning panels follow the reference convention of using at least two modeled ideas.

## Plan a forward test

```sh
hurdle need --ideas 144 --bars 504 --target-t 3
hurdle cost --turnover 0.35 --half-spread-bps 2.0
```

```text
hurdle need | N=144 ideas | T=504 bars (2.00y) | target t=3.0
  luck hurdle SR0 (ann)            1.88   best Sharpe from zero-edge ideas
  Sharpe to pass DSR 0.95 (ann)    3.05   solves DSR(SR) = 0.95
  Sharpe needed for t=3.0 (ann)    2.12   clean forward data, 504 bars
spread cost drag 3.53% of book per year   (2 x 0.35 x 2.0 bps x 252)
```

## Interfaces

| Task | Command |
|---|---|
| Inspect machine-readable metrics | `hurdle audit FILE --json` |
| Gate one named trial | `hurdle gate FILE --ledger --select NAME` |
| Change pass thresholds | `hurdle gate FILE --min-dsr 0.95 --max-pbo 0.50` |
| Read ledger statistics and the last five entries | `hurdle ledger --json` |
| Install the agent workflow | `hurdle agent-install --path AGENTS.md` |
| Inspect command options | `hurdle COMMAND --help` |

Pipes and `NO_COLOR` select ASCII output. Use `--color always` for a colored capture, or `--plain` for reproducible text. JSON includes full-precision metrics and both trial counts.

The Python package exports `Ledger`, `audit`, `dsr`, `sr0` and `pbo_cscv`. The API example evaluates one selected series against a whole ledger. [Python example](examples/01_log_and_gate.py) · [Agent loop](examples/02_agent_loop.md) · [Math and references](docs/math.md)

## Interpretation and limits

- Gaussian IID assumptions underlie the analytic panels. The audit estimates dispersion across observed trials. Small N makes that estimate noisy.
- CSCV needs the competing trials on comparable bars. A winner-only file cannot reconstruct their out-of-sample ranks.
- DSR and PBO do not detect look-ahead or survivorship bias. The spread estimate excludes market impact.
- Demo equity is synthetic in-sample compounding. The noise winner compounds to +79.914%, displayed as +80%. The +84% in the design transcript differs from the specified formula.
- `overfit` audits a backtest file. `ai-quant-researcher` runs a research loop. Hurdle owns the local trial history and the gate and runs independently of both.

## Development

```sh
python -m pip install -e '.[dev,plots]'
ruff check
pytest -q
```

The test suite checks the synthetic fixtures, CSCV properties, append-only logging, terminal output and gate exit codes. CI is configured for Python 3.10–3.13. The package uses NumPy and Rich at runtime. Matplotlib is optional. [MIT license](LICENSE)

The short analytic fixtures round two DSR values to five decimal places. At N=144 and T=504, annual Sharpe 2 gives 0.5679833309 and Sharpe 4 gives 0.9984165926. Tests use the full formula values.
