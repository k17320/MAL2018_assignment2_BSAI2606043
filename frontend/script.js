// Same server as the page, so no CORS is needed. If the page is served from
// somewhere else, put the API address here, e.g. "http://127.0.0.1:5000"
const API = "";
const page = document.body.dataset.page;
const $ = (id) => document.getElementById(id);

// ---------- helpers ----------
function basic(email, password) {
  return "Basic " + btoa(unescape(encodeURIComponent(email + ":" + password)));
}
function me() { return JSON.parse(sessionStorage.getItem("me") || "null"); }

// Pop-up notice (green = success, red = error)
function msg(text, ok) {
  const t = document.createElement("div");
  t.className = "toast " + (ok ? "success" : "error");
  t.textContent = (ok ? "\u2714 " : "\u26A0 ") + text;
  document.body.appendChild(t);
  setTimeout(() => t.remove(), 3500);
}

// Send a request. The login is sent as Basic Auth with every request.
async function api(method, path, body, auth) {
  const headers = { "Accept": "application/json" };
  const login = auth || sessionStorage.getItem("auth");
  if (login) headers["Authorization"] = login;
  if (body !== undefined) headers["Content-Type"] = "application/json";

  let res;
  try {
    res = await fetch(API + path, {
      method, headers, body: body === undefined ? undefined : JSON.stringify(body)
    });
  } catch (e) {
    throw new Error("Could not reach the API.");
  }
  const data = await res.json().catch(() => null);
  if (!res.ok) throw new Error((data && data.error) || "Request failed (" + res.status + ")");
  return data;
}

// Build table cells / list items with textContent (never innerHTML)
function cell(row, text) { const td = document.createElement("td"); td.textContent = text ?? ""; row.appendChild(td); return td; }
function button(text, onClick) { const b = document.createElement("button"); b.type = "button"; b.textContent = text; b.addEventListener("click", onClick); return b; }

function logout() { sessionStorage.clear(); location.href = "index.html"; }

// Logged-in pages: check the session and draw the menu
function startSession() {
  const user = me();
  if (!user || !sessionStorage.getItem("auth")) { location.href = "index.html"; return null; }
  const nav = $("nav");
  const brand = document.createElement("strong"); brand.className = "brand"; brand.textContent = "Trail App";
  const space = document.createElement("span"); space.className = "space";
  const hello = document.createElement("span"); hello.className = "chip-user";
  hello.textContent = user.username + " (" + user.roleName + ")";
  const dash = document.createElement("a"); dash.href = "dashboard.html"; dash.textContent = "Dashboard";
  const mine = document.createElement("a"); mine.href = "profile.html"; mine.textContent = "My profile";
  nav.append(brand, dash, mine, space, hello, button("Logout", logout));
  return user;
}

// Log in with an email + password, remember them for this tab, go to the dashboard
async function signIn(email, password) {
  const auth = basic(email, password);
  const info = await api("GET", "/me", undefined, auth);
  if (!info.hasProfile) throw new Error("This account has no profile yet. Use Register.");
  sessionStorage.setItem("auth", auth);
  sessionStorage.setItem("me", JSON.stringify(info));
  location.href = "dashboard.html";
}

// ---------- pages ----------
if (page === "login") {
  $("loginForm").addEventListener("submit", async (e) => {
    e.preventDefault();
    try { await signIn($("email").value.trim(), $("password").value); }
    catch (err) { msg(err.message); }
  });
}

if (page === "register") {
  $("registerForm").addEventListener("submit", async (e) => {
    e.preventDefault();
    const email = $("email").value.trim(), password = $("password").value;
    try {
      await api("POST", "/profiles", { username: $("username").value.trim() }, basic(email, password));
      await signIn(email, password);
    } catch (err) { msg(err.message); }
  });
}

// Adverts and activity cards (for show only). Put your own picture links in img: "".
const ADS = [
  { title: "Coastal Cliff Walk", text: "5 km easy trail with sea views. Perfect for a relaxed weekend.", img: "image/cliffwalk.jpg" },
  { title: "Forest Hiking Loop", text: "A 12 km moderate loop through ancient woodland.", img: "image/hiking.png" },
  { title: "Sunrise Trail Run", text: "Start the day with a 6 km run on the heritage hill path.", img: "image/trailrunning.jpg" },
  { title: "Heritage Cycle Route", text: "20 km family-friendly ride past castles and gardens.", img: "image/cycleroute.jpg" }
];
const ACTIVITIES = [
  { name: "Hiking", text: "Explore hills and woodland.", img: "image/hiking1.png" },
  { name: "Walking", text: "Gentle paths for everyone.", img: "image/walking.jpg" },
  { name: "Running", text: "Fast trails and fresh air.", img: "image/running.png" },
  { name: "Cycling", text: "Scenic routes by bike.", img: "image/cycling.png" }
];

function picture(el, url) { el.style.backgroundImage = url ? "url('" + url + "')" : ""; }

function startAds() {
  let i = 0;
  const show = () => {
    const ad = ADS[i % ADS.length];
    $("adTitle").textContent = ad.title;
    $("adText").textContent = ad.text;
    picture($("ad"), ad.img);
    $("ad").classList.remove("fade"); void $("ad").offsetWidth; $("ad").classList.add("fade");
    i++;
  };
  show();
  setInterval(show, 4000);                 // change the advert every 4 seconds
}

function showActivities() {
  ACTIVITIES.forEach((a, n) => {
    const card = document.createElement("div"); card.className = "card c" + (n % 4);
    const thumb = document.createElement("div"); thumb.className = "thumb"; picture(thumb, a.img);
    const title = document.createElement("h3"); title.textContent = a.name;
    const text = document.createElement("p"); text.textContent = a.text;
    card.append(thumb, title, text);
    $("cards").appendChild(card);
  });
}

if (page === "dashboard") {
  const user = startSession();
  if (user) {
    $("welcome").textContent = "Welcome, " + user.username + "!";
    startAds();
    if (user.roleName === "Administrator") {
      $("userBox").hidden = true;
      $("adminBox").classList.add("show");
      document.querySelector(".stats").classList.add("show");
      loadAll();
    } else {
      showActivities();
      $("myProfileBtn").addEventListener("click", () => { location.href = "profile.html"; });
    }
  }
}

async function loadAll() {
  try {
    const list = await api("GET", "/profiles");
    const body = $("profilesBody");
    body.replaceChildren();
    $("statTotal").textContent = list.length;
    $("statAdmin").textContent = list.filter((p) => p.RoleName === "Administrator").length;
    $("statUser").textContent = list.filter((p) => p.RoleName !== "Administrator").length;
    list.forEach((p) => {
      const row = document.createElement("tr");
      cell(row, p.UserID);
      const who = cell(row, "");
      const av = document.createElement("span"); av.className = "avatar"; av.textContent = (p.Username || "?")[0].toUpperCase();
      who.append(av, " " + p.Username);
      cell(row, p.Email);
      const badge = document.createElement("span");
      badge.className = "badge " + (p.RoleName === "Administrator" ? "b-admin" : "b-user");
      badge.textContent = p.RoleName;
      cell(row, "").appendChild(badge);
      const actions = cell(row, "");
      const view = button("View / edit", () => { location.href = "profile.html?id=" + p.UserID; });
      const del = button("Delete", () => removeProfile(p.UserID, false));
      view.className = "btn btn-primary small"; del.className = "btn btn-danger small";
      actions.append(view, " ", del);
      body.appendChild(row);
    });
  } catch (err) { msg(err.message); }
}

async function removeProfile(id, isOwn) {
  if (!confirm("Delete profile " + id + " and all its data?")) return;
  try {
    await api("DELETE", "/profiles/" + id);
    if (isOwn) logout(); else if (page === "dashboard") loadAll(); else location.href = "dashboard.html";
  } catch (err) { msg(err.message); }
}

if (page === "profile") {
  const user = startSession();
  if (user) {
    const admin = user.roleName === "Administrator";
    const id = new URLSearchParams(location.search).get("id") || user.userId;
    if (admin) document.querySelectorAll(".admin").forEach((x) => x.classList.add("show"));
    loadProfile();

    async function loadProfile() {
      try {
        const p = await api("GET", "/profiles/" + id);
        $("userId").value = p.UserID;
        $("avatar").textContent = (p.Username || "?")[0].toUpperCase();
        $("headName").textContent = p.Username;
        $("headRole").textContent = p.RoleName;
        $("headRole").className = "badge " + (p.RoleName === "Administrator" ? "b-admin" : "b-user");
        $("username").value = p.Username ?? "";
        $("firstName").value = p.FirstName ?? "";
        $("lastName").value = p.LastName ?? "";
        $("dateOfBirth").value = p.DateOfBirth ?? "";
        $("bio").value = p.Bio ?? "";
        $("email").value = p.Email ?? "";
        $("roleId").value = p.RoleName === "Administrator" ? "1" : "2";
        $("location").value = [p.City, p.Region, p.Country].filter(Boolean).join(", ");
        fillList("trails", p.savedTrails.map((t) => "Trail " + t.TrailID + " (saved " + t.SavedDate + ")"));
        await drawChoices(p.preferredActivities.map((a) => a.ActivityTypeID));
        if (admin) loadLog();
      } catch (err) { msg(err.message); }
    }

    $("profileForm").addEventListener("submit", async (e) => {
      e.preventDefault();
      const data = {};
      ["username", "firstName", "lastName", "dateOfBirth", "bio"].forEach((f) => {
        if ($(f).value.trim() !== "") data[f] = $(f).value.trim();
      });
      if (admin) { data.email = $("email").value.trim(); data.roleId = Number($("roleId").value); }
      try {
        await api("PUT", "/profiles/" + id, data);
        msg("Profile updated successfully!", true);
        if (Number(id) === user.userId) { user.username = data.username || user.username; sessionStorage.setItem("me", JSON.stringify(user)); }
        loadProfile();
      } catch (err) { msg(err.message); }
    });

    $("deleteBtn").addEventListener("click", () => removeProfile(id, Number(id) === user.userId));

    // Tick boxes for the preferred activities
    let activityTypes = null;
    async function drawChoices(chosen) {
      activityTypes = activityTypes || await api("GET", "/activities");
      const box = $("activityBox");
      box.replaceChildren();
      activityTypes.forEach((a) => {
        const label = document.createElement("label");
        const tick = document.createElement("input");
        tick.type = "checkbox"; tick.value = a.ActivityTypeID; tick.checked = chosen.includes(a.ActivityTypeID);
        label.append(tick, " " + a.ActivityName);
        box.appendChild(label);
      });
    }

    $("saveActivities").addEventListener("click", async () => {
      const ids = [...document.querySelectorAll("#activityBox input:checked")].map((x) => Number(x.value));
      try {
        await api("PUT", "/profiles/" + id + "/activities", { activityTypeIds: ids });
        msg("Preferred activities updated successfully!", true);
      } catch (err) { msg(err.message); }
    });

    async function loadLog() {
      try {
        const rows = await api("GET", "/profiles/" + id + "/log");
        const body = $("logBody");
        body.replaceChildren();
        rows.forEach((r) => {
          const row = document.createElement("tr");
          cell(row, r.LoggedAt); cell(row, r.Action); cell(row, r.PerformedBy); cell(row, r.Username);
          body.appendChild(row);
        });
      } catch (err) { msg(err.message); }
    }
  }
}

function fillList(listId, items) {
  const ul = $(listId);
  ul.replaceChildren();
  if (items.length === 0) items = ["None"];
  items.forEach((text) => { const li = document.createElement("li"); li.textContent = text; ul.appendChild(li); });
}

// Pop-up that asks the user to confirm. Gives back true (Yes) or false (Cancel).
function confirmBox(title, text, yesText) {
  return new Promise((resolve) => {
    const overlay = document.createElement("div"); overlay.className = "overlay";
    const box = document.createElement("div"); box.className = "dialog";
    const h = document.createElement("h2"); h.textContent = title;
    const p = document.createElement("p"); p.textContent = text;
    const row = document.createElement("div"); row.className = "buttons";

    const onKey = (e) => { if (e.key === "Escape") close(false); };
    const close = (answer) => {
      document.removeEventListener("keydown", onKey);
      overlay.remove();
      resolve(answer);
    };

    const no = button("Cancel", () => close(false)); no.className = "btn btn-primary";
    const yes = button(yesText, () => close(true)); yes.className = "btn btn-danger";
    row.append(no, yes);
    box.append(h, p, row);
    overlay.appendChild(box);
    overlay.addEventListener("click", (e) => { if (e.target === overlay) close(false); });
    document.addEventListener("keydown", onKey);
    document.body.appendChild(overlay);
    no.focus();                              // the safe choice is selected first
  });
}

async function removeProfile(id, isOwn) {
  const text = isOwn
    ? "Your profile and all its saved data will be deleted. This cannot be undone."
    : "Profile " + id + " and all its saved data will be deleted. This cannot be undone.";
  if (!(await confirmBox("Delete profile?", text, "Yes, delete"))) return;

  try {
    await api("DELETE", "/profiles/" + id);
    if (isOwn) logout();
    else if (page === "dashboard") { msg("Profile deleted successfully!", true); loadAll(); }
    else location.href = "dashboard.html";
  } catch (err) { msg(err.message); }
}

// Eye button: show or hide the password
document.querySelectorAll(".eye").forEach((b) => b.addEventListener("click", () => {
  const input = b.previousElementSibling;
  input.type = input.type === "password" ? "text" : "password";
  b.textContent = input.type === "password" ? "\uD83D\uDC41" : "\uD83D\uDE48";
}));