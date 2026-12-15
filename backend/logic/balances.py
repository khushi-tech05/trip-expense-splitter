def calculate_balances(participant_ids, expenses, settlements=None):
    """
    expenses: list of {"paid_by": id, "total_paise": int, "shares": {id: paise}}
    settlements: list of {"from": id, "to": id, "amount_paise": int}
    Returns {id: {"paid": ..., "share": ..., "net": ...}}
    """
    result = {pid: {"paid": 0, "share": 0, "net": 0} for pid in participant_ids}

    for expense in expenses:
        result[expense["paid_by"]]["paid"] += expense["total_paise"]
        for pid, share in expense["shares"].items():
            result[pid]["share"] += share

    for pid in result:
        result[pid]["net"] = result[pid]["paid"] - result[pid]["share"]

    for s in settlements or []:
        result[s["from"]]["net"] += s["amount_paise"]
        result[s["to"]]["net"] -= s["amount_paise"]

    return result