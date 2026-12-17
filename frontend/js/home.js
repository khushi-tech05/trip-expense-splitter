const friendsBox = document.getElementById("friends");

function addFriendInput() {
  const input = document.createElement("input");
  input.type = "text";
  input.className = "friend-input";
  input.placeholder = "Friend's name";
  input.maxLength = 50;
  friendsBox.appendChild(input);
}
addFriendInput();
addFriendInput();

document.getElementById("add-friend").addEventListener("click", addFriendInput);

document.getElementById("create-form").addEventListener("submit", async (event) => {
  event.preventDefault();
  const errorBox = document.getElementById("create-error");
  errorBox.textContent = "";
  const name = document.getElementById("trip-name").value.trim();
  const names = Array.from(document.querySelectorAll(".friend-input"))
    .map((input) => input.value.trim())
    .filter((value) => value !== "");
  try {
    const trip = await api("/trips", "POST", { name: name, participants: names });
    window.location.href = "/trip.html?code=" + trip.share_code;
  } catch (err) {
    errorBox.textContent = err.message;
  }
});

document.getElementById("open-form").addEventListener("submit", async (event) => {
  event.preventDefault();
  const errorBox = document.getElementById("open-error");
  errorBox.textContent = "";
  const code = document.getElementById("code").value.trim().toUpperCase();
  try {
    await api("/trips/" + encodeURIComponent(code));
    window.location.href = "/trip.html?code=" + encodeURIComponent(code);
  } catch (err) {
    errorBox.textContent = err.message;
  }
});