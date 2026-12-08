# AMBIGUITIES

1. **Fee assessment instant:** Rule defines the daily balance test, not when the assessment runs. Policy: after each arriving event, assess every not-yet-assessed day through that event's arrival day.
2. **Backdated fee restatement:** A later reversal could restore a historical balance. Policy: do not delete previously assessed fees; fees are append-only. A fee adjustment would require an explicit compensating entry and business rule.
3. **Fee cascade:** Fees are ledger entries and affect subsequent closings. Each account/day is charged at most once; balance is recalculated after fee posting.
4. **Day 2 -370 criterion:** Interpreted as raw balance after E7 and before the Day 2 fee is posted.
5. **Authorization timing:** Holds are non-ledger operational state; approval uses the ledger balance at event arrival day less all active holds.
6. **Settlement over-capture:** Not specified. Policy: reject amount above remaining hold. A valid capture closes the authorization and releases the uncaptured remainder.
7. **Unknown Auth-Z:** Reject before posting any debit; no funds leave the account.
8. **Auth expiry/cancellation:** No expiry/cancel event or expiry interval exists. Auth-B remains active through Day 6.
9. **Reversal scope:** E9 appends the opposite amount for every ledger entry created by E7, using E9's supplied value date. It does not reverse fees or holds.
10. **Duplicate reversals:** Not specified. Production version should maintain reversed-event identity and reject repeat reversals; supplied stream has one reversal.
11. **Interest base:** Closing ledger balance before Day 6 capitalization; positive balances only. Holds do not reduce interest-bearing ledger balance.
12. **Interest rounding:** Round each daily accrual to currency precision using ROUND_HALF_UP; capitalization equals the sum of rounded accruals.
13. **Instalment representation:** E10 creates three distinct immutable ledger entries sharing value date and source event, with unique entry IDs.
14. **BHD overdraft fee:** Fee is explicitly AED-denominated; no BHD fee is assessed.
15. **Atomic event processing:** Invalid events must not partially post. E6 validates before posting. Instalment generation is deterministic.
16. **Snapshot meaning:** Daily report is a final replay view using all events, including later-arriving backdated events, not a historical as-known-at-the-time statement.
17. **Event arrival order:** E10 is listed after E9 despite its Day 5 arrival label. The implementation honors the explicitly supplied replay order; `arrival_day` is used for authorization and fee-through-day behavior.
