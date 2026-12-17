const params = new URLSearchParams(window.location.search);
const code = (params.get("code") || "").toUpperCase();
let trip = null;

function $(id) {
  return document.getElementById(id);
}

async function init() {
  if (!code) {
    window.location.href = "/";
    return;
  }
  try {
    trip = await api("/trips/" + encodeURIComponent(code));
  } catch (err) {
    document.body.innerHTML = '<p class="center">Trip not found. <a href="/">Go home</a></p>';
    return;
  }
  $("trip-name").textContent = trip.name;
  $("trip-code").textContent = code;
  document.title = trip.name + " - Expense Splitter";

  $("paid-by").innerHTML = trip.participants
    .map((p) => `<option value="${p.id}">${escapeHtml(p.name)}</option>`)
    .join("");
  $("subset-people").innerHTML = trip.participants
    .map((p) => `<label class="chip"><input type="checkbox" class="subset-who" value="${p.id}"> ${escapeHtml(p.name)}</label>`)
    .join("");
  addItemRow();
  await refreshAll();
}

async function refreshAll() {
  const [balances, settlements, expenses] = await Promise.all([
    api(`/trips/${code}/balances`),
    api(`/trips/${code}/settlements`),
    api(`/trips/${code}/expenses`),
  ]);
  renderBalances(balances);
  renderSettlements(settlements);
  renderHistory(expenses);
}

/* ---------- Balances ---------- */
function renderBalances(data) {
  $("total").textContent = formatMoney(data.total_paise);
  $("balances-body").innerHTML = data.balances
    .map((b) => {
      let status = "Settled";
      let css = "";
      if (b.net > 0) { status = "Gets back " + formatMoney(b.net); css = "pos"; }
      if (b.net < 0) { status = "Owes " + formatMoney(-b.net); css = "neg"; }
      return `<tr>
        <td>${escapeHtml(b.name)}</td>
        <td>${formatMoney(b.paid)}</td>
        <td>${formatMoney(b.share)}</td>
        <td class="${css}">${status}</td>
      </tr>`;
    })
    .join("");
}

/* ---------- Settle up ---------- */
function renderSettlements(data) {
  if (data.suggested.length === 0) {
    $("suggested").innerHTML = '<li class="empty">Everyone is settled up 🎉</li>';
  } else {
    $("suggested").innerHTML = data.suggested
      .map((t) => `<li>
        <span><strong>${escapeHtml(t.from_name)}</strong> pays <strong>${escapeHtml(t.to_name)}</strong> ${formatMoney(t.amount_paise)}</span>
        <span class="actions">
          <button class="btn small" data-action="paid" data-from="${t.from}" data-to="${t.to}" data-amount="${t.amount_paise}">Mark paid</button>
          <button class="btn small secondary" data-action="upi" data-name="${escapeHtml(t.to_name)}" data-amount="${t.amount_paise}">UPI link</button>
        </span>
      </li>`)
      .join("");
  }
  if (data.recorded.length === 0) {
    $("recorded").innerHTML = '<li class="empty">No payments recorded yet</li>';
  } else {
    $("recorded").innerHTML = data.recorded
      .map((r) => `<li><span>${escapeHtml(r.from_name)} paid ${escapeHtml(r.to_name)} ${formatMoney(r.amount_paise)}</span>
        <span class="muted">${new Date(r.created_at).toLocaleString("en-IN")}</span></li>`)
      .join("");
  }
}

$("suggested").addEventListener("click", async (event) => {
  const btn = event.target.closest("button");
  if (!btn) return;
  const amount = Number(btn.dataset.amount);
  if (btn.dataset.action === "paid") {
    const input = prompt("Amount paid in ₹ (lower it for a partial payment):", (amount / 100).toFixed(2));
    if (input === null) return;
    const paise = toPaise(input);
    if (!paise) { alert("Enter a valid amount like 250 or 250.50"); return; }
    try {
      await api(`/trips/${code}/settlements`, "POST", {
        from_participant: Number(btn.dataset.from),
        to_participant: Number(btn.dataset.to),
        amount_paise: paise,
      });
      await refreshAll();
    } catch (err) {
      alert(err.message);
    }
  }
  if (btn.dataset.action === "upi") {
    const upiId = prompt("Enter " + btn.dataset.name + "'s UPI ID (for example name@okaxis):");
    if (!upiId) return;
    const link = "upi://pay?pa=" + encodeURIComponent(upiId.trim()) +
      "&pn=" + encodeURIComponent(btn.dataset.name) +
      "&am=" + (amount / 100).toFixed(2) + "&cu=INR";
    window.location.href = link;
  }
});

/* ---------- Add expense form ---------- */
function toggleSections() {
  const split = document.querySelector('input[name="split"]:checked').value;
  $("amount-box").classList.toggle("hidden", split === "itemized");
  $("subset-box").classList.toggle("hidden", split !== "subset");
  $("itemized-box").classList.toggle("hidden", split !== "itemized");
}
document.querySelectorAll('input[name="split"]').forEach((r) => r.addEventListener("change", toggleSections));

function addItemRow() {
  const row = document.createElement("div");
  row.className = "item-row";
  const who = trip.participants
    .map((p) => `<label class="chip"><input type="checkbox" class="item-who" value="${p.id}" checked> ${escapeHtml(p.name)}</label>`)
    .join("");
  row.innerHTML = `
    <div class="item-fields">
      <input class="item-name" type="text" maxlength="100" placeholder="Item (e.g. Thukpa)">
      <input class="item-price" type="text" inputmode="decimal" placeholder="Price ₹ before GST">
      <input class="item-gst" type="number" min="0" max="100" step="0.01" value="0" placeholder="GST %">
    </div>
    <div class="chips">${who}</div>
    <button type="button" class="btn small danger remove-item">Remove item</button>`;
  $("items").appendChild(row);
}
$("add-item").addEventListener("click", addItemRow);
$("items").addEventListener("click", (event) => {
  if (event.target.classList.contains("remove-item") && document.querySelectorAll(".item-row").length > 1) {
    event.target.closest(".item-row").remove();
  }
});

function showFormError(message) {
  $("form-error").textContent = message;
}

$("expense-form").addEventListener("submit", async (event) => {
  event.preventDefault();
  showFormError("");
  const split = document.querySelector('input[name="split"]:checked').value;
  const body = {
    title: $("title").value.trim(),
    paid_by: Number($("paid-by").value),
    split_type: split,
  };

  if (split === "itemized") {
    const items = [];
    for (const row of document.querySelectorAll(".item-row")) {
      const name = row.querySelector(".item-name").value.trim();
      const price = toPaise(row.querySelector(".item-price").value);
      const gst = Number(row.querySelector(".item-gst").value || 0);
      const assignees = Array.from(row.querySelectorAll(".item-who:checked")).map((c) => Number(c.value));
      if (!name || !price || assignees.length === 0 || isNaN(gst) || gst < 0 || gst > 100) {
        showFormError("Each item needs a name, a valid price, GST between 0 and 100, and at least one person.");
        return;
      }
      items.push({ name: name, base_paise: price, gst_percent: gst, assignees: assignees });
    }
    body.items = items;
  } else {
    const paise = toPaise($("amount").value);
    if (!paise) {
      showFormError("Enter a valid amount like 400 or 99.50");
      return;
    }
    body.total_paise = paise;
    if (split === "subset") {
      const ids = Array.from(document.querySelectorAll(".subset-who:checked")).map((c) => Number(c.value));
      if (ids.length === 0) {
        showFormError("Select at least one friend who shared this.");
        return;
      }
      body.participant_ids = ids;
    }
  }

  try {
    await api(`/trips/${code}/expenses`, "POST", body);
    $("expense-form").reset();
    $("items").innerHTML = "";
    addItemRow();
    toggleSections();
    await refreshAll();
  } catch (err) {
    showFormError(err.message);
  }
});

/* ---------- History ---------- */
function renderHistory(expenses) {
  if (expenses.length === 0) {
    $("history").innerHTML = '<p class="empty">No expenses yet. Add your first one above.</p>';
    return;
  }
  $("history").innerHTML = expenses
    .map((e) => {
      const shares = e.shares
        .map((s) => `<li>${escapeHtml(s.name)}: ${formatMoney(s.share_paise)}</li>`)
        .join("");
      const items = e.items.length
        ? "<p class='label'>Items</p><ul>" +
          e.items.map((i) => `<li>${escapeHtml(i.name)}: ${formatMoney(i.base_paise)} + ${i.gst_percent}% GST</li>`).join("") +
          "</ul>"
        : "";
      return `<article class="expense">
        <div class="expense-head">
          <div>
            <strong>${escapeHtml(e.title)}</strong>
            <span class="badge">${e.split_type}</span>
            <p class="muted">Paid by ${escapeHtml(e.paid_by_name)} • ${new Date(e.created_at).toLocaleString("en-IN")}</p>
          </div>
          <div class="expense-total">${formatMoney(e.total_paise)}</div>
        </div>
        <details><summary>Who owes what for this</summary>
          <ul>${shares}</ul>${items}
        </details>
        <button class="btn small danger" data-delete="${e.id}">Delete</button>
      </article>`;
    })
    .join("");
}

$("history").addEventListener("click", async (event) => {
  const id = event.target.dataset.delete;
  if (!id) return;
  if (!confirm("Delete this expense? Balances will be recalculated.")) return;
  try {
    await api(`/trips/${code}/expenses/${id}`, "DELETE");
    await refreshAll();
  } catch (err) {
    alert(err.message);
  }
});

$("copy-link").addEventListener("click", async () => {
  try {
    await navigator.clipboard.writeText(window.location.href);
    $("copy-link").textContent = "Copied!";
    setTimeout(() => ($("copy-link").textContent = "Copy link"), 1500);
  } catch (err) {
    prompt("Copy this link:", window.location.href);
  }
});

init();