# The quantities behind the gate

Let $r_{tj}$ denote a daily simple return, with $T$ observations and $N$ trial columns. Write $s_j=\bar r_j/\hat\sigma_j$, with sample variance divisor $T-1$. Sharpe values used in the formulas are per period. Multiply by $\sqrt{252}$ only for display. The selected trial maximizes $s_j$ unless a column name is given.

## 1. Expected maximum Sharpe

Under a zero-edge Gaussian model, the maximum of several draws is usually positive. Estimate the cross-trial variance $V=\sum_j(s_j-\bar s)^2/(N-1)$. For $N>1$, approximate the expected largest standardized draw using two upper normal quantiles. Rescale by the standard deviation of the draws:

$$
SR_0=\sqrt V\left[(1-\gamma)\Phi^{-1}(1-1/N)+\gamma\Phi^{-1}(1-1/(Ne))\right].
$$

Here $\gamma=0.5772156649015329$. For one observed trial set $SR_0=0$. A ledger supplies $N$ and the Sharpes for $V$ even when the input contains only the winner. The analytic panels instead assume IID Gaussian zero-edge returns, so the sampling variance of a per-period Sharpe is approximately $1/T$. At 144 tries and 504 bars this gives 1.8783 annualized. The synthetic noise tape has an empirical hurdle of 1.8874. Small trial populations give imprecise variance estimates. Correlated candidates can have fewer effective independent trials than the recorded count.

## 2. Deflated Sharpe Ratio

Standardize the winner's returns with divisor $T$ and take the third and fourth raw standardized moments, $\gamma_3$ and $\gamma_4$. Gaussian returns have values 0 and 3. The estimated squared Sharpe standard error is

$$
SE^2=\frac{1-\gamma_3s+(\gamma_4-1)s^2/4}{T-1}.
$$

Subtract the estimated luck hurdle, divide by the standard error and apply the standard normal CDF, $DSR=\Phi((s-SR_0)/SE)$. The implementation floors the numerator of $SE^2$ at $10^{-12}$ for numerical stability. A Sharpe below the hurdle yields DSR below 0.5. A value of 0.95 is the default gate threshold under this approximation.

The haircut is $\max(0,s-SR_0)\sqrt{252}$. The usual t-statistic is $s\sqrt T$. Inverting the latter gives the annual Sharpe required for a target t-statistic on fresh data, $t\sqrt{252/T}$. To invert Gaussian DSR we bracket the annual Sharpe, then bisect. Serial correlation can invalidate the standard-error approximation.

## 3. Probability of backtest overfitting

CSCV evaluates the selection procedure across all trials. Truncate the tail to a multiple of 16 observations. Divide the remaining data into 16 consecutive blocks. Each of the 12,870 choices of eight blocks provides an in-sample set and a complementary out-of-sample set.

For each split, add block sums and sums of squares. With $n$ included observations these give $m=\sum r/n$ and $v=\sum r^2/n-m^2$. Rank candidates using $m/\sqrt{\max(v,10^{-18})}$. Take the highest in-sample candidate (first column on an exact tie). Its out-of-sample rank is one plus the number of strictly smaller out-of-sample Sharpes.

For rank $k$ out of $M$ comparable columns, set $w=k/(M+1)$ and $\lambda=\log(w/(1-w))$. PBO is the fraction of splits with $\lambda\le0$. A median finish counts in this fraction. With a ledger, $M$ includes only stored arrays of the selected length. The user must ensure those bars represent comparable dates. With fewer than two comparable trials, the result records a warning and applies DSR alone.

## 4. Spread cost drag

Let $u$ be daily turnover as a fraction of book, and $b$ the half-spread in basis points. The prescribed round-trip convention charges $2ub$ basis points per day. Multiply by 252 trading days and divide by 100 basis points per percent:

$$
\text{annual drag (percent of book)}=2ub\,252/100.
$$

At $u=0.35$ and $b=2$, this is 3.528% per year. The estimate excludes impact and does not change the supplied returns, DSR or verdict. The equity sparkline compounds the input simple returns with $\exp(\sum\log(1+r_t))-1$.

### References

- D. H. Bailey and M. López de Prado (2014), *The Deflated Sharpe Ratio: Correcting for Selection Bias, Backtest Overfitting, and Non-Normality*.
- D. H. Bailey, J. Borwein, M. López de Prado and Q. Zhu (2015), *The Probability of Backtest Overfitting*.
