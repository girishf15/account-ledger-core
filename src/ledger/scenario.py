from decimal import Decimal

from .models import Account, Event, EventType


ACCOUNTS = [
    Account("ACC-001", "AED", Decimal("0.00")),
    Account("ACC-002", "BHD", Decimal("0.000")),
]


EVENTS = [
    Event("E1", 1, EventType.CREDIT, "ACC-001", Decimal("1200.00"), 1),
    Event("E2", 1, EventType.DEBIT, "ACC-001", Decimal("950.00"), 1),
    Event("E3", 2, EventType.AUTHORIZATION, "ACC-001", Decimal("200.00"), 2, "Auth-A"),
    Event("E4", 3, EventType.CREDIT, "ACC-001", Decimal("400.00"), 3),
    Event("E5", 4, EventType.SETTLEMENT, "ACC-001", Decimal("185.00"), 4, "Auth-A"),
    Event("E6", 4, EventType.SETTLEMENT, "ACC-001", Decimal("180.00"), 4, "Auth-Z"),
    Event("E7", 5, EventType.DEBIT, "ACC-001", Decimal("620.00"), 2),
    Event("E8", 5, EventType.AUTHORIZATION, "ACC-001", Decimal("90.00"), 5, "Auth-B"),
    Event("E9", 6, EventType.REVERSAL, "ACC-001", None, 2, reverses_event_id="E7"),
    Event("E10", 5, EventType.CREDIT, "ACC-002", Decimal("10.000"), 5, instalments=3),
]
