from collections import defaultdict
from decimal import Decimal

from .models import (
    Account,
    AuthStatus,
    Authorization,
    Event,
    EventType,
    LedgerEntry,
    ReplayResult,
)
from .money import money


OVERDRAFT_FEE = Decimal("25.00")
DAILY_INTEREST_RATE = Decimal("0.0004")
DAYS = 6


class LedgerEngine:
    def __init__(self, accounts: list[Account]) -> None:
        self.accounts = {account.account_id: account for account in accounts}
        self.result = ReplayResult()
        self.seen_event_ids: set[str] = set()
        self.entries_by_source: dict[str, list[LedgerEntry]] = defaultdict(list)
        self.assessed_fees: set[tuple[str, int]] = set()

    def balance(self, account_id: str, day: int) -> Decimal:
        account = self.accounts[account_id]
        balance = account.opening_balance

        for entry in self.result.entries:
            if entry.account_id == account_id and entry.value_date <= day:
                balance += entry.amount

        return money(balance, account.currency)

    def active_holds(self, account_id: str) -> Decimal:
        account = self.accounts[account_id]
        hold_total = sum(
            (
                authorization.remaining_hold
                for authorization in self.result.authorizations.values()
                if authorization.account_id == account_id
                and authorization.status in {
                    AuthStatus.APPROVED,
                    AuthStatus.PARTIALLY_SETTLED,
                }
            ),
            Decimal("0"),
        )
        return money(hold_total, account.currency)

    def append_entry(self, entry: LedgerEntry) -> None:
        self.result.entries.append(entry)
        self.entries_by_source[entry.source_event_id].append(entry)

    def make_entry(
        self,
        event: Event,
        amount: Decimal,
        description: str,
        entry_id: str | None = None,
    ) -> LedgerEntry:
        if event.value_date is None:
            raise ValueError(f"{event.event_id}: missing value date")

        account = self.accounts[event.account_id]
        return LedgerEntry(
            entry_id or event.event_id,
            event.account_id,
            money(amount, account.currency),
            event.value_date,
            event.event_id,
            description,
        )

    def apply_event(self, event: Event) -> None:
        account = self.accounts.get(event.account_id)
        if account is None:
            raise ValueError(f"{event.event_id}: unknown account {event.account_id}")

        if event.kind in {EventType.CREDIT, EventType.DEBIT}:
            self.apply_posting(event, account)
        elif event.kind == EventType.AUTHORIZATION:
            self.apply_authorization(event, account)
        elif event.kind == EventType.SETTLEMENT:
            self.apply_settlement(event, account)
        elif event.kind == EventType.REVERSAL:
            self.apply_reversal(event)
        else:
            raise ValueError(f"{event.event_id}: unsupported event type")

    def apply_posting(self, event: Event, account: Account) -> None:
        if event.amount is None or event.amount <= 0 or event.instalments < 1:
            raise ValueError(f"{event.event_id}: invalid amount or instalment count")

        signed_amount = event.amount
        if event.kind == EventType.DEBIT:
            signed_amount = -signed_amount

        signed_amount = money(signed_amount, account.currency)

        if event.instalments == 1:
            self.append_entry(
                self.make_entry(event, signed_amount, event.kind.value)
            )
            return

        part = money(signed_amount / Decimal(event.instalments), account.currency)
        allocated = Decimal("0")

        for index in range(1, event.instalments + 1):
            if index < event.instalments:
                piece = part
            else:
                piece = money(signed_amount - allocated, account.currency)

            allocated += piece
            self.append_entry(
                self.make_entry(
                    event,
                    piece,
                    f"{event.kind.value} instalment {index}/{event.instalments}",
                    f"{event.event_id}-I{index}",
                )
            )

    def apply_authorization(self, event: Event, account: Account) -> None:
        if not event.auth_id or event.amount is None or event.amount <= 0:
            raise ValueError(f"{event.event_id}: invalid authorization")
        if event.auth_id in self.result.authorizations:
            raise ValueError(f"{event.event_id}: duplicate auth ID")

        hold = money(event.amount, account.currency)
        available = money(
            self.balance(event.account_id, event.arrival_day)
            - self.active_holds(event.account_id)
            - hold,
            account.currency,
        )

        if available >= 0:
            status = AuthStatus.APPROVED
            remaining_hold = hold
        else:
            status = AuthStatus.DECLINED
            remaining_hold = Decimal("0")

        authorization = Authorization(
            auth_id=event.auth_id,
            account_id=event.account_id,
            original_hold=hold,
            remaining_hold=remaining_hold,
            status=status,
            created_day=event.arrival_day,
        )
        self.result.authorizations[event.auth_id] = authorization

        if status == AuthStatus.DECLINED:
            self.result.errors.append(
                f"{event.event_id}: authorization {event.auth_id} declined; "
                f"post-hold available={available}"
            )

    def apply_settlement(self, event: Event, account: Account) -> None:
        authorization = self.result.authorizations.get(event.auth_id or "")
        if authorization is None or authorization.account_id != event.account_id:
            raise ValueError(
                f"{event.event_id}: unknown authorization {event.auth_id}"
            )
        if authorization.status not in {
            AuthStatus.APPROVED,
            AuthStatus.PARTIALLY_SETTLED,
        }:
            raise ValueError(f"{event.event_id}: authorization not settleable")
        if event.amount is None or event.amount <= 0:
            raise ValueError(f"{event.event_id}: invalid settlement amount")

        amount = money(event.amount, account.currency)
        if amount > authorization.remaining_hold:
            raise ValueError(f"{event.event_id}: settlement exceeds remaining hold")

        self.append_entry(
            self.make_entry(
                event,
                -amount,
                f"SETTLEMENT {authorization.auth_id}",
            )
        )
        authorization.remaining_hold = Decimal("0")
        authorization.settled_amount = money(
            authorization.settled_amount + amount,
            account.currency,
        )
        authorization.status = AuthStatus.SETTLED

    def apply_reversal(self, event: Event) -> None:
        targets = self.entries_by_source.get(event.reverses_event_id or "")
        if not targets:
            raise ValueError(
                f"{event.event_id}: unknown reversal target {event.reverses_event_id}"
            )
        if event.value_date is None:
            raise ValueError(f"{event.event_id}: reversal requires value date")

        for index, target in enumerate(targets, start=1):
            self.append_entry(
                self.make_entry(
                    event,
                    -target.amount,
                    f"REVERSAL of {event.reverses_event_id}",
                    f"{event.event_id}-R{index}",
                )
            )

    def assess_fees_through(self, day: int) -> None:
        for account in self.accounts.values():
            if account.currency != "AED":
                continue

            for value_date in range(1, day + 1):
                fee_key = (account.account_id, value_date)
                if fee_key in self.assessed_fees:
                    continue
                if self.balance(account.account_id, value_date) >= 0:
                    continue

                fee = LedgerEntry(
                    entry_id=f"FEE-{account.account_id}-D{value_date}",
                    account_id=account.account_id,
                    amount=-OVERDRAFT_FEE,
                    value_date=value_date,
                    source_event_id=f"FEE-{account.account_id}-D{value_date}",
                    description=f"Overdraft fee Day {value_date}",
                )
                self.result.entries.append(fee)
                self.result.fee_entries.append(fee)
                self.assessed_fees.add(fee_key)

    def replay(self, events: list[Event]) -> ReplayResult:
        authorizations_by_day: dict[int, dict[str, tuple[str, Decimal]]] = {}
        errors_by_day: dict[int, list[str]] = {}

        for event in events:
            if event.event_id in self.seen_event_ids:
                self.result.errors.append(f"{event.event_id}: duplicate event ID")
                continue

            self.seen_event_ids.add(event.event_id)
            try:
                self.apply_event(event)
            except (ValueError, ArithmeticError) as error:
                self.result.errors.append(str(error))

            self.assess_fees_through(event.arrival_day)

            authorization_state = {
                auth_id: (authorization.status.value, authorization.remaining_hold)
                for auth_id, authorization in self.result.authorizations.items()
            }
            for day in range(event.arrival_day, DAYS + 1):
                authorizations_by_day[day] = dict(authorization_state)
                errors_by_day[day] = list(self.result.errors)

        self.calculate_interest()
        self.build_snapshots(authorizations_by_day, errors_by_day)
        return self.result

    def calculate_interest(self) -> None:
        for account in self.accounts.values():
            accruals = []

            for day in range(1, DAYS + 1):
                closing = self.balance(account.account_id, day)
                if closing > 0:
                    accrual = money(
                        closing * DAILY_INTEREST_RATE,
                        account.currency,
                    )
                else:
                    accrual = Decimal("0")

                self.result.daily_interest[(account.account_id, day)] = accrual
                accruals.append(accrual)

            total = money(sum(accruals, Decimal("0")), account.currency)
            if total:
                entry = LedgerEntry(
                    entry_id=f"INT-{account.account_id}-D6",
                    account_id=account.account_id,
                    amount=total,
                    value_date=6,
                    source_event_id=f"INT-{account.account_id}-D6",
                    description="Six-day interest capitalization",
                )
                self.result.entries.append(entry)
                self.result.interest_entries.append(entry)

    def build_snapshots(
        self,
        authorizations_by_day: dict[int, dict[str, tuple[str, Decimal]]],
        errors_by_day: dict[int, list[str]],
    ) -> None:
        for day in range(1, DAYS + 1):
            self.result.snapshots[day] = {}

            for account in self.accounts.values():
                ledger_balance = self.balance(account.account_id, day)
                available_balance = money(
                    ledger_balance - self.active_holds(account.account_id),
                    account.currency,
                )

                fees = sum(
                    (
                        fee.amount
                        for fee in self.result.fee_entries
                        if fee.account_id == account.account_id
                        and fee.value_date == day
                    ),
                    Decimal("0"),
                )

                self.result.snapshots[day][account.account_id] = {
                    "ledger": ledger_balance,
                    "available": available_balance,
                    "fees": fees,
                    "interest": self.result.daily_interest[
                        (account.account_id, day)
                    ],
                }

            self.result.snapshots[day]["_authorizations"] = authorizations_by_day.get(
                day, {}
            )
            self.result.snapshots[day]["_errors"] = errors_by_day.get(day, [])
