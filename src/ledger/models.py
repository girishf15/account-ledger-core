from dataclasses import dataclass, field
from decimal import Decimal
from enum import Enum


class EventType(str, Enum):
    CREDIT = "CREDIT"
    DEBIT = "DEBIT"
    AUTHORIZATION = "AUTHORIZATION"
    SETTLEMENT = "SETTLEMENT"
    REVERSAL = "REVERSAL"


class AuthStatus(str, Enum):
    APPROVED = "APPROVED"
    DECLINED = "DECLINED"
    PARTIALLY_SETTLED = "PARTIALLY_SETTLED"
    SETTLED = "SETTLED"


@dataclass(frozen=True, slots=True)
class Account:
    account_id: str
    currency: str
    opening_balance: Decimal


@dataclass(frozen=True, slots=True)
class Event:
    event_id: str
    arrival_day: int
    kind: EventType
    account_id: str
    amount: Decimal | None = None
    value_date: int | None = None
    auth_id: str | None = None
    reverses_event_id: str | None = None
    instalments: int = 1


@dataclass(frozen=True, slots=True)
class LedgerEntry:
    entry_id: str
    account_id: str
    amount: Decimal
    value_date: int
    source_event_id: str
    description: str


@dataclass(slots=True)
class Authorization:
    auth_id: str
    account_id: str
    original_hold: Decimal
    remaining_hold: Decimal
    status: AuthStatus
    created_day: int
    settled_amount: Decimal = Decimal("0")


@dataclass(slots=True)
class ReplayResult:
    entries: list[LedgerEntry] = field(default_factory=list)
    fee_entries: list[LedgerEntry] = field(default_factory=list)
    interest_entries: list[LedgerEntry] = field(default_factory=list)
    authorizations: dict[str, Authorization] = field(default_factory=dict)
    errors: list[str] = field(default_factory=list)
    daily_interest: dict[tuple[str, int], Decimal] = field(default_factory=dict)
    snapshots: dict[int, dict[str, dict[str, Decimal]]] = field(default_factory=dict)
