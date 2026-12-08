# REJECTED

## Incorrect acceptance criteria refused

1. **“E7 causes exactly one overdraft fee, on Day 2.” — Refused.** The rule is one fee per negative account/day, not one fee per debit event. A backdated debit may make multiple daily closings negative. Under the documented policy, newly discovered negative historical days are assessed once each; it is not intrinsically limited to Day 2.
2. **“After E9, all balances and fees return to pre-E7 values.” — Refused.** E9 appends a compensating entry for E7's principal effect. It does not erase the original event or delete independent fee entries. Reversing downstream fees requires an explicit fee-adjustment rule.
3. **“All three BHD instalments must each be 3.334.” — Refused.** Three times 3.334 is 10.002, not 10.000. The chosen split is 3.333, 3.333, 3.334.
4. **“Discard any interest rounding remainder.” — Refused.** This contradicts the requirement that rounded daily accruals sum exactly to the capitalized total. The capitalized amount is the sum of rounded daily accruals.

## Criteria accepted

- Raw Day 2 balance after E7 and before fee is AED -370.00.
- E5 Auth-A settlement for 185.00 is within the 200.00 hold and is accepted.
- E6 Auth-Z is rejected with no debit posted.
- Auth-B hold affects available balance, not ledger balance.

## Approaches abandoned

- Binary `float` money: replaced by `Decimal`.
- Mutating/deleting E7 on reversal: replaced by compensating append-only entry.
- Recording authorization holds as ledger debits: rejected; holds are separate state.
- Three equal 3.334 BHD instalments: rejected because total would be 10.002.
- Silently deleting fees after E9: rejected absent explicit adjustment policy.
