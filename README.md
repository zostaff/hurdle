![Hurdle. How much Sharpe survives 144 tries? Synthetic DSR surface and trial ledger.](assets/cover.png)

# hurdle

[![CI](https://github.com/zostaff/hurdle/actions/workflows/ci.yml/badge.svg)](https://github.com/zostaff/hurdle/actions/workflows/ci.yml)
[![PyPI distribution](https://img.shields.io/badge/PyPI-hurdle--quant-7028AD)](https://pypi.org/project/hurdle-quant/)
[![License MIT](https://img.shields.io/badge/license-MIT-ec7854)](LICENSE)
[![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-fdc328)](pyproject.toml)

**Trial ledger + Deflated Sharpe gate for AI quant agents.** Counts every idea you tried, then says **SURVIVED** or **COOKED**.

How many ideas did you try before picking the winner? An AI coding agent can run 144 variants before lunch. Log every backtest and hurdle keeps an append-only record of the trials, measures N and uses it to deflate the winning Sharpe.

## Install

```sh
git clone --depth 1 https://github.com/zostaff/hurdle && pip install -e ./hurdle
```

The distribution is `hurdle-quant`. Both the Python import and the CLI are `hurdle`. Python 3.10+ with NumPy and Rich is enough for the local ledger, gate and terminal charts. For PNG export and inline images, install `pip install -e './hurdle[plots]'` from the same directory. The corresponding PyPI extra is `hurdle-quant[plots]`.

## 30-second demo (synthetic data)

```sh
hurdle demo
hurdle telemetry hurdle-demo/best_of_144_noise.csv
hurdle gate hurdle-demo/best_of_144_noise.csv --min-dsr 0.95
echo "exit=$?"
```

```text
tape                    SR    SR0    DSR    PBO   verdict
------------------------------------------------------------------
best_of_144_noise     1.98   1.89   0.55   0.57   COOKED
pairs_real_edge       3.41   2.03   0.97   0.09   SURVIVED
trend_mild_edge       2.96   1.98   0.91   0.23   COOKED
```

The first tape contains 144 random strategies with zero planted drift. Its best annual Sharpe is **1.98** against an estimated luck hurdle of **1.89**. The gate returns **COOKED** and exits **1**. The other two synthetic tapes each add drift to one trial. All three use 504 daily bars.

![Terminal capture at 102 columns and 47 rows, showing a plasma DSR surface, planning heatmaps, metric bars and the COOKED verdict.](assets/telemetry.png)

The green line marks Gaussian DSR 0.95. The cyan marker reports the empirical audit. The right panels show expected maximum Sharpe, forward Sharpe required for a target t-statistic, and annual spread cost. Use `--png panels.png` to export the four-panel figure. Kitty and iTerm2 can display it inline. Other color terminals use a DSR frontier and half-block heatmaps. `--gfx none` reserves the panel space. The dashboard defaults to a static frame. Use `--animate` for a progressive reveal and `--no-clear` to retain scrollback.

## Commands

| Command | What it does |
|---|---|
| `hurdle demo` | Write and audit three synthetic tapes. |
| `hurdle log FILE [--name PREFIX] [--tag TAG]` | Append unique trial columns to `.hurdle/ledger.jsonl`. |
| `hurdle ledger [--json]` | Show N, best and median Sharpe, empirical variance and current hurdle. |
| `hurdle audit FILE [--ledger] [--select best\|NAME]` | Evaluate the best trial or a named column. |
| `hurdle telemetry FILE` | Draw the DSR surface, plasma heatmaps, metric bars and sparklines. |
| `hurdle gate FILE [--min-dsr 0.95] [--max-pbo 0.50]` | Print one verdict and exit 1 if COOKED. |
| `hurdle need --ideas 144 --bars 504 --target-t 3.0` | Estimate the Sharpe required for DSR and for a fresh forward sample. |
| `hurdle cost --turnover 0.35 --half-spread-bps 2.0` | Estimate annual spread drag as a percentage of the book. |
| `hurdle agent-install` | Add the backtest workflow to `AGENTS.md`. |

Use `--json` on audit, gate or telemetry for full-precision values. Pipes, `NO_COLOR` and `--plain` select ASCII output. Use `--color always` for a colored capture.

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

## The math (short)

**Luck hurdle.** Estimate the best Sharpe expected from N zero-edge ideas. V is the sample variance of their per-period Sharpes and γ is the Euler–Mascheroni constant.

```text
SR0 = sqrt(V) · [(1−γ)Φ⁻¹(1−1/N) + γΦ⁻¹(1−1/(N·e))]
```

**Deflated Sharpe Ratio.** Use per-period SR, T bars, skewness γ3 and raw kurtosis γ4. The default pass line is 0.95.

```text
DSR = Φ((SR − SR0) · sqrt(T−1) / sqrt(1 − γ3·SR + (γ4−1)/4·SR²))
```

**PBO.** Combinatorially symmetric cross-validation divides the tape into 16 blocks and evaluates 12,870 splits. It measures how often the in-sample winner finishes at or below the out-of-sample median. Above 0.50 the default gate returns COOKED.

**Spread cost.** Annual drag as a percentage of book is `2 × turnover × half-spread in bps × 252 / 100`. The cost estimate excludes market impact.

Bailey & López de Prado (2014), *The Deflated Sharpe Ratio*. Bailey, Borwein, López de Prado & Zhu (2015), *The Probability of Backtest Overfitting*. [Full derivations](docs/math.md)

## Use it with an agent

```sh
hurdle agent-install
```

Run this in the research repository. The command writes the following instructions to `AGENTS.md` and updates the same block on subsequent runs. Codex, GPT-6.3 Astra or another coding agent can follow them after every trial. For enforcement, run the gate in CI.

<!-- hurdle:begin -->
## Backtest honesty (hurdle)
After EVERY backtest you run, before you report any Sharpe:
1. Save the daily return series as a CSV column and run: `hurdle log returns.csv --tag <idea-name>`
2. Run: `hurdle gate returns.csv --ledger --min-dsr 0.95`
3. If it prints COOKED (exit 1): do not call the strategy good, do not tune it further on the same data. Report the DSR, PBO and N from the output and say what out-of-sample data would be needed (`hurdle need --ideas N --bars T --target-t 3`).
4. Never delete or edit .hurdle/ledger.jsonl. Counting failed ideas is the point.
<!-- hurdle:end -->

[Python API example](examples/01_log_and_gate.py) · [Agent loop](examples/02_agent_loop.md)

## Honest limitations

- The analytic panels assume Gaussian, IID returns. The audit uses the selected series’ skewness and kurtosis.
- Estimates of V are noisy for small N. The ledger counts only the trials you log.
- PBO needs the competing strategies on comparable dates. A winner-only file cannot reconstruct their ranks.
- DSR and PBO do not catch look-ahead bias or survivorship bias.
- The spread model ignores market impact.
- All demo data is synthetic. The noise winner compounds to +79.914% in sample, displayed as +80%.
- This tool reports statistical diagnostics. It provides neither financial advice nor trading signals.

## Related

[overfit](https://github.com/zostaff/overfit) audits one backtest. [ai-quant-researcher](https://github.com/zostaff/ai-quant-researcher) runs a research loop. Hurdle keeps the trial history and gates the selected result. It runs independently of both.

## Development

```sh
python -m pip install -e '.[dev,plots]'
ruff check
pytest -q
```

The test suite checks the synthetic fixtures, CSCV properties, append-only logging, terminal output and gate exit codes. CI is configured for Python 3.10–3.13. The package uses NumPy and Rich at runtime. Matplotlib is optional. [MIT license](LICENSE)

## Contact

[Telegram · @zostaff](https://t.me/zostaff)

## License

[MIT](LICENSE)
