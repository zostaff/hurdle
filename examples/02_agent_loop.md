# After every backtest

Give each research population a ledger directory. Keep the date alignment and trading frequency consistent within that population. Store every attempted daily return series, including failed ideas.

```sh
hurdle log returns.csv --tag entry-rule-v2
hurdle gate returns.csv --ledger --min-dsr 0.95
```

Exit 0 permits the workflow to continue. At exit 1, stop tuning on that data. Report DSR, PBO and the ledger count. Use `hurdle gate returns.csv --ledger --json` for full precision and `pbo_trials`. Exit 2 means the input or usage needs correction.

For 144 logged ideas and a proposed 504-bar forward sample, `hurdle need --ideas 144 --bars 504 --target-t 3` reports a required forward annual Sharpe of 2.12 for the t-statistic. Preserve the ledger and the stored arrays across agent sessions.

Install the following workflow with `hurdle agent-install`.

<!-- hurdle:begin -->
## Backtest honesty (hurdle)
After EVERY backtest you run, before you report any Sharpe:
1. Save the daily return series as a CSV column and run: `hurdle log returns.csv --tag <idea-name>`
2. Run: `hurdle gate returns.csv --ledger --min-dsr 0.95`
3. If it prints COOKED (exit 1): do not call the strategy good, do not tune it further on the same data. Report the DSR, PBO and N from the output and say what out-of-sample data would be needed (`hurdle need --ideas N --bars T --target-t 3`).
4. Never delete or edit .hurdle/ledger.jsonl. Counting failed ideas is the point.
<!-- hurdle:end -->
