/* =========================================================
   My medicines: the list a person takes, kept in this browser,
   checked against each other by the server's fixed list of known
   clashes (no AI). Loaded after script.js and uses its helpers.
   ========================================================= */

const MAX_MEDS = 20;
const LEVELS = {
    avoid: { title: "Don’t take together", icon: "stop" },
    doctor: { title: "Ask your doctor first", icon: "alert" },
    timing: { title: "Take at different times", icon: "clock" },
};
const UNSURE = {
    no_ingredients: "We don’t have this medicine’s ingredients.",
    missing: "It has another ingredient we don’t have.",
    varies: "Makers sell different ingredients under this name.",
    applied: "Creams, drops and other applied medicines are only checked for a repeated ingredient.",
    ai: "Its ingredients were written by AI and may be wrong.",
    by_name: "We only know its name, not all that is in it.",
};

function unsureBox(list) {
    const main = list.filter((u) => u.reason !== "two_only"), two = list.filter((u) => u.reason === "two_only");
    return (main.length ? `
        <div class="note note-block"><b>Couldn’t check fully</b><ul>${main.map((u) =>
            `<li><span data-no-i18n>${esc(u.name)}</span>: <span>${UNSURE[u.reason] || UNSURE.no_ingredients}</span></li>`).join("")}</ul></div>` : "")
        + (two.length ? `<div class="note note-block"><b>Check these packs for a third ingredient</b>
            <p>We can list only two ingredients for these, so a clash could be missed:</p>
            <ul data-no-i18n>${two.map((u) => `<li>${esc(u.name)}</li>`).join("")}</ul></div>` : "");
}

const mine = {
    list: load("khurakh.meds", []),
    has: (name) => mine.list.some((m) => m.name.toLowerCase() === name.toLowerCase()),
    save() {
        save("khurakh.meds", mine.list);
        $$("[data-meds-count]").forEach((b) => { b.textContent = mine.list.length; b.hidden = !mine.list.length; });
    },
};
if (!Array.isArray(mine.list)) mine.list = [];

function toggleMine(med) {
    if (mine.has(med.name)) {
        mine.list = mine.list.filter((m) => m.name.toLowerCase() !== med.name.toLowerCase());
        toast(`Removed ${titleCase(med.name)} from My medicines`);
    } else {
        if (mine.list.length >= MAX_MEDS) { toast(`You can save up to ${MAX_MEDS} medicines`); return; }
        mine.list.push(med);  // the whole entry, so its page opens without internet
        toast(`Added ${titleCase(med.name)} to My medicines`);
    }
    mine.save();
}

const askInteractions = (meds) => api("/interactions", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ medicines: meds.map((m) => ({ name: m.name.slice(0, 200), composition: clean(m.composition).slice(0, 500) })) }),
});

const inLang = (item, field) => (LANG === "hi" && item[`${field}_hi`]) || item[field];
const sourceLink = (url) => /^https:\/\//.test(url || "") ? ` <a class="link" href="${esc(url)}" target="_blank" rel="noopener">Source</a>` : "";

function clashCard(c) {
    const level = LEVELS[c.level] || LEVELS.doctor;
    return `
    <article class="clash clash-${esc(c.level)}">
        <span class="clash-icon" aria-hidden="true">${icon(level.icon, 24)}</span>
        <div>
            <p class="clash-level">${level.title}</p>
            <h3 data-no-i18n>${c.medicines.map(esc).join(" + ")}</h3>
            <p>${esc(inLang(c, "text"))}${sourceLink(c.source)}</p>
        </div>
    </article>`;
}

const DONT_STOP = `<div class="note"><span>${icon("phone", 20)}</span><span>Don’t stop a prescribed medicine on your own. Call your doctor or pharmacist and tell them about this.</span></div>`;

/* ---------------- the page ---------------- */
function openMine() {
    renderMine();
    $("[data-med-options]").innerHTML = "";
}

function renderMine() {
    const list = mine.list;
    $("[data-med-actions]").hidden = !list.length;
    $("[data-med-list]").innerHTML = list.length ? list.map((m, i) => `
        <li class="med-row">
            <button type="button" class="med-open" data-med-open="${i}">
                <b data-no-i18n>${esc(m.name)}</b>
                <small data-no-i18n>${esc(clean(m.composition))}${m.missing_ingredients ? " +…" : ""}</small>
            </button>
            <button type="button" class="icon-btn" data-med-remove="${i}" aria-label="Remove">×</button>
        </li>`).join("") : `
        <li class="state">
            <div class="state-icon" aria-hidden="true">${icon("inside", 28)}</div>
            <h2>No medicines saved yet</h2>
            <p>Add each medicine you take, including painkillers and vitamins you buy yourself.</p>
        </li>`;
    checkMine();
}

async function checkMine() {
    const box = $("[data-med-check]");
    if (!mine.list.length) { box.innerHTML = ""; return; }
    const key = mine.list.map((m) => m.name).join("|");
    box.innerHTML = `<p class="muted">Checking your medicines…</p>`;
    let data, note = "";
    try {
        data = await askInteractions(mine.list);
        save("khurakh.check", { key, data, at: Date.now() });
    } catch (err) {
        console.error(err);
        const last = load("khurakh.check", null);
        // Old warnings are worth showing. An old "nothing found" is not: the rules may have grown since.
        if (last?.key === key && last.at && last.data.clashes.length) {
            data = last.data;
            note = `We couldn’t check just now. This result is from ${new Date(last.at).toLocaleDateString(LANG === "hi" ? "hi-IN" : "en-IN", { day: "numeric", month: "long", year: "numeric" })}.`;
        }
    }
    // The list may have changed while we waited; that change starts its own check.
    if (key !== mine.list.map((m) => m.name).join("|")) return;
    if (!data) {
        box.innerHTML = `<div class="note"><span>${icon("alert", 20)}</span><span>Couldn’t check right now. Showing your saved list only.</span></div>
            <button type="button" class="btn btn-outline btn-sm" data-med-recheck>Try again</button>`;
        return;
    }
    const n = data.clashes.length;
    const unsure = unsureBox(data.unsure);
    let result;
    if (n) {
        result = `<h2>${n} ${n === 1 ? "thing" : "things"} to know about</h2>${data.clashes.map(clashCard).join("")}${DONT_STOP}`;
    } else if (mine.list.length === 1) {
        result = `<p class="muted">Add one more medicine to check for clashes.</p>`;
    } else {
        result = `<div class="clash clash-none"><span class="clash-icon" aria-hidden="true">${icon("search", 24)}</span><div>
            <h3>${data.unsure.length ? "No clash found in what we could check" : "No known clash found"}</h3>
            <p>This isn’t a guarantee. We check the most common serious clashes only, so still show this list to your doctor or pharmacist.</p></div></div>`;
    }
    box.innerHTML = (note ? `<div class="note"><span>${icon("clock", 20)}</span><span>${note}</span></div>` : "") + result + unsure;
}

async function findToAdd(query) {
    const box = $("[data-med-options]");
    box.innerHTML = `<p class="muted">Searching…</p>`;
    let results;
    try {
        results = (await api(`/search?query=${encodeURIComponent(query)}`)).results.filter((r) => r.score >= 80).slice(0, 6);
    } catch (err) {
        console.error(err);
        box.innerHTML = `<p class="muted">Can’t reach the server</p>`;
        return;
    }
    mine.options = results;
    mine.typed = query;
    box.innerHTML = `
        <p class="options-title">${results.length ? "Which one is it?" : `No medicine called “${esc(query)}” found. Check the spelling on the strip.`}</p>
        ${results.map((m, i) => `
            <button type="button" class="med-link" data-med-add="${i}">
                <span data-no-i18n><b>${esc(m.name)}</b><small>${esc(clean(m.composition))}</small></span><span aria-hidden="true">＋</span>
            </button>`).join("")}
        <div class="add-anyway">
            <p class="muted small">Not here? Search for its main ingredient, written on the pack, so we can check it. Or add the name only.</p>
            <button type="button" class="btn btn-outline btn-sm" data-med-none>Add “${esc(query)}” by name only</button>
        </div>`;
}

function addMine(med) {
    if (!med) return;
    if (mine.has(med.name)) { toast("Already in your list"); return; }
    toggleMine(med);
    $("[data-med-form]").reset();
    $("[data-med-options]").innerHTML = "";
    renderMine();
}

async function copyMine() {
    const text = mine.list.map((m, i) => `${i + 1}. ${m.name}${has(m.composition) ? ` (${clean(m.composition)})` : ""}`).join("\n");
    try { await navigator.clipboard.writeText(text); toast("List copied"); }
    catch { toast("Couldn’t copy the list"); }
}

document.addEventListener("submit", (e) => {
    if (!e.target.matches("[data-med-form]")) return;
    e.preventDefault();
    const q = e.target.q.value.trim();
    if (q.length >= 2) findToAdd(q);
});

document.addEventListener("click", (e) => {
    const t = e.target.closest("[data-med-open],[data-med-remove],[data-med-add],[data-med-none],[data-med-recheck],[data-med-copy],[data-med-clear],[data-med-toggle],[data-use-meds]");
    if (!t) return;
    const d = t.dataset;
    if (d.medOpen !== undefined) {
        const med = mine.list[+d.medOpen];
        if (med.source === "typed") go(`#/search/${encodeURIComponent(med.name)}`); else openMedicine(med);
    }
    else if (d.medRemove !== undefined) { toggleMine(mine.list[+d.medRemove]); renderMine(); }
    else if (d.medAdd !== undefined) {
        addMine(mine.options?.[+d.medAdd]);
    } else if (d.medNone !== undefined) addMine({ name: mine.typed, composition: "", source: "typed" });
    else if (d.medRecheck !== undefined) checkMine();
    else if (d.medCopy !== undefined) copyMine();
    else if (d.medClear !== undefined) {
        // Two taps, so the list isn't lost by accident.
        if (!t.classList.contains("armed")) {
            t.classList.add("armed");
            t.textContent = "Tap again to remove all";
            setTimeout(() => { t.classList.remove("armed"); t.textContent = "Remove all"; }, 4000);
            return;
        }
        mine.list = [];
        mine.save();
        save("khurakh.check", null);
        renderMine();
    } else if (d.medToggle !== undefined) { toggleMine(state.current); renderDetail(); }
    else if (d.useMeds !== undefined) {
        const box = $("[data-about-form]").medicines;
        box.value = mine.list.map((m) => m.name).join(", ").slice(0, 200);
        box.dispatchEvent(new Event("input", { bubbles: true }));
    }
});

/* ---------------- on a medicine's page ---------------- */
async function renderMixing(med) {
    const box = $("[data-mixing]"), alertBox = $("[data-my-clash]");
    if (!box) return;
    const others = mine.list.filter((m) => m.name.toLowerCase() !== med.name.toLowerCase());
    let data;
    try { data = await askInteractions([med, ...others]); } catch (err) { console.error(err); }
    if (state.current !== med || !box.isConnected) return;
    if (!data) {
        box.innerHTML = `<p class="muted">Ask your doctor or pharmacist</p>`;
        if (others.length) alertBox.innerHTML = `<div class="note"><span>${icon("alert", 20)}</span><span>We couldn’t check this against your medicines just now.</span></div>`;
        return;
    }

    box.innerHTML = data.known.length ? `
        <ul class="mix-list">${data.known.map((k) => `
            <li><b class="mix-${esc(k.level)}"><span aria-hidden="true">${icon(LEVELS[k.level].icon, 18)}</span> <span>${LEVELS[k.level].title}</span>:</b> ${esc(inLang(k, "with"))}.
            <span class="muted">${esc(inLang(k, "text"))}</span>${sourceLink(k.source)}</li>`).join("")}</ul>
        <p class="muted small">These are the main clashes we check for, not every possible one. Tell your doctor and pharmacist everything you take.</p>`
        : `<p class="muted">We have no specific warning for this medicine. That doesn’t mean it is safe with everything, so tell your doctor and pharmacist all you take.</p>`;

    const mineClash = data.clashes.filter((c) => c.medicines.includes(med.name));
    const unsure = others.length ? unsureBox(data.unsure.filter((u) => u.reason !== "applied")) : "";
    alertBox.innerHTML = mineClash.length || unsure
        ? `${mineClash.length ? `<h2>Clash with your medicines</h2>${mineClash.map(clashCard).join("")}${DONT_STOP}` : "<h2>Checked against your medicines</h2>"}${unsure}<a class="link" href="#/mymeds">See My medicines</a>` : "";
}

/* ---------------- language, install, offline ---------------- */
document.addEventListener("click", (e) => {
    const lang = e.target.closest("[data-lang]");
    if (!lang) return;
    try { localStorage.setItem("khurakh.lang", LANG === "hi" ? "en" : "hi"); } catch { return; }
    location.reload();
});

let installEvent = null;
window.addEventListener("beforeinstallprompt", (e) => {
    e.preventDefault();
    installEvent = e;
    $("[data-install]").hidden = false;
});
window.addEventListener("appinstalled", () => { $("[data-install]").hidden = true; });

document.addEventListener("DOMContentLoaded", () => {
    mine.save();
    $$("[data-lang]").forEach((b) => { b.textContent = LANG === "hi" ? "English" : "हिन्दी"; b.lang = LANG === "hi" ? "en" : "hi"; });
    $("[data-install] button").addEventListener("click", async () => {
        if (!installEvent) return;
        installEvent.prompt();
        await installEvent.userChoice;
        installEvent = null;
        $("[data-install]").hidden = true;
    });
    if ("serviceWorker" in navigator) navigator.serviceWorker.register("sw.js").catch((err) => console.warn("Offline mode is off:", err));
});
