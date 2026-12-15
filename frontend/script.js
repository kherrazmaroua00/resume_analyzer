// ---------- Elements
const $ = (id) => document.getElementById(id);
const form = $("form"), fileInput = $("file"), fileLabel = $("file-label"), drop = $("drop");
const btn = $("btn"), errorEl = $("error"), loading = $("loading"), report = $("report");

// ---------- Helpers
const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) =>
  ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));

// Score -> color name
const colorOf = (s) => (s >= 80 ? "green" : s >= 65 ? "blue" : s >= 45 ? "amber" : "red");
const HEX = { green: "#2e7a4f", blue: "#2d4a7a", amber: "#c08a2e", red: "#b3332f" };

// Score -> rank
function rankOf(s) {
  if (s >= 80) return { letter: "A", label: "Excellent" };
  if (s >= 65) return { letter: "B", label: "Good" };
  if (s >= 45) return { letter: "C", label: "Average" };
  return { letter: "D", label: "Needs work" };
}

// ---------- File picking (click or drag & drop)
function showFile() {
  const f = fileInput.files[0];
  fileLabel.textContent = f ? f.name : "Choose a PDF";
  $("file-hint").textContent = f ? "Click to change the file" : "or drag it here";
  drop.classList.toggle("has-file", !!f);
}
fileInput.addEventListener("change", showFile);
drop.addEventListener("dragover", (e) => { e.preventDefault(); drop.classList.add("over"); });
drop.addEventListener("dragleave", () => drop.classList.remove("over"));
drop.addEventListener("drop", (e) => {
  e.preventDefault();
  drop.classList.remove("over");
  if (e.dataTransfer.files.length) { fileInput.files = e.dataTransfer.files; showFile(); }
});

// ---------- Loading steps animation
let stepTimer;
function startLoading() {
  loading.hidden = false;
  const steps = [...loading.querySelectorAll("li")];
  steps.forEach((li) => li.className = "");
  let i = 0;
  steps[0].className = "active";
  stepTimer = setInterval(() => {
    if (i < steps.length - 1) { steps[i].className = "done"; i++; steps[i].className = "active"; }
  }, 4000);
}
function stopLoading() { clearInterval(stepTimer); loading.hidden = true; }

// ---------- Submit
form.addEventListener("submit", async (e) => {
  e.preventDefault();
  errorEl.hidden = true;
  const file = fileInput.files[0];
  if (!file) { errorEl.textContent = "Please choose a PDF first."; errorEl.hidden = false; return; }

  const data = new FormData();
  data.append("file", file);
  data.append("job_description", $("job").value);

  btn.disabled = true;
  report.hidden = true;
  form.hidden = true;
  startLoading();

  try {
    const res = await fetch("/api/analyze", { method: "POST", body: data });
    const json = await res.json();
    if (!res.ok) throw new Error(json.detail || "Something went wrong.");
    stopLoading();
    renderReport(json.analysis);
  } catch (err) {
    stopLoading();
    form.hidden = false;
    errorEl.textContent = err.message;
    errorEl.hidden = false;
  } finally {
    btn.disabled = false;
  }
});

// ---------- Report
function renderReport(a) {
  const score = a.overall_score;
  const color = colorOf(score);
  const rank = rankOf(score);
  const R = 56, C = 2 * Math.PI * R;
  let d = 0; // reveal delay counter

  const bars = a.category_scores.map((c) => `
    <div class="bar-row">
      <div class="label"><span>${esc(c.name)}</span><span class="c-${colorOf(c.score)}">${c.score}</span></div>
      <div class="bar-bg"><div class="bar-fill" data-w="${c.score}" style="background:${HEX[colorOf(c.score)]}"></div></div>
    </div>`).join("");

  const item = (x, kind) => `
    <div class="item ${kind}">
      <div><b>${esc(x.title)}</b><p>${esc(x.detail)}</p></div>
    </div>`;

  const chips = (list, kind) => list.map((s, i) =>
    `<span class="chip ${kind}" style="--i:${i}">${esc(s)}</span>`).join("");

  const job = a.job_match ? `
    <div class="card reveal" style="--d:${++d}">
      <h2>Job match</h2>
      <div class="match-head">
        <span class="pct c-${colorOf(a.job_match.match_score)}">${a.job_match.match_score}%</span>
        <div class="bar-bg"><div class="bar-fill" data-w="${a.job_match.match_score}" style="background:${HEX[colorOf(a.job_match.match_score)]}"></div></div>
      </div>
      <p class="verdict">${esc(a.job_match.verdict)}</p>
      ${a.job_match.matched.length ? `<div class="sub">Requirements met</div><div class="chips">${chips(a.job_match.matched, "have")}</div>` : ""}
      ${a.job_match.missing.length ? `<div class="sub">Requirements missing</div><div class="chips">${chips(a.job_match.missing, "need")}</div>` : ""}
    </div>` : "";

  report.innerHTML = `
    <div class="card hero reveal" style="--d:${d}">
      <div class="ring">
        <svg width="132" height="132">
          <circle class="track" cx="66" cy="66" r="${R}" fill="none" stroke-width="7"/>
          <circle class="bar" cx="66" cy="66" r="${R}" fill="none" stroke-width="7"
            stroke="${HEX[color]}" stroke-dasharray="${C}" stroke-dashoffset="${C}"/>
        </svg>
        <div class="num"><div><b class="c-${color}" id="score-num">0</b><small>out of 100</small></div></div>
      </div>
      <div>
        <h3>${esc(a.candidate_name)}</h3>
        <p class="role">${a.target_role ? "Best fit: " + esc(a.target_role) : ""}</p>
        <div class="rank c-${color}"><span class="letter">${rank.letter}</span> ${rank.label}</div>
        <p class="summary">${esc(a.summary)}</p>
      </div>
    </div>

    ${job}

    <div class="card reveal" style="--d:${++d}">
      <h2>Score breakdown</h2>
      <div class="bars">${bars}</div>
    </div>

    <div class="grid-2">
      <div class="card good-card reveal" style="--d:${++d}">
        <h2>Strengths</h2>
        <div class="items">${a.strengths.map((x) => item(x, "good")).join("")}</div>
      </div>
      <div class="card bad-card reveal" style="--d:${++d}">
        <h2>Weaknesses</h2>
        <div class="items">${a.weaknesses.map((x) => item(x, "bad")).join("")}</div>
      </div>
    </div>

    <div class="card reveal" style="--d:${++d}">
      <h2>Skills</h2>
      <div class="sub">Already on the resume</div>
      <div class="chips">${chips(a.skills_present, "have")}</div>
      <div class="sub">Worth adding</div>
      <div class="chips">${chips(a.skills_to_add, "need")}</div>
    </div>

    <div class="card reveal" style="--d:${++d}">
      <h2>Recommended courses</h2>
      <div class="courses">${a.courses.map((c, i) => `
        <div class="course">
          <div class="n">${i + 1}</div>
          <div><b>${esc(c.name)}<span class="platform">, ${esc(c.platform)}</span></b><p>${esc(c.why)}</p></div>
        </div>`).join("")}
      </div>
    </div>

    <button class="again reveal" style="--d:${++d}" id="again">Analyze another resume</button>
    <p class="footer-note">This review is generated by AI. Treat it as advice, not a final judgment.</p>
  `;
  report.hidden = false;
  window.scrollTo({ top: 0, behavior: "smooth" });

  // Animate: ring, counting number, bars
  requestAnimationFrame(() => setTimeout(() => {
    report.querySelector(".ring .bar").style.strokeDashoffset = C * (1 - score / 100);
    report.querySelectorAll(".bar-fill").forEach((b) => (b.style.width = b.dataset.w + "%"));
  }, 150));
  countUp($("score-num"), score, 1500);

  $("again").onclick = () => {
    report.hidden = true;
    form.hidden = false;
    fileInput.value = "";
    showFile();
    window.scrollTo({ top: 0, behavior: "smooth" });
  };
}

function countUp(el, target, ms) {
  const start = performance.now();
  const tick = (now) => {
    const p = Math.min((now - start) / ms, 1);
    el.textContent = Math.round(target * (1 - Math.pow(1 - p, 3)));
    if (p < 1) requestAnimationFrame(tick);
  };
  requestAnimationFrame(tick);
}
