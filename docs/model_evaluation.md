# Synthetic backtest

ETA uses MAE in minutes against service-zone median. Demand uses absolute error divided by volume against last week. Require improvement overall and no service regression. No business impact inferred.

## eta — challenger selected
Tune from 2025-05-19 18:30:00+00:00, test from 2025-06-09 18:30:00+00:00, 640 rows. Best leaves 7.

| Service | Baseline | Challenger |
|---|---:|---:|
| All | 7.6078 | 2.2635 |
| bike | 7.3536 | 2.3202 |
| courier | 7.6747 | 2.3236 |
| grocery | 7.5168 | 2.1235 |
| pharmacy | 7.9444 | 2.2677 |

baseline P90 absolute minutes 14.000

model P90 absolute minutes 3.998

## demand — baseline selected
Tune from 2025-05-19 18:30:00+00:00, test from 2025-06-09 18:30:00+00:00, 10080 rows. Best leaves 15.

| Service | Baseline | Challenger |
|---|---:|---:|
| All | 1.5465 | 1.5252 |
| bike | 1.4778 | 1.5010 |
| courier | 1.5550 | 1.5005 |
| grocery | 1.5936 | 1.5591 |
| pharmacy | 1.5641 | 1.5432 |

baseline peak mean signed jobs -0.0010

model peak mean signed jobs -0.0020

## Customer inactivity

Synthetic 60-day history, 30-day labels. Train, tune and test origins are 90, 60 and 30 days before 2025-06-30 18:30:00+00:00. Test population 573. Logistic C 0.01.

| Ranking | Top decile precision | Brier score |
|---|---:|---:|
| Recency percentile | 0.2586 | 0.3286 |
| Logistic | 0.2759 | 0.1806 |

Selected logistic-v1. Percentiles measure rank only. Brier scores compare squared errors against observed inactivity.
