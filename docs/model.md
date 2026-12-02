# Model description: cocoa price risk forecast

## Purpose

The model forecasts how strongly the cocoa futures price (ICE, CC=F) will move over the
next 20 trading days (about one month). The output is a single figure such as "±11 %":
in about 2 of 3 months the price stays within this range. On the Procurement page the
figure is applied to the planned quantity, so a buyer sees the cost range for the coming
month (e.g. for 10,000 t).

The model forecasts the size of the move, not its direction. A direction model was
tested first and reached a hit rate of about 50 %, no better than chance and worse than
the rule "always up". The size of price moves is more predictable, because calm and
turbulent phases tend to persist.

## Target

Realised volatility of the daily log returns over the next 20 trading days, expressed
as the typical swing in % over that period. Returns on contract roll days are set to
zero, because their price jump is technical.

## Inputs (14 features per trading day, since 2010)

| Group | Features | Source |
|---|---|---|
| Price | volatility over the last 20 and 60 days, price trend | Yahoo Finance (CC=F) |
| Weather | rain vs. normal over 90 days, Côte d'Ivoire and Ghana | Open-Meteo (ERA5) |
| Climate | El Niño index (RONI) | NOAA CPC |
| Market | change in net positions of non-commercial traders | CFTC |
| Currency | USD/CHF | FRED |
| Logistics | Global Supply Chain Pressure Index | New York Fed |
| Season | month | – |

## No look-ahead

Each input enters only on the day it was published: weather +7 days, exchange rates +7,
CFTC +4, GSCPI one month + 7 days, El Niño two months + 10 days. The rain normal is
computed from 1991–2009, before the first training day. An automated test checks that
changing prices after a given day leaves the features of that day unchanged.

## Method

Random forest regression with 200 trees (Breiman, 2001; scikit-learn, Pedregosa et al.,
2011). Each tree learns simple rules from past data, for example "the last weeks were
much more volatile than usual, so the next month probably will be as well"; the forecast
is the average of all trees. A fixed random seed (42) makes every run reproducible.

## Evaluation

Yearly walk-forward test: for each year from 2015, the model is trained only on the years
before (with a one-month gap) and tested on that year. Every test figure therefore comes
from data the model has not seen (2,972 test days). The model is compared with a linear
model and two simple rules.

Results (data as of 24 Nov 2026; the app recomputes them after every data update):

| Method | Mean absolute percentage error |
|---|---|
| Random forest | 19.7 % |
| Rule "like the last 60 days" | 19.7 % |
| Rule "like the last 20 days" | 23.0 % |
| Linear model | 23.3 % |

The random forest is 14 % more accurate than the rule "like the last 20 days" and on par
with the best simple rule. A much larger lead would be implausible for financial data
and would point to a leak in the test.

## Drivers

Permutation importance in the test years: past volatility carries about 98 % of the
weight. Weather and El Niño add little for the next month; they act on the price over
seasons (see the Supply & climate page).

## Limitations

- The model only knows patterns since 2010. Sudden events such as the crop failures of
  2024 can lead to moves far beyond the forecast.
- It does not forecast the direction of the price.
- It is a decision aid next to the judgement of the purchasing team, not investment advice.

## Implementation

- `cocoa_risk/model_logic.py`: features, walk-forward test, forecast
- `views/model.py`: Risk forecast page
- `tests/test_model_logic.py`: tests (no look-ahead, reproducibility, metrics)
- Training takes about 10 s; the result is cached and retrained after every data update.
