from decimal import Decimal
from dataclasses import FrozenInstanceError
import pytest
from ledger.engine import LedgerEngine
from ledger.models import Account, Event, EventType, AuthStatus, LedgerEntry
from ledger.scenario import ACCOUNTS, EVENTS

@pytest.fixture
def result():
    return LedgerEngine(ACCOUNTS).replay(EVENTS)

def test_value_dated_day2_raw_balance_after_e7():
    engine=LedgerEngine([ACCOUNTS[0]])
    engine.replay([e for e in EVENTS if e.event_id in {"E1","E2","E7"}])
    raw=sum((e.amount for e in engine.result.entries if e.account_id=="ACC-001"
             and e.value_date<=2 and not e.entry_id.startswith("FEE-")),Decimal("0"))
    assert raw==Decimal("-370.00")

def test_auth_a_accepted_and_unknown_auth_z_rejected(result):
    assert result.authorizations["Auth-A"].status==AuthStatus.SETTLED
    assert any("E6: unknown authorization Auth-Z" in x for x in result.errors)
    assert not any(x.source_event_id=="E6" for x in result.entries)

def test_auth_b_is_declined_when_backdated_debit_makes_available_negative(result):
    # E7 has arrived before E8 and is value-dated Day 2; it makes the Day 5
    # available balance negative under the stated replay-order policy.
    assert result.authorizations["Auth-B"].status==AuthStatus.DECLINED
    assert result.authorizations["Auth-B"].remaining_hold==Decimal("0")
    assert not any(x.source_event_id=="E8" for x in result.entries)

def test_bhd_instalments_conserve_total(result):
    parts=[x.amount for x in result.entries if x.entry_id.startswith("E10-I")]
    assert parts==[Decimal("3.333"),Decimal("3.333"),Decimal("3.334")]
    assert sum(parts)==Decimal("10.000")

def test_daily_interest_sum_equals_capitalization(result):
    daily=sum((result.daily_interest[("ACC-001",d)] for d in range(1,7)),Decimal("0"))
    total=next(x.amount for x in result.interest_entries if x.account_id=="ACC-001")
    assert daily==total

def test_one_fee_per_account_day(result):
    keys=[(x.account_id,x.value_date) for x in result.fee_entries]
    assert len(keys)==len(set(keys))

def test_entries_are_immutable():
    entry=LedgerEntry("x","ACC-001",Decimal("1.00"),1,"x","test")
    with pytest.raises(FrozenInstanceError):
        entry.amount=Decimal("2.00")

@pytest.mark.xfail(strict=True,reason="Design ambiguity: policy keeps already-assessed fees append-only after later reversal.")
def test_intentionally_failing_fee_restatement_expectation(result):
    # INTENTIONALLY FAILING TEST: this expectation would require deleting or
    # restating fee entries after E9; current append-only fee policy refuses that.
    assert len(result.fee_entries)==0
