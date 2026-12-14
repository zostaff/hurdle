# Working on hurdle

Use Python 3.10+ and install the local checkout with `pip install -e '.[dev,plots]'`.
Start numerical changes with a failing fixture. Run `ruff check` and `pytest -q`.
Keep the core offline. Runtime dependencies are NumPy and Rich. Import matplotlib inside the optional figure renderer.
Keep empirical audit calculations separate from Gaussian planning panels. Preserve the hash and full-precision synthetic fixtures when changing CSV or numerical code.

GitHub About: Trial ledger + Deflated Sharpe gate for AI quant agents. Counts every idea you tried, then says SURVIVED or COOKED.

Topics: quant, deflated-sharpe, pbo, backtest, overfitting, agents, cli


<!-- hurdle:begin -->
## Backtest honesty (hurdle)
After EVERY backtest you run, before you report any Sharpe:
1. Save the daily return series as a CSV column and run: `hurdle log returns.csv --tag <idea-name>`
2. Run: `hurdle gate returns.csv --ledger --min-dsr 0.95`
3. If it prints COOKED (exit 1): do not call the strategy good, do not tune it further on the same data. Report the DSR, PBO and N from the output and say what out-of-sample data would be needed (`hurdle need --ideas N --bars T --target-t 3`).
4. Never delete or edit .hurdle/ledger.jsonl. Counting failed ideas is the point.
<!-- hurdle:end -->
