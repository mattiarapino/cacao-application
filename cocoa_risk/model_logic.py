"""Own machine learning model (R5): how strongly will the cocoa price swing next month?

The model is a random forest that forecasts the volatility of the cocoa price over
the next 20 trading days (about one month). It is compared with two simple rules
and a linear model in a walk-forward test, so every test value comes from a model
that had never seen that period.

Rules against look-ahead (no information from the future):
- Every input only enters on the day it was published (PUBLICATION_LAG_DAYS).
- The rain normal is 1991–2009, i.e. before the first training row (2010).
- Between training and test there is a gap of HORIZON rows, because the target of
  the last training rows reaches into the test period.

Pure pandas / numpy / scikit-learn, no Streamlit: the page caches the results
(views/model.py), the tests call these functions directly (tests/test_model_logic.py).
Stories: R5-S1 to R5-S9, R3-S5.

Written with the help of Claude (Anthropic), see docs/ai_log.md.
"""
from __future__ import annotations

import time
from dataclasses import dataclass

import numpy as np
import pandas as pd

HORIZON: int = 20                 # trading days ahead (about one month)
TRADING_DAYS_PER_YEAR: int = 252
TRAIN_START: str = "2010-03-01"   # CFTC data start in January 2010, + 60 days for the changes
FIRST_TEST_YEAR: int = 2015       # 5 years of training before the first test year
RAIN_NORM_YEARS: tuple[int, int] = (1991, 2009)   # before the first training row
RAIN_WINDOW_DAYS: int = 90
SEED: int = 42                    # fixed, so every run gives the same result
N_TREES: int = 200
MIN_LEAF: int = 50                # each leaf averages at least 50 days: smooth, less overfitting

# Days after the date of a value until it is public (conservative, see docs/model.md).
PUBLICATION_LAG_DAYS: dict[str, int] = {
    "weather": 7,   # Open-Meteo reanalysis, a few days behind
    "fx": 7,        # FRED daily rates, published with about a week's delay
    "cftc": 4,      # positions as of Tuesday, released on Friday
    "gscpi": 7,     # month value, published in the first week of the next month (+1 month)
    "roni": 10,     # centre month of a 3-month season, needs the next month (+2 months)
}

# Inputs in the order the model sees them, with a readable name and the source key.
FEATURES: dict[str, tuple[str, str]] = {
    "vol20": ("Price swing, last 20 days", "yahoo_ccf"),
    "vol60": ("Price swing, last 60 days", "yahoo_ccf"),
    "vol_ratio": ("Recent vs. longer swing", "yahoo_ccf"),
    "ret5": ("Price change, last 5 days", "yahoo_ccf"),
    "ret20": ("Price change, last 20 days", "yahoo_ccf"),
    "ret60": ("Price change, last 60 days", "yahoo_ccf"),
    "gap200": ("Price vs. 200-day average", "yahoo_ccf"),
    "rain_CIV": ("Rain vs. normal, Côte d'Ivoire (90 days)", "open_meteo"),
    "rain_GHA": ("Rain vs. normal, Ghana (90 days)", "open_meteo"),
    "roni": ("El Niño index (RONI)", "noaa_roni"),
    "cftc_chg": ("Change in fund positions (4 weeks)", "cftc_cot"),
    "usdchf20": ("USD/CHF change, last 20 days", "fred_dexszus"),
    "gscpi": ("Supply chain pressure (GSCPI)", "nyfed_gscpi"),
    "month": ("Month of the year", ""),
}
MODELS: dict[str, str] = {
    "rf": "Random forest (our model)",
    "linear": "Linear model",
    "naive20": "Rule: like the last 20 days",
    "naive60": "Rule: like the last 60 days",
}
# Risk levels: forecast swing against the actual swings in the training history.
LEVEL_QUANTILES: tuple[float, float] = (1 / 3, 2 / 3)
LEVELS: tuple[str, str, str] = ("Low", "Normal", "High")


# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_model_logic.py + test_app.py
def swing_from_vol(vol: float | pd.Series) -> float | pd.Series:
    """Annual volatility -> typical move over HORIZON trading days, in %.

    "Typical" = one standard deviation: about 2 of 3 months move less than this.
    """
    return vol * np.sqrt(HORIZON / TRADING_DAYS_PER_YEAR) * 100


# ---------- Inputs ----------
# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_model_logic.py + test_app.py
def adjusted_log_price(prices: pd.DataFrame) -> tuple[pd.Series, pd.Series]:
    """Log price without the jumps of contract rolls, and the daily log returns.

    Args:
        prices: date, close, is_roll_jump (all days, sorted).

    Returns:
        (log price, daily return), both indexed by date. Roll days have return 0.
    """
    p = prices.set_index("date").sort_index()
    ret = np.log(p["close"]).diff()
    ret[p["is_roll_jump"] == 1] = 0.0
    return ret.cumsum().rename("lp"), ret.rename("ret")


# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_model_logic.py + test_app.py
def published(series: pd.Series, index: pd.DatetimeIndex, lag_days: int = 0,
              lag_months: int = 0) -> pd.Series:
    """Value of a series as it was known on each day of index (no look-ahead).

    Each value is moved to its publication date (date + months + days) and then
    carried forward until the next one is published.
    """
    s = series.dropna().sort_index()
    shifted = s.index + pd.DateOffset(months=lag_months) + pd.Timedelta(days=lag_days)
    s = pd.Series(s.to_numpy(), index=shifted)
    s = s[~s.index.duplicated(keep="last")]
    return s.reindex(index.union(s.index)).ffill().reindex(index)


# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_model_logic.py + test_app.py
def rain_anomaly(daily_rain: pd.Series) -> pd.Series:
    """90-day rain sum against the 1991–2009 mean of the same calendar day, as a share (−0.2 = 20 % less)."""
    d = daily_rain.sort_index().asfreq("D")
    s90 = d.rolling(RAIN_WINDOW_DAYS, min_periods=RAIN_WINDOW_DAYS - 10).sum()
    doy = np.minimum(s90.index.day_of_year, 365)  # 31 Dec of a leap year counts as day 365
    base = s90[(s90.index.year >= RAIN_NORM_YEARS[0]) & (s90.index.year <= RAIN_NORM_YEARS[1])]
    norm = base.groupby(np.minimum(base.index.day_of_year, 365)).mean()
    return s90 / norm.reindex(doy).to_numpy() - 1


# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_model_logic.py + test_app.py
@dataclass
class Inputs:
    """Raw data the model needs, as read from the database."""

    prices: pd.DataFrame        # date, close, is_roll_jump
    rain: pd.DataFrame          # date, country (CIV/GHA), precip_mm: mean of the locations per day
    enso: pd.DataFrame          # month, roni
    cftc: pd.Series             # net non-commercial positions, by report date
    fx: pd.Series               # CHF per USD, by date
    gscpi: pd.Series            # by month


# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_model_logic.py + test_app.py
def build_features(inp: Inputs) -> tuple[pd.DataFrame, pd.Series]:
    """Feature table (one row per trading day since TRAIN_START) and the target.

    Returns:
        (X, y): X with the columns of FEATURES; y = annual volatility of the next
        HORIZON trading days (NaN for the last HORIZON days, still unknown).
    """
    lp, ret = adjusted_log_price(inp.prices)
    idx = lp.index
    X = pd.DataFrame(index=idx)
    X["vol20"] = ret.rolling(20).std() * np.sqrt(TRADING_DAYS_PER_YEAR)
    X["vol60"] = ret.rolling(60).std() * np.sqrt(TRADING_DAYS_PER_YEAR)
    X["vol_ratio"] = X["vol20"] / X["vol60"]
    X["ret5"] = lp - lp.shift(5)
    X["ret20"] = lp - lp.shift(20)
    X["ret60"] = lp - lp.shift(60)
    X["gap200"] = lp - lp.rolling(200).mean()
    for country in ("CIV", "GHA"):
        r = inp.rain[inp.rain["country"] == country].set_index("date")["precip_mm"]
        X[f"rain_{country}"] = published(rain_anomaly(r), idx, PUBLICATION_LAG_DAYS["weather"])
    roni = inp.enso.set_index("month")["roni"]
    X["roni"] = published(roni, idx, PUBLICATION_LAG_DAYS["roni"], lag_months=2)
    X["cftc_chg"] = published(inp.cftc.diff(4) / 1000, idx, PUBLICATION_LAG_DAYS["cftc"])
    X["usdchf20"] = np.log(published(inp.fx, idx, PUBLICATION_LAG_DAYS["fx"])).diff(20)
    X["gscpi"] = published(inp.gscpi, idx, PUBLICATION_LAG_DAYS["gscpi"], lag_months=1)
    X["month"] = idx.month
    # Target: volatility of the returns on days t+1 ... t+HORIZON. Reversing the series
    # turns the backward rolling window into a forward one.
    future = ret[::-1].rolling(HORIZON).std()[::-1].shift(-1) * np.sqrt(TRADING_DAYS_PER_YEAR)
    future[lp.shift(-HORIZON).isna()] = np.nan
    X = X.loc[TRAIN_START:, list(FEATURES)].dropna()
    return X, future.reindex(X.index).rename("future_vol")


# ---------- Models ----------
# scikit-learn is imported inside the functions: the first import can take many
# seconds, and this way the pages can show their title and a spinner first.
# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_model_logic.py + test_app.py
def _forest():
    """Untrained random forest with the fixed settings of the page (N_TREES, MIN_LEAF, SEED)."""
    from sklearn.ensemble import RandomForestRegressor

    # Each tree sees half of the rows and half of the inputs per split: the trees differ
    # more from each other, so their average is steadier, and training is faster.
    return RandomForestRegressor(n_estimators=N_TREES, min_samples_leaf=MIN_LEAF,
                                 max_features=0.5, max_samples=0.5, n_jobs=-1,
                                 random_state=SEED)


# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_model_logic.py + test_app.py
def _linear():
    """Linear regression on standardised inputs, the "simple model" benchmark."""
    from sklearn.linear_model import LinearRegression
    from sklearn.pipeline import make_pipeline
    from sklearn.preprocessing import StandardScaler

    return make_pipeline(StandardScaler(), LinearRegression())


# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_model_logic.py + test_app.py
def _target(X: pd.DataFrame, y: pd.Series) -> pd.Series:
    """What the models learn: log(future volatility / volatility of the last 20 days).

    A ratio instead of the raw level, so the models still work when the volatility
    reaches levels never seen in training (as in 2024).
    """
    return np.log(y / X["vol20"])


# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_model_logic.py + test_app.py
def _predict(model, X: pd.DataFrame) -> np.ndarray:
    """Turn the predicted log ratio (see _target) back into an annual volatility."""
    return X["vol20"].to_numpy() * np.exp(model.predict(X))


# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_model_logic.py + test_app.py
def walk_forward(X: pd.DataFrame, y: pd.Series, first_year: int = FIRST_TEST_YEAR,
                 importance: bool = True) -> tuple[pd.DataFrame, pd.Series]:
    """Yearly walk-forward test: train on everything before a year, test on that year.

    Returns:
        (predictions, importance): predictions has date index, actual and one
        column per model in MODELS (annual volatility); importance = permutation
        importance of the random forest on the test years, in % (sums to 100).
    """
    from sklearn.inspection import permutation_importance

    lab = X.join(y).dropna()
    rows, imp = [], []
    for year in sorted(set(lab.index.year)):
        if year < first_year:
            continue
        test = lab[lab.index.year == year]
        train = lab[lab.index < test.index[0]].iloc[:-HORIZON]  # gap against overlap
        xt, yt = train[list(FEATURES)], _target(train, train[y.name])
        rf, lin = _forest().fit(xt, yt), _linear().fit(xt, yt)
        xs = test[list(FEATURES)]
        rows.append(pd.DataFrame({
            "actual": test[y.name], "rf": _predict(rf, xs), "linear": _predict(lin, xs),
            "naive20": xs["vol20"], "naive60": xs["vol60"]}, index=test.index))
        if importance:
            # Every 5th test day is enough (neighbouring days are almost the same) and 5x faster.
            sub = test.iloc[::5]
            rf.set_params(n_jobs=1)  # many small predictions: parallel start-up costs more than it saves
            pi = permutation_importance(rf, sub[list(FEATURES)], _target(sub, sub[y.name]), n_repeats=2,
                                        random_state=SEED, scoring="neg_mean_absolute_error")
            # Weighted by the number of test days, so a short (current) year counts less.
            imp.append(pd.Series(pi.importances_mean, index=list(FEATURES)) * len(sub))
    pred = pd.concat(rows)
    if not imp:
        return pred, pd.Series(dtype=float)
    # A negative importance means the input only added noise; it is shown as 0.
    total = pd.concat(imp, axis=1).sum(axis=1).clip(lower=0)
    return pred, (total / total.sum() * 100).sort_values(ascending=False)


# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_model_logic.py + test_app.py
def metrics(pred: pd.DataFrame) -> pd.DataFrame:
    """Error of every model on the test years.

    Columns: mape (mean error in % of the actual swing), mae_pp (mean error of the
    monthly swing in percentage points), win_vs_naive20 (share of days closer than
    the rule "like the last 20 days").
    """
    out = {}
    for m in MODELS:
        err = (pred[m] - pred["actual"]).abs()
        out[m] = {"mape": (err / pred["actual"]).mean() * 100,
                  "mae_pp": swing_from_vol(err).mean(),
                  "win_vs_naive20": ((err < (pred["naive20"] - pred["actual"]).abs()).mean() * 100)}
    return pd.DataFrame(out).T


# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_model_logic.py + test_app.py
def yearly_mape(pred: pd.DataFrame) -> pd.DataFrame:
    """Error in % per test year and model (rows = years)."""
    rel = {m: (pred[m] - pred["actual"]).abs() / pred["actual"] * 100 for m in MODELS}
    return pd.DataFrame(rel).groupby(pred.index.year).mean()


# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_model_logic.py + test_app.py
def test_summary(m: pd.DataFrame) -> dict[str, str]:
    """Numbers for the sentence under the test chart, rounded as in the table.

    Returns rf, n20, n60 (average error in %), gain (how much more accurate the forest
    is than "like the last 20 days", in %) and vs60 ("about equal" or "x points better/worse").
    """
    rf, n20, n60 = (round(float(m.loc[k, "mape"]), 1) for k in ("rf", "naive20", "naive60"))
    diff = rf - n60
    vs60 = ("about equal" if abs(diff) < 0.5 else
            f"{abs(diff):.1f} points {'better' if diff < 0 else 'worse'}")
    return {"rf": f"{rf:.1f}", "n20": f"{n20:.1f}", "n60": f"{n60:.1f}",
            "gain": f"{(1 - rf / n20) * 100:.0f}", "vs60": vs60}


# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_model_logic.py + test_app.py
def risk_level(swing: float, history_swings: pd.Series) -> str:
    """"Low" / "Normal" / "High": forecast against the thirds of the past actual swings."""
    lo, hi = history_swings.quantile(list(LEVEL_QUANTILES))
    return LEVELS[0] if swing < lo else LEVELS[2] if swing > hi else LEVELS[1]


# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_model_logic.py + test_app.py
def run(inp: Inputs) -> dict:
    """Everything the pages need: test results, importance and today's forecast.

    The forecast for today uses a forest trained on all rows whose target is
    already known (up to HORIZON trading days before the newest price).
    """
    # Inputs and target; too little history means no forecast.
    X, y = build_features(inp)
    if X.empty or y.dropna().size < 500:
        return {}
    # Out-of-sample test: walk forward through the years.
    started = time.perf_counter()
    pred, imp = walk_forward(X, y)
    # Final model on all labelled days, then the forecast for the newest day.
    lab = X.join(y).dropna()
    rf = _forest().fit(lab[list(FEATURES)], _target(lab, lab[y.name]))
    today = X.iloc[[-1]]
    vol = float(_predict(rf, today)[0])
    history = swing_from_vol(lab[y.name])
    swing = float(swing_from_vol(vol))
    # Risk level: today's swing against the thirds of all past swings.
    lo, hi = history.quantile(list(LEVEL_QUANTILES))
    # Everything the page needs in one dict.
    return {
        "as_of": X.index[-1], "trained_until": lab.index[-1], "train_rows": len(lab),
        "first_row": X.index[0], "vol": vol, "swing": swing,
        "swing_naive20": float(swing_from_vol(today["vol20"].iloc[0])),
        "level": risk_level(swing, history), "level_bounds": (float(lo), float(hi)),
        "today": today.iloc[0].to_dict(),
        "pred": pred, "metrics": metrics(pred), "yearly": yearly_mape(pred), "importance": imp,
        "test_years": (int(pred.index.year.min()), int(pred.index.year.max())),
        "train_seconds": time.perf_counter() - started,
        "trained_at": pd.Timestamp.now(tz="UTC"),
    }
