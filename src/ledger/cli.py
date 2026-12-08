from .engine import LedgerEngine
from .money import fmt
from .scenario import ACCOUNTS, EVENTS


def main() -> None:
    result = LedgerEngine(ACCOUNTS).replay(EVENTS)

    print("IN-MEMORY ACCOUNT LEDGER CORE - SIX DAY REPLAY")

    for day in range(1, 7):
        print()
        print(f"DAY {day}")

        for account in ACCOUNTS:
            row = result.snapshots[day][account.account_id]
            print(
                f" {account.account_id} {account.currency}: "
                f"closing={fmt(row['ledger'], account.currency)} "
                f"available={fmt(row['available'], account.currency)} "
                f"fee={fmt(row['fees'], account.currency)} "
                f"daily_interest={fmt(row['interest'], account.currency)}"
            )

        print(" Authorizations:")
        authorization_states = result.snapshots[day]["_authorizations"]
        if authorization_states:
            for auth_id, (status, hold) in authorization_states.items():
                print(
                    f"  {auth_id}: {status}, "
                    f"remaining_hold={hold}"
                )
        else:
            print("  (none)")

        print(" Errors:")
        errors = result.snapshots[day]["_errors"]
        if errors:
            for error in errors:
                print(f"  - {error}")
        else:
            print("  (none)")

    print()
    print("Capitalized interest at Day 6:")
    for entry in result.interest_entries:
        account = next(
            item for item in ACCOUNTS if item.account_id == entry.account_id
        )
        print(f" {entry.account_id}: {fmt(entry.amount, account.currency)}")


if __name__ == "__main__":
    main()
