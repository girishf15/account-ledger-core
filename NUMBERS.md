# NUMBERS

| Constant | Value | Rationale |
|---|---:|---|
| Replay window | 6 days | Assessment-defined. |
| AED precision | 2 places | Assessment-defined. |
| BHD precision | 3 places | Assessment-defined. |
| Overdraft fee | AED 25.00 | Assessment-defined. |
| Daily interest | 0.04% (`0.0004`) | Assessment-defined. |
| Rounding | `ROUND_HALF_UP` | Deterministic monetary tie-break; prompt does not specify mode. |
| E10 instalments | 3 | Assessment-defined. |
| Instalment split | 3.333 / 3.333 / 3.334 BHD | Equal rounded parts with final residual allocation; preserves exactly 10.000. |
| Auth-A hold / capture | 200.00 / 185.00 AED | Event-defined. |
| Auth-B hold | 90.00 AED | Event-defined. |
| E7 debit | 620.00 AED | Event-defined. |

No extra business thresholds were introduced.
