# Power BI acceptance values

Synthetic data only. Both date ranges include the start and exclude the end. Amounts in INR. Rates are rounded after aggregation.

| From | Until | Service | Requests | Revenue | Contribution | Margin | Cancelled | On time |
|---|---|---|---:|---:|---:|---:|---:|---:|
| 2025-01-01 | 2025-02-01 | bike | 296 | 5140.00 | 2017.00 | 39.24% | 13.18% | 80.93% |
| 2025-01-01 | 2025-02-01 | courier | 245 | 4180.00 | 1636.00 | 39.14% | 14.69% | 78.47% |
| 2025-01-01 | 2025-02-01 | grocery | 318 | 5380.00 | 2103.00 | 39.09% | 15.41% | 33.83% |
| 2025-01-01 | 2025-02-01 | pharmacy | 296 | 4720.00 | 1828.00 | 38.73% | 14.53% | 77.97% |
| 2025-01-01 | 2025-02-01 | All | 1155 | 19420.00 | 7584.00 | 39.05% | 14.46% | 66.63% |
| 2025-04-01 | 2025-07-01 | bike | 872 | 15080.00 | 5914.00 | 39.22% | 13.53% | 79.31% |
| 2025-04-01 | 2025-07-01 | courier | 847 | 14480.00 | 5669.00 | 39.15% | 14.52% | 80.25% |
| 2025-04-01 | 2025-07-01 | grocery | 843 | 13980.00 | 5448.00 | 38.97% | 17.08% | 38.63% |
| 2025-04-01 | 2025-07-01 | pharmacy | 824 | 12460.00 | 4783.00 | 38.39% | 15.29% | 79.61% |
| 2025-04-01 | 2025-07-01 | All | 3386 | 56000.00 | 21814.00 | 38.95% | 15.09% | 69.46% |

Verified 4,541 detail rows against the SQL groups. Compare these rows with Desktop drill-through using powerbi/compare.sql. Desktop validation is pending.
