def minimum_transfers(nets):
    """
    nets: {participant_id: net_paise}
    Returns a list of {"from": id, "to": id, "amount_paise": int}
    """
    creditors = [[pid, net] for pid, net in nets.items() if net > 0]
    debtors = [[pid, -net] for pid, net in nets.items() if net < 0]

    transfers = []
    while creditors and debtors:
        creditors.sort(key=lambda x: x[1], reverse=True)
        debtors.sort(key=lambda x: x[1], reverse=True)

        creditor = creditors[0]
        debtor = debtors[0]
        amount = min(creditor[1], debtor[1])

        transfers.append({"from": debtor[0], "to": creditor[0], "amount_paise": amount})

        creditor[1] -= amount
        debtor[1] -= amount

        if creditor[1] == 0:
            creditors.pop(0)
        if debtor[1] == 0:
            debtors.pop(0)

    return transfers