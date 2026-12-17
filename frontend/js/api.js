async function api(path, method = "GET", body = null) {
  const options = { method: method, headers: {} };
  if (body) {
    options.headers["Content-Type"] = "application/json";
    options.body = JSON.stringify(body);
  }
  const res = await fetch("/api" + path, options);
  const data = await res.json().catch(() => null);
  if (!res.ok) {
    let message = "Something went wrong";
    if (data && typeof data.detail === "string") message = data.detail;
    else if (data && Array.isArray(data.detail)) message = data.detail.map((d) => d.msg).join(", ");
    throw new Error(message);
  }
  return data;
}

// "100.50" (rupees, typed by the user) -> 10050 (paise). Strict: only digits and max 2 decimals.
function toPaise(text) {
  const s = String(text).trim();
  if (!/^\d+(\.\d{1,2})?$/.test(s)) return null;
  const parts = s.split(".");
  const rupees = parseInt(parts[0], 10);
  const paise = parseInt((parts[1] || "").padEnd(2, "0"), 10);
  return rupees * 100 + paise;
}

// 10050 -> "₹100.50"
function formatMoney(paise) {
  const sign = paise < 0 ? "-" : "";
  const value = Math.abs(paise) / 100;
  return sign + "₹" + value.toLocaleString("en-IN", { minimumFractionDigits: 2, maximumFractionDigits: 2 });
}

// Stops names like <script> from being run as code when we put text into the page
function escapeHtml(text) {
  return String(text)
    .replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;").replace(/'/g, "&#39;");
}