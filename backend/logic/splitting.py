from decimal import Decimal, ROUND_HALF_UP


def split_equal(total_paise, participant_ids):
    """Split total_paise among participant_ids with no paisa lost or created."""
    n = len(participant_ids)
    if n == 0:
        raise ValueError("At least one participant is required")
    if total_paise <= 0:
        raise ValueError("Amount must be greater than zero")

    base, remainder = divmod(total_paise, n)

    shares = {}
    for index, pid in enumerate(participant_ids):
        shares[pid] = base + (1 if index < remainder else 0)
    return shares


def calculate_tax(base_paise, gst_percent):
    """Tax on one item, rounded to the nearest paisa."""
    tax = Decimal(base_paise) * Decimal(str(gst_percent)) / Decimal(100)
    return int(tax.quantize(Decimal("1"), rounding=ROUND_HALF_UP))


def split_itemized(items):
    """
    items: list of dicts like
      {"base_paise": 60000, "gst_percent": 5, "assignees": [1, 2, 3]}
    Returns (shares, total_paise).
    """
    shares = {}
    total = 0
    for item in items:
        tax = calculate_tax(item["base_paise"], item["gst_percent"])
        item_total = item["base_paise"] + tax
        total += item_total

        item_shares = split_equal(item_total, item["assignees"])
        for pid, amount in item_shares.items():
            shares[pid] = shares.get(pid, 0) + amount
    return shares, total