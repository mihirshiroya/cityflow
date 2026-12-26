# Decisions log
The PRD leaves these open. The defaults let development proceed; the human confirms or changes them.
All values live in config/settings.yml, never hard-coded.


```text
ID       Question                                      Default                                       Confirmed by
                                                                                                     human

D1       City, time zone, currency                     One pilot city, Asia/Kolkata, INR             ☐

D2       Do "busy" minutes include "assigned"          No. Busy = busy state only; online =          ☐
         (travel to pickup)?                           available + assigned + busy

D3       Outcome of a rejected pharmacy order          failed, reason review_rejected (keeps it      ☐
                                                       out of the cancellation rate)

D4       Net revenue treatment (PRD: confirm with      Fares + fees + commissions − platform         ☐
         finance)                                      discounts − revenue refunds; no merchant
                                                       proceeds, taxes, tips

D5       Privacy threshold for customer groups         Suppress groups with fewer than 10            ☐
                                                       customers

D6       Price cap for simulation                      Final price ≤ 1.20 × base price               ☐

D7       Ingestion replay window                       48 hours                                      ☐

D8       Data considered stale after                   2 hours                                       ☐

D9       Target rider utilization                      80%                                           ☐

D10      Conflicting terminal events                   First published terminal state stays; later   ☐
                                                       conflict goes to the exception queue

D11      Power BI licence / capacity for hourly        Unknown. Needed before Step 14                ☐
         refresh
```
