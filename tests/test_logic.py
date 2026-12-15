from backend.logic.splitting import split_equal, split_itemized
from backend.logic.balances import calculate_balances
from backend.logic.settle import minimum_transfers

AARAV, BHAVYA, CHARAN, DIYA = 1, 2, 3, 4
EVERYONE = [AARAV, BHAVYA, CHARAN, DIYA]


def test_odd_split_loses_no_paisa():
    shares = split_equal(10000, [1, 2, 3])
    assert sorted(shares.values()) == [3333, 3333, 3334]
    assert sum(shares.values()) == 10000


def test_itemized_restaurant_bill():
    items = [
        {"base_paise": 60000, "gst_percent": 5, "assignees": [AARAV, BHAVYA, CHARAN]},
        {"base_paise": 40000, "gst_percent": 18, "assignees": [DIYA]},
        {"base_paise": 800, "gst_percent": 0, "assignees": EVERYONE},
    ]
    shares, total = split_itemized(items)
    assert total == 111000
    assert shares == {AARAV: 21200, BHAVYA: 21200, CHARAN: 21200, DIYA: 47400}


def build_pdf_expenses():
    items = [
        {"base_paise": 60000, "gst_percent": 5, "assignees": [AARAV, BHAVYA, CHARAN]},
        {"base_paise": 40000, "gst_percent": 18, "assignees": [DIYA]},
        {"base_paise": 800, "gst_percent": 0, "assignees": EVERYONE},
    ]
    bill_shares, bill_total = split_itemized(items)
    return [
        {"paid_by": AARAV, "total_paise": 40000, "shares": split_equal(40000, EVERYONE)},
        {"paid_by": BHAVYA, "total_paise": 90000, "shares": split_equal(90000, [BHAVYA, CHARAN, DIYA])},
        {"paid_by": CHARAN, "total_paise": bill_total, "shares": bill_shares},
    ]


def test_pdf_net_balances():
    balances = calculate_balances(EVERYONE, build_pdf_expenses())
    assert balances[AARAV]["net"] == 8800
    assert balances[BHAVYA]["net"] == 28800
    assert balances[CHARAN]["net"] == 49800
    assert balances[DIYA]["net"] == -87400
    assert sum(b["net"] for b in balances.values()) == 0


def test_pdf_minimum_transfers():
    balances = calculate_balances(EVERYONE, build_pdf_expenses())
    nets = {pid: b["net"] for pid, b in balances.items()}
    transfers = minimum_transfers(nets)
    assert len(transfers) == 3
    assert all(t["from"] == DIYA for t in transfers)
    assert sum(t["amount_paise"] for t in transfers) == 87400


def test_settlement_reduces_debt():
    expenses = build_pdf_expenses()
    settlements = [{"from": DIYA, "to": CHARAN, "amount_paise": 49800}]
    balances = calculate_balances(EVERYONE, expenses, settlements)
    assert balances[CHARAN]["net"] == 0
    assert balances[DIYA]["net"] == -37600