/* =========================================================
   Khurakh frontend
   Hash routes: #/  #/search/<q>  #/category/<name>  #/medicine
                #/scan  #/ask[/<question>]  #/compare  #/browse  #/about
   ========================================================= */

// When the backend serves this page (port 8000 or a shared/forwarded link),
// call the API on the same address. When opened from a separate dev server
// (e.g. python -m http.server 5500 or Live Server), call the local backend.
const API = (location.port === "5500" || location.protocol === "file:") ? "http://127.0.0.1:8000" : "";
const MAX_COMPARE = 4;

const POPULAR = ["Dolo 650", "Crocin", "Pan 40", "Azithral 500", "Combiflam"];

const CATEGORY_INFO = {
    "PAIN ANALGESICS": { label: "Pain & fever", emoji: "🤕" },
    "ANTI INFECTIVES": { label: "Infections", emoji: "🦠" },
    "RESPIRATORY": { label: "Cough, cold & breathing", emoji: "🫁" },
    "CARDIAC": { label: "Heart & blood pressure", emoji: "❤️" },
    "NEURO CNS": { label: "Brain & nerves", emoji: "🧠" },
    "GASTRO INTESTINAL": { label: "Stomach & digestion", emoji: "🍽️" },
    "DERMA": { label: "Skin care", emoji: "🧴" },
    "OPHTHAL": { label: "Eye care", emoji: "👁️" },
    "VITAMINS MINERALS NUTRIENTS": { label: "Vitamins & supplements", emoji: "💊" },
    "ANTI DIABETIC": { label: "Diabetes", emoji: "🩸" },
    "UROLOGY": { label: "Kidney & urinary", emoji: "💧" },
    "ANTI NEOPLASTICS": { label: "Cancer care", emoji: "🎗️" },
    "BLOOD RELATED": { label: "Blood related", emoji: "🩸" },
    "GYNAECOLOGICAL": { label: "Women's health", emoji: "🌸" },
    "HORMONES": { label: "Hormones & thyroid", emoji: "⚖️" },
    "SEX STIMULANTS REJUVENATORS": { label: "Sexual wellness", emoji: "💞" },
    "ANTI MALARIALS": { label: "Malaria", emoji: "🦟" },
    "OTOLOGICALS": { label: "Ear care", emoji: "👂" },
    "OPHTHAL OTOLOGICALS": { label: "Eye & ear care", emoji: "👀" },
    "VACCINES": { label: "Vaccines", emoji: "💉" },
    "STOMATOLOGICALS": { label: "Mouth & dental", emoji: "🦷" },
    "OTHERS": { label: "Others", emoji: "📦" },
};

const HOME_CONCERNS = [
    "PAIN ANALGESICS", "ANTI INFECTIVES", "RESPIRATORY", "GASTRO INTESTINAL", "CARDIAC",
    "ANTI DIABETIC", "DERMA", "VITAMINS MINERALS NUTRIENTS", "NEURO CNS", "OPHTHAL",
];

// Specialists: label, OpenStreetMap speciality keyword.
const SPECIALISTS = {
    "General physician": "general",
    "Cardiologist": "cardiology",
    "Dermatologist": "dermatology",
    "Gynaecologist": "gynaecology",
    "Paediatrician": "paediatrics",
    "Orthopaedic": "orthopaedics",
    "Eye specialist": "ophthalmology",
    "ENT specialist": "otolaryngology",
    "Neurologist": "neurology",
    "Diabetologist": "diabetology",
    "Pulmonologist": "pulmonology",
    "Gastroenterologist": "gastroenterology",
    "Urologist": "urology",
    "Oncologist": "oncology",
    "Endocrinologist": "endocrinology",
    "Dentist": "dentist",
};

// Which specialist treats each medicine category.
const CLASS_SPECIALIST = {
    "CARDIAC": "Cardiologist", "DERMA": "Dermatologist", "ANTI DIABETIC": "Diabetologist",
    "NEURO CNS": "Neurologist", "OPHTHAL": "Eye specialist", "OPHTHAL OTOLOGICALS": "Eye specialist",
    "OTOLOGICALS": "ENT specialist", "GYNAECOLOGICAL": "Gynaecologist", "RESPIRATORY": "Pulmonologist",
    "GASTRO INTESTINAL": "Gastroenterologist", "UROLOGY": "Urologist", "ANTI NEOPLASTICS": "Oncologist",
    "HORMONES": "Endocrinologist", "STOMATOLOGICALS": "Dentist",
};

const CARE_LABELS = { hospital: "Hospital", clinic: "Clinic", doctors: "Doctor", dentist: "Dentist", pharmacy: "Pharmacy" };

// Pharmacy & Labs: place types, in display order.
const STORE_META = {
    pharmacy: { label: "Pharmacy", plural: "Pharmacies", icon: "💊" },
    general_store: { label: "Medicine store", plural: "Medicine stores", icon: "🏪" },
    medical_supply: { label: "Medical supplies", plural: "Medical supplies", icon: "🩼" },
    lab: { label: "Diagnostic lab", plural: "Labs", icon: "🧪" },
    imaging: { label: "Imaging & scans", plural: "Imaging & scans", icon: "🩻" },
    blood_bank: { label: "Blood bank", plural: "Blood banks", icon: "🩸" },
};
const RADII = [1, 2, 5, 10];
const CARE_COLORS = { hospital: "#d92d20", clinic: "#0b7a6a", doctors: "#6d4bd8", dentist: "#1d5fb8", pharmacy: "#2f7a2f" };

/* ---------------- state ---------------- */
const state = {
    results: [],
    resultsKey: "",
    cache: new Map(),
    compare: load("khurakh.compare", [], sessionStorage),
    current: load("khurakh.current", null, sessionStorage),
    categories: null,
    chatBusy: false,
    cropper: null,
    stream: null,
    scanFile: null,
    care: { city: load("khurakh.city", ""), category: "", q: "", lat: null, lon: null, specialist: "" },
    cities: null,
    places: [],
    map: null,
    markers: null,
    search: null,
    aiCache: new Map(),
    pharm: { city: load("khurakh.city", ""), types: new Set(), ownership: "", q: "", lat: null, lon: null, radius: 2, openNow: false },
    storeCities: null,
    stores: [],
    pmap: null,
    pmarkers: null,
};

/* ---------------- helpers ---------------- */
const $ = (sel, root = document) => root.querySelector(sel);
const $$ = (sel, root = document) => [...root.querySelectorAll(sel)];

function load(key, fallback, store = localStorage) {
    try { return JSON.parse(store.getItem(key)) ?? fallback; } catch { return fallback; }
}
function save(key, value, store = localStorage) {
    try { store.setItem(key, JSON.stringify(value)); } catch { /* storage full or blocked */ }
}

function esc(value) {
    return String(value ?? "")
        .replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;")
        .replace(/"/g, "&quot;").replace(/'/g, "&#39;");
}

const EMPTY = new Set(["", "n/a", "na", "nan", "none", "not available", "ai generated", "ai error"]);
function clean(value) {
    return String(value ?? "")
        .split(",").map((p) => p.trim()).filter((p) => !EMPTY.has(p.toLowerCase()))
        .join(", ");
}
function has(value) { return clean(value) !== ""; }

function money(price) {
    if (price === undefined || price === null || price === "" || price === "N/A") return "";
    const n = Number(price);
    return Number.isFinite(n) && n > 0 ? "₹" + n.toFixed(2) : "";
}

function titleCase(s) { return String(s || "").toLowerCase().replace(/\b\w/g, (c) => c.toUpperCase()); }
function catInfo(name) {
    return CATEGORY_INFO[String(name).toUpperCase()] || { label: titleCase(name), emoji: "💊" };
}
function alternatives(med) {
    return (med.alternatives || []).map((a) => String(a).trim()).filter((a) => a && !EMPTY.has(a.toLowerCase()));
}

/* Light markdown for AI text: **bold**, headings, bullet and numbered lists. */
function md(text) {
    const lines = esc(text).split(/\r?\n/);
    let html = "", list = null;
    const close = () => { if (list) { html += `</${list}>`; list = null; } };
    for (const raw of lines) {
        const line = raw.trim().replace(/\*\*(.+?)\*\*/g, "<strong>$1</strong>");
        if (!line) { close(); continue; }
        let m;
        if ((m = line.match(/^#{1,6}\s+(.*)/))) { close(); html += `<h4>${m[1]}</h4>`; }
        else if ((m = line.match(/^[-*•]\s+(.*)/))) { if (list !== "ul") { close(); html += "<ul>"; list = "ul"; } html += `<li>${m[1]}</li>`; }
        else if ((m = line.match(/^\d+[.)]\s+(.*)/))) { if (list !== "ol") { close(); html += "<ol>"; list = "ol"; } html += `<li>${m[1]}</li>`; }
        else { close(); html += `<p>${line}</p>`; }
    }
    close();
    return html;
}

let toastTimer;
function toast(message) {
    const el = $("[data-toast]");
    el.textContent = message;
    el.hidden = false;
    clearTimeout(toastTimer);
    toastTimer = setTimeout(() => { el.hidden = true; }, 2600);
}

async function api(path, options) {
    const res = await fetch(API + path, options);
    if (!res.ok) {
        const err = new Error(`HTTP ${res.status}`);
        err.status = res.status;
        if (res.status === 429) toast("Too many requests. Please wait a minute and try again.");
        throw err;
    }
    return res.json();
}

const ICON = {
    search: `<svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2"><circle cx="11" cy="11" r="7"/><path d="m20 20-3.5-3.5"/></svg>`,
    clock: `<svg viewBox="0 0 24 24" width="14" height="14" fill="none" stroke="currentColor" stroke-width="2"><circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 2"/></svg>`,
};

/* ---------------- router ---------------- */
function go(hash) {
    if (location.hash === hash) route(); else location.hash = hash;
}

function parseHash() {
    const raw = location.hash.replace(/^#\/?/, "");
    const [page, ...rest] = raw.split("/");
    return { page: page || "home", arg: rest.length ? decodeURIComponent(rest.join("/")) : "" };
}

function showPage(name) {
    $$("[data-page]").forEach((s) => { s.hidden = s.dataset.page !== name; });
    $$("[data-nav]").forEach((a) => a.classList.toggle("active", a.dataset.nav === name));
    $(".header-search").hidden = name === "home";
    if (name !== "results") $$("[data-search-form] input").forEach((i) => { i.value = ""; });
    if (name !== "scan") stopCamera();
    updateTray(name);
    window.scrollTo(0, 0);
}

function route() {
    const { page, arg } = parseHash();
    switch (page) {
        case "search": return arg ? runSearch(arg) : go("#/");
        case "category": return arg ? runCategory(arg) : go("#/browse");
        case "medicine": return renderDetail();
        case "scan": showPage("scan"); return resetScan();
        case "ask": showPage("ask"); if (arg) askQuestion(arg, true); return $("[data-chat-form] input").focus();
        case "compare": showPage("compare"); return renderCompare();
        case "browse": showPage("browse"); return renderCategories();
        case "care": showPage("care"); return openCare(arg);
        case "pharmacy": showPage("pharmacy"); return openPharmacy(arg);
        case "about": return showPage("about");
        default: showPage("home"); return renderHome();
    }
}

/* ---------------- home ---------------- */
function renderHome() {
    const recent = load("khurakh.recent", []);
    $("[data-chips-label]").textContent = recent.length ? "Recent:" : "Popular:";
    const items = recent.length ? recent : POPULAR;
    $("[data-quick-chips]").innerHTML = items.map((q) =>
        `<button type="button" class="chip" data-search="${esc(q)}">${recent.length ? ICON.clock : ""}${esc(q)}</button>`
    ).join("");

    $("[data-concerns]").innerHTML = HOME_CONCERNS.map((key) => {
        const info = catInfo(key);
        return `<a class="concern" href="#/category/${encodeURIComponent(key)}">
            <span class="concern-emoji" aria-hidden="true">${info.emoji}</span>${esc(info.label)}</a>`;
    }).join("");
}

function remember(query) {
    const recent = load("khurakh.recent", []).filter((q) => q.toLowerCase() !== query.toLowerCase());
    recent.unshift(query);
    save("khurakh.recent", recent.slice(0, 6));
}

/* ---------------- search & results ---------------- */
function skeletons(n = 3) {
    return Array.from({ length: n }, () => `
        <div class="skeleton"><div class="sk" style="width:35%;height:16px"></div>
        <div class="sk" style="width:80%"></div><div class="sk" style="width:60%"></div></div>`).join("");
}

async function runSearch(query) {
    showPage("results");
    $$("[data-search-form] input").forEach((i) => { i.value = query; });
    $("[data-results-title]").textContent = `Results for “${query}”`;
    $("[data-results-sub]").textContent = "Searching…";
    $("[data-results]").innerHTML = skeletons();

    const key = "s:" + query.toLowerCase();
    try {
        let data = state.cache.get(key);
        if (!data) {
            data = await api(`/search?query=${encodeURIComponent(query)}`);
            state.cache.set(key, data);
        }
        remember(query);
        setResults(key, (data.results || []).filter((r) => r && r.source === "database"));
        state.search = { query, key, aiAvailable: !!data.ai_available, aiSuggested: !!data.ai_suggested };
        renderSearchResults();
        // Load the AI summary straight away when the catalogue has no confident match.
        if (data.ai_suggested && !state.aiCache.has(key)) loadAiSummary();
    } catch (err) {
        console.error(err);
        renderState($("[data-results]"), "server");
        $("[data-results-sub]").textContent = "";
    }
}

/* Search results in two sections: the catalogue, and an AI summary of
   exactly what was typed (loaded on demand, or automatically when the
   catalogue only has typo or ingredient guesses). */
function renderSearchResults() {
    const { query, key, aiAvailable, aiSuggested } = state.search;
    const list = state.results;
    const n = list.length;
    $("[data-results-sub]").textContent = n
        ? `${n} catalogue match${n === 1 ? "" : "es"}${aiAvailable ? " · AI summary below" : ""}`
        : "No catalogue match";

    const catalogue = `
        <section class="result-group">
            <div class="group-head">
                <h2><span class="badge badge-db">✓</span> From the catalogue</h2>
                <span class="muted small">${n ? (aiSuggested ? "Closest names we have; they may be a different medicine" : "Verified catalogue data") : ""}</span>
            </div>
            ${n ? `<div class="results">${list.map(resultCard).join("")}</div>`
                : `<p class="group-empty">“${esc(query)}” isn’t in our catalogue of 2.2 lakh medicines. <a class="link" href="#/scan">Scan the strip</a> instead, or see the AI summary.</p>`}
        </section>`;

    const ai = aiAvailable ? `
        <section class="result-group ai-group">
            <div class="group-head">
                <h2><span class="badge badge-ai">✦</span> AI summary</h2>
                <span class="muted small">Written by AI for “${esc(query)}”; may be incomplete or wrong</span>
            </div>
            <div data-ai-body>${aiBody(key)}</div>
        </section>` : "";

    // When the catalogue has no confident match, the AI summary of what was
    // actually typed comes first.
    $("[data-results]").innerHTML = aiSuggested ? ai + catalogue : catalogue + ai;
}

function aiBody(key) {
    const entry = state.aiCache.get(key);
    const q = esc(state.search.query);
    if (!entry) {
        return `<div class="ai-prompt">
            <p>Want a plain-language summary of “${q}”: uses, side effects and precautions?</p>
            <button type="button" class="btn btn-soft" data-action="ai-search">✦ Get AI summary</button>
        </div>`;
    }
    if (entry.status === "loading") {
        return `<div class="ai-prompt"><span class="typing" aria-label="Loading"><i></i><i></i><i></i></span><p>Asking the AI about “${q}”…</p></div>`;
    }
    if (entry.status === "ok") return resultCard(entry.medicine, "ai");
    const messages = {
        not_a_medicine: `The AI doesn’t recognise “${q}” as a medicine, so it didn’t write a summary. Check the spelling or scan the strip.`,
        busy: "Lots of AI requests right now. Please try again in a minute.",
        unavailable: "The AI service isn’t responding right now. Please try again later.",
        error: "Couldn’t reach the server for the AI summary.",
    };
    const retry = entry.status === "not_a_medicine" ? "" : `<button type="button" class="btn btn-ghost btn-sm" data-action="ai-search">Try again</button>`;
    return `<div class="ai-prompt"><p>${messages[entry.status] || messages.error}</p>${retry}</div>`;
}

async function loadAiSummary() {
    const { query, key } = state.search;
    state.aiCache.set(key, { status: "loading" });
    refreshAiBody(key);
    let entry;
    try {
        const data = await api(`/search/ai?query=${encodeURIComponent(query)}`);
        entry = data.status === "ok" ? { status: "ok", medicine: { ...data.medicine, source: "ai" } } : { status: data.status };
    } catch (err) {
        console.error(err);
        entry = { status: err.status === 429 ? "busy" : "error" };
    }
    // Failures show a "Try again" button, which simply calls this again.
    state.aiCache.set(key, entry);
    refreshAiBody(key);
}

function refreshAiBody(key) {
    // Only update the page if the user is still looking at this search.
    if (state.search?.key !== key || parseHash().page !== "search") return;
    const body = $("[data-ai-body]");
    if (body) body.innerHTML = aiBody(key);
}

async function runCategory(name) {
    const info = catInfo(name);
    showPage("results");
    $$("[data-search-form] input").forEach((i) => { i.value = ""; });
    $("[data-results-title]").textContent = `${info.emoji} ${info.label}`;
    $("[data-results-sub]").textContent = "Loading…";
    $("[data-results]").innerHTML = skeletons();

    const key = "c:" + name.toLowerCase();
    try {
        let data = state.cache.get(key);
        if (!data) {
            data = await api(`/class?name=${encodeURIComponent(name)}`);
            state.cache.set(key, data);
        }
        setResults(key, (data.results || []).filter((r) => r && r.source !== "error"));
        renderResults(info.label, "", true);
    } catch (err) {
        console.error(err);
        renderState($("[data-results]"), "server");
        $("[data-results-sub]").textContent = "";
    }
}

// A result card's index: a number for catalogue results, "ai" for the AI summary.
function resultAt(index) {
    if (index === "ai") return state.aiCache.get(state.search?.key)?.medicine;
    return state.results[+index];
}

function setResults(key, list) {
    state.resultsKey = key;
    state.results = list;
}

function renderResults(query, problem = "", isCategory = false) {
    const list = state.results;
    const box = $("[data-results]");
    const n = list.length;

    if (!n) {
        $("[data-results-sub]").textContent = "";
        renderState(box, problem || "empty", query);
        return;
    }
    $("[data-results-sub]").textContent = isCategory
        ? `Showing ${n} medicine${n === 1 ? "" : "s"} in this category`
        : `${n} match${n === 1 ? "" : "es"} found`;
    box.innerHTML = list.map(resultCard).join("");
}

function inCompare(med) { return state.compare.some((m) => m.name === med.name); }

function sourceBadge(med) {
    return med.source === "ai"
        ? `<span class="badge badge-ai">✦ AI summary</span>`
        : `<span class="badge badge-db">✓ From catalogue</span>`;
}

function resultCard(med, i) {
    const price = money(med.price);
    const uses = clean(med.uses).replace(/\s+/g, " ");
    const comp = clean(med.composition);
    const added = inCompare(med);
    const top = i === 0 && med.source === "database" && state.resultsKey.startsWith("s:") && state.results.length > 1
        ? `<span class="badge badge-top">Best match</span>` : "";
    return `
    <article class="result" data-open="${i}" tabindex="0" role="button" aria-label="View ${esc(med.name)}">
        <div>
            <div class="result-name"><h3>${esc(med.name)}</h3>${top}${sourceBadge(med)}</div>
            ${uses ? `<p class="result-line"><b>Used for:</b> ${esc(uses)}</p>` : ""}
            ${comp ? `<p class="result-line"><b>Contains:</b> ${esc(comp)}</p>` : ""}
        </div>
        <div class="result-side">
            <div class="price">${price || `<small>Price not listed</small>`}</div>
            <div class="result-actions">
                <button type="button" class="btn btn-sm ${added ? "btn-added" : "btn-outline"}" data-compare="${i}">${added ? "✓ Added" : "+ Compare"}</button>
                <button type="button" class="btn btn-sm btn-primary" data-open="${i}">View details</button>
            </div>
        </div>
    </article>`;
}

function renderState(box, kind, query = "") {
    const q = esc(query);
    const askHref = `#/ask/${encodeURIComponent(`What is ${query} used for?`)}`;
    const views = {
        empty: {
            icon: "🔍", title: `No results for “${q}”`,
            text: "Check the spelling, try the brand name, or scan the strip instead.",
            actions: `<a class="btn btn-primary" href="#/scan">Scan the strip</a>
                      <a class="btn btn-outline" href="${askHref}">Ask AI about it</a>`,
        },
        "ai-down": {
            icon: "🔍", title: `“${q}” isn’t in our catalogue`,
            text: "We tried an AI lookup too, but the AI service isn’t responding right now. Try a different spelling or scan the strip.",
            actions: `<a class="btn btn-primary" href="#/scan">Scan the strip</a>
                      <a class="btn btn-outline" href="#/">Back to home</a>`,
        },
        server: {
            icon: "⚠️", title: "Can’t reach the server",
            text: "The Khurakh server isn’t responding right now. Please try again in a moment.",
            actions: `<button type="button" class="btn btn-primary" data-action="retry">Try again</button>`,
        },
    };
    const v = views[kind] || views.empty;
    box.innerHTML = `
        <div class="state">
            <div class="state-icon" aria-hidden="true">${v.icon}</div>
            <h2>${v.title}</h2><p>${v.text}</p>
            <div class="state-actions">${v.actions}</div>
        </div>`;
}

/* ---------------- detail ---------------- */
function openMedicine(med) {
    state.current = med;
    save("khurakh.current", med, sessionStorage);
    go("#/medicine");
}

function infoBlock(icon, title, body) {
    return `<section class="card info"><span class="info-icon" aria-hidden="true">${icon}</span>
        <div><h3>${title}</h3>${body}</div></section>`;
}

function renderDetail() {
    const med = state.current;
    if (!med) return go("#/");
    showPage("medicine");

    const price = money(med.price);
    const isAI = med.source === "ai";
    const alts = alternatives(med);
    const text = (v, fallback) => has(v)
        ? (isAI ? md(v) : `<p>${esc(clean(v))}</p>`)
        : `<p class="muted">${fallback}</p>`;
    const added = inCompare(med);
    const askQ = `Explain ${med.name} in simple language: what it is used for, how to take it, and common side effects.`;
    const specialist = CLASS_SPECIALIST[String(med.therapeutic_class || "").toUpperCase()] || "General physician";

    $("[data-detail]").innerHTML = `
        <button type="button" class="back back-btn" data-action="back">← Back</button>
        <div class="card detail-hero">
            <div class="detail-top">
                <div>
                    ${sourceBadge(med)}${med.scanned ? ` <span class="badge badge-top">📷 From your scan</span>` : ""}
                    <h1>${esc(med.name)}</h1>
                    ${has(med.composition) ? `<p class="muted">${esc(clean(med.composition))}</p>` : ""}
                </div>
                <div class="price">${price || `<small>Price not listed</small>`}</div>
            </div>
            <div class="detail-actions">
                <button type="button" class="btn ${added ? "btn-added" : "btn-outline"}" data-action="toggle-current">${added ? "✓ In compare" : "+ Add to compare"}</button>
                <a class="btn btn-soft" href="#/ask/${encodeURIComponent(askQ)}">✦ Ask AI about this</a>
                <a class="btn btn-outline" href="#/care/${encodeURIComponent(specialist)}">🩺 Find a ${esc(specialist.toLowerCase())} near you</a>
                <a class="btn btn-outline" href="#/pharmacy/pharmacy">💊 Find a pharmacy near you</a>
            </div>
            ${med.habit_forming ? `<div class="note"><span>⚠️</span><span><b>Habit forming.</b> Take only as prescribed and don’t stop suddenly without your doctor’s advice.</span></div>` : ""}
            ${isAI ? `<div class="note note-ai"><span>✦</span><span>This medicine isn’t in our catalogue, so this summary was written by AI. It may be incomplete or wrong. Please confirm with a pharmacist.</span></div>` : ""}
        </div>

        <div class="info-grid">
            ${infoBlock("🎯", "Used for", text(med.uses, "Not listed"))}
            ${infoBlock("🧪", "Composition", has(med.composition)
                ? `<p>${esc(clean(med.composition))}</p>${med.composition_inferred ? `<p class="muted small">Matched from its substitutes. Check the strip to confirm the strength.</p>` : ""}`
                : `<p class="muted">Not listed</p>`)}
            ${infoBlock("⚠️", "Side effects", text(med.side_effects, "Not listed"))}
            ${infoBlock("🛡️", "Precautions", text(med.precautions, "Ask your doctor or pharmacist"))}
            ${infoBlock("🔄", "Alternatives", alts.length
                ? `<div class="chips">${alts.map((a) => `<button type="button" class="chip" data-search="${esc(a)}">${esc(titleCase(a))} →</button>`).join("")}</div>`
                : `<p class="muted">No alternatives listed</p>`)}
        </div>

        <div class="note"><span>ℹ️</span><span>For information only. Don’t start, stop or change a medicine without talking to your doctor.</span></div>`;
}

/* ---------------- compare ---------------- */
function persistCompare() {
    save("khurakh.compare", state.compare, sessionStorage);
    const n = state.compare.length;
    const badge = $("[data-compare-count]");
    badge.textContent = n;
    badge.hidden = n === 0;
    updateTray(parseHash().page);
}

function toggleCompare(med) {
    const idx = state.compare.findIndex((m) => m.name === med.name);
    if (idx !== -1) {
        state.compare.splice(idx, 1);
        toast(`Removed ${titleCase(med.name)} from compare`);
    } else {
        if (state.compare.length >= MAX_COMPARE) { toast(`You can compare up to ${MAX_COMPARE} medicines`); return; }
        state.compare.push(med);
        toast(`Added ${titleCase(med.name)} to compare`);
    }
    persistCompare();
}

function updateTray(page) {
    const n = state.compare.length;
    const show = n > 0 && !["compare", "ask", "scan"].includes(page);
    $("[data-tray]").hidden = !show;
    $("[data-tray-count]").textContent = n;
    document.body.classList.toggle("has-tray", show);
}

function renderCompare() {
    const box = $("[data-compare-box]");
    const list = state.compare;
    $("[data-clear-compare]").hidden = !list.length;

    if (!list.length) {
        box.innerHTML = `
            <div class="state">
                <div class="state-icon" aria-hidden="true">⚖️</div>
                <h2>Nothing to compare yet</h2>
                <p>Search for a medicine and tap “+ Compare” on the ones you want to see side by side.</p>
                <div class="state-actions"><a class="btn btn-primary" href="#/">Search medicines</a></div>
            </div>`;
        return;
    }

    const prices = list.map((m) => Number(m.price)).filter((p) => Number.isFinite(p) && p > 0);
    const min = prices.length > 1 ? Math.min(...prices) : null;
    const cell = (v) => has(v) ? esc(clean(v)) : `<span class="muted">—</span>`;
    const row = (label, fn) => `<tr><th scope="row">${label}</th>${list.map((m) => `<td>${fn(m)}</td>`).join("")}</tr>`;

    box.innerHTML = `
        <div class="compare-wrap"><table class="compare-table">
            <thead><tr><th scope="row">Medicine</th>${list.map((m, i) => `
                <th><div class="compare-name"><strong>${esc(m.name)}</strong>
                <button type="button" class="icon-btn" data-remove="${i}" aria-label="Remove ${esc(m.name)}">×</button></div></th>`).join("")}
            </tr></thead>
            <tbody>
                ${row("Price", (m) => {
                    const p = money(m.price);
                    if (!p) return `<span class="muted">Not listed</span>`;
                    return `<b>${p}</b>${min !== null && Number(m.price) === min ? `<span class="badge badge-db cheapest">Lowest</span>` : ""}`;
                })}
                ${row("Composition", (m) => cell(m.composition))}
                ${row("Used for", (m) => cell(m.uses))}
                ${row("Side effects", (m) => cell(m.side_effects))}
                ${row("Alternatives", (m) => esc(alternatives(m).map(titleCase).join(", ")) || `<span class="muted">—</span>`)}
                ${row("Source", (m) => sourceBadge(m))}
            </tbody>
        </table></div>`;
}

/* ---------------- browse ---------------- */
async function renderCategories() {
    const box = $("[data-categories]");
    if (!state.categories) {
        box.innerHTML = skeletons(2);
        try {
            const data = await api("/classes");
            state.categories = data.classes || [];
        } catch (err) {
            console.error(err);
            renderState(box, "server");
            return;
        }
    }
    box.innerHTML = state.categories.map((c) => {
        const info = catInfo(c.name);
        return `<a class="category" href="#/category/${encodeURIComponent(c.name)}">
            <span class="concern-emoji" aria-hidden="true">${info.emoji}</span>
            <span><strong>${esc(info.label)}</strong><span class="muted">${c.count.toLocaleString()} medicines</span></span></a>`;
    }).join("");
}

/* ---------------- scan ---------------- */
function setScanStep(step) {
    $$("[data-scan-step]").forEach((el) => { el.hidden = el.dataset.scanStep !== step; });
    const order = { choose: 0, adjust: 1, busy: 2 };
    $$("[data-stepper] li").forEach((li, i) => {
        li.classList.toggle("active", i === order[step]);
        li.classList.toggle("done", i < order[step]);
    });
}

function scanError(title, text) {
    const el = $("[data-scan-error]");
    if (!title) { el.hidden = true; return; }
    el.innerHTML = `<b>${esc(title)}</b>${esc(text || "")}`;
    el.hidden = false;
}

function resetScan() {
    stopCamera();
    if (state.cropper) { state.cropper.destroy(); state.cropper = null; }
    state.scanFile = null;
    $("[data-file-input]").value = "";
    scanError(null);
    setScanStep("choose");
}

function loadImage(file) {
    if (!file || !file.type.startsWith("image/")) {
        scanError("That file isn’t an image.", " Please choose a JPG or PNG photo.");
        return;
    }
    scanError(null);
    state.scanFile = file;
    const img = $("[data-preview]");
    if (state.cropper) { state.cropper.destroy(); state.cropper = null; }
    setScanStep("adjust");
    img.onload = () => {
        if (window.Cropper) {
            state.cropper = new Cropper(img, { viewMode: 1, autoCropArea: 1, background: false, responsive: true });
        }
    };
    img.src = URL.createObjectURL(file);
}

function scanBlob() {
    return new Promise((resolve) => {
        if (!state.cropper) return resolve(state.scanFile);
        const canvas = state.cropper.getCroppedCanvas({ maxWidth: 2000, maxHeight: 2000 });
        if (!canvas) return resolve(state.scanFile);
        // Lossless: the photo is read on this device, never uploaded, and JPEG
        // re-compression blurs small text such as brand names.
        canvas.toBlob((b) => resolve(b || state.scanFile), "image/png");
    });
}

// The strip is read in the browser with Tesseract.js, so the server needs no
// OCR model; only the text lines are sent to /identify.
const TESSERACT_SRC = "https://cdn.jsdelivr.net/npm/tesseract.js@7.0.0/dist/tesseract.min.js";
const TESSERACT_SRI = "sha384-2BQ3U3OdKOb0Uczxqr41I9UvZkzr4V9Hv8uSzMMZAlmhsFClvdZX5wi5fDCzG+tM";
let ocrWorker = null;

function loadTesseract() {
    if (window.Tesseract) return Promise.resolve();
    return new Promise((resolve, reject) => {
        const s = document.createElement("script");
        s.src = TESSERACT_SRC;
        s.integrity = TESSERACT_SRI;
        s.crossOrigin = "anonymous";
        s.onload = resolve;
        s.onerror = () => reject(new Error("Could not load the text reader"));
        document.head.appendChild(s);
    });
}

async function getOcrWorker(onProgress) {
    await loadTesseract();
    if (!ocrWorker) {
        ocrWorker = await Tesseract.createWorker("eng", 1, {
            logger: (m) => { if (m.status === "recognizing text") onProgress(m.progress); },
        });
        // "Sparse text" mode: packaging has scattered text of different sizes.
        // The default (one block of text) misses small brand names.
        await ocrWorker.setParameters({ tessedit_pageseg_mode: "11" });
    }
    return ocrWorker;
}

// Grey, enlarged (or shrunk) copy of the photo: Tesseract reads that best.
async function prepareForOcr(blob) {
    const bitmap = await createImageBitmap(blob);
    const longSide = Math.max(bitmap.width, bitmap.height);
    const scale = longSide < 1000 ? 2 : longSide > 2000 ? 2000 / longSide : 1;
    const canvas = document.createElement("canvas");
    canvas.width = Math.round(bitmap.width * scale);
    canvas.height = Math.round(bitmap.height * scale);
    const ctx = canvas.getContext("2d");
    ctx.filter = "grayscale(1) contrast(1.3)";
    ctx.drawImage(bitmap, 0, 0, canvas.width, canvas.height);
    return canvas;
}

async function readStrip(blob, label) {
    const firstTime = !ocrWorker;
    label.textContent = firstTime ? "Loading the text reader (first scan only)…" : "Reading the strip…";
    const worker = await getOcrWorker((p) => { label.textContent = `Reading the strip… ${Math.round(p * 100)}%`; });
    label.textContent = "Reading the strip…";
    const { data } = await worker.recognize(await prepareForOcr(blob));
    return String(data.text || "").split(/\r?\n/).map((l) => l.trim()).filter((l) => l.length >= 2);
}

async function runScan() {
    if (!state.scanFile) return;
    const blob = await scanBlob();
    setScanStep("busy");
    scanError(null);
    const label = $("[data-busy-text]");

    let lines;
    try {
        lines = await readStrip(blob, label);
    } catch (err) {
        console.error(err);
        setScanStep("adjust");
        scanError("The text reader couldn’t start.", " Check your internet connection, or search by name instead.");
        return;
    }
    label.textContent = "Matching against 2.2 lakh medicines…";

    try {
        const data = await api("/identify", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ lines: lines.slice(0, 60) }),
        });
        if ((data.source === "database" || data.source === "ai") && data.medicine) {
            openMedicine({ ...data.medicine, source: data.source, scanned: true });
            return;
        }
        setScanStep("adjust");
        const read = data.read_text ? ` We read: “${data.read_text.slice(0, 120)}”.` : "";
        scanError(data.message || "We couldn’t read a medicine name.",
            `${read} Try cropping closer to the name, use better lighting, or search by name instead.`);
    } catch (err) {
        console.error(err);
        setScanStep("adjust");
        if (err.status === 429) scanError("Too many scans.", " Please wait a minute and try again.");
        else scanError("Can’t reach the server.", " Make sure the backend is running, then try again.");
    }
}

async function openCamera() {
    if (!navigator.mediaDevices?.getUserMedia) {
        scanError("Camera isn’t available in this browser.", " Please upload a photo instead.");
        return;
    }
    try {
        state.stream = await navigator.mediaDevices.getUserMedia({ video: { facingMode: "environment" } });
        const video = $("[data-video]");
        video.srcObject = state.stream;
        $("[data-camera]").hidden = false;
        scanError(null);
    } catch (err) {
        console.error(err);
        scanError("Camera access was blocked.", " Allow camera access in your browser, or upload a photo instead.");
    }
}

function stopCamera() {
    if (state.stream) state.stream.getTracks().forEach((t) => t.stop());
    state.stream = null;
    const cam = $("[data-camera]");
    if (cam) cam.hidden = true;
}

function capture() {
    const video = $("[data-video]");
    const canvas = document.createElement("canvas");
    canvas.width = video.videoWidth || 1280;
    canvas.height = video.videoHeight || 720;
    canvas.getContext("2d").drawImage(video, 0, 0, canvas.width, canvas.height);
    canvas.toBlob((blob) => {
        stopCamera();
        loadImage(new File([blob], "camera.jpg", { type: "image/jpeg" }));
    }, "image/jpeg", 0.92);
}

/* ---------------- find care ---------------- */
function mapsSearchUrl(what) {
    const where = state.care.lat !== null ? "near me" : `in ${state.care.city || "Delhi NCR"}`;
    return `https://www.google.com/maps/search/?api=1&query=${encodeURIComponent(`${what} ${where}`)}`;
}

async function openCare(specialist) {
    state.care.specialist = SPECIALISTS[specialist] !== undefined ? specialist : "";
    if (state.care.specialist) {
        // Arriving from a medicine page: start from a clean filter.
        state.care.category = "";
        state.care.q = "";
    }
    if (!state.cities) {
        try {
            state.cities = (await api("/cities")).cities || [];
        } catch (err) {
            console.error(err);
            renderState($("[data-care-list]"), "server");
            return;
        }
    }
    if (!state.care.city && state.care.lat === null && state.cities.length) state.care.city = state.cities[0].name;
    renderCareControls();
    loadPlaces();
}

function renderCareControls() {
    const c = state.care;
    $("[data-city-chips]").innerHTML = state.cities.map((city) =>
        `<button type="button" class="chip ${c.city === city.name && c.lat === null ? "active" : ""}" data-care-city="${esc(city.name)}">
            ${esc(city.name)} <small>${city.count.toLocaleString()}</small></button>`).join("")
        + (c.lat !== null ? `<button type="button" class="chip active">📍 Near you</button>` : "");

    $$("[data-care-cat]").forEach((t) => t.classList.toggle("active", t.dataset.careCat === c.category));
    $("[data-care-search] input").value = c.q;

    $("[data-specialist-chips]").innerHTML = Object.keys(SPECIALISTS).map((s) =>
        `<a class="chip" href="${mapsSearchUrl(s)}" target="_blank" rel="noopener">${esc(s)} ↗</a>`).join("");

    const banner = $("[data-specialist-banner]");
    if (c.specialist) {
        banner.innerHTML = `
            <span>Looking for a <b>${esc(c.specialist.toLowerCase())}</b>? Below are nearby places that list this speciality, or hospitals that usually have one.</span>
            <a class="btn btn-primary btn-sm" href="${mapsSearchUrl(c.specialist)}" target="_blank" rel="noopener">Search ${esc(c.specialist.toLowerCase())}s on Google Maps ↗</a>`;
        banner.hidden = false;
    } else {
        banner.hidden = true;
    }
}

async function loadPlaces() {
    const c = state.care;
    const list = $("[data-care-list]");
    list.innerHTML = skeletons(3);
    $("[data-care-count]").textContent = "";

    const params = new URLSearchParams({ limit: "60" });
    if (c.lat !== null) { params.set("lat", c.lat); params.set("lon", c.lon); } else if (c.city) params.set("city", c.city);
    if (c.category) params.set("category", c.category);
    if (c.q) params.set("q", c.q);

    try {
        let data;
        let note = "";
        const keyword = SPECIALISTS[c.specialist];
        if (keyword && !c.category && !c.q) {
            params.set("speciality", keyword);
            data = await api(`/places?${params}`);
            if (!data.total) {
                params.delete("speciality");
                params.set("category", "hospital");
                data = await api(`/places?${params}`);
                note = ` No places here list this speciality, so showing hospitals instead.`;
            }
        } else {
            data = await api(`/places?${params}`);
        }
        state.places = data.results || [];
        const where = c.lat !== null ? "near you" : `in ${c.city}`;
        const shown = state.places.length < data.total ? `Showing ${state.places.length} of ${data.total.toLocaleString()}` : `${data.total.toLocaleString()} found`;
        $("[data-care-count]").textContent = `${shown} ${where}.${note}`;
        renderPlaces();
    } catch (err) {
        console.error(err);
        renderState(list, "server");
    }
}

function placeCard(p, i) {
    const label = CARE_LABELS[p.category] || p.category;
    const addr = [p.address, p.postcode && `PIN ${p.postcode}`].filter(Boolean).join(" · ");
    const directions = `https://www.google.com/maps/dir/?api=1&destination=${p.lat},${p.lon}`;
    const website = /^https?:\/\//i.test(p.website) ? p.website : "";
    return `
    <article class="place" data-place="${i}">
        <div class="place-top">
            <h3>${esc(p.name)}</h3>
            ${p.distance_km !== null ? `<span class="distance">${p.distance_km} km</span>` : ""}
        </div>
        <div class="place-meta">
            <span class="badge cat-${esc(p.category)}">${esc(label)}</span>
            ${p.speciality ? `<span class="badge badge-db">${esc(titleCase(p.speciality.replace(/_/g, " ")))}</span>` : ""}
        </div>
        <p>${esc(addr || p.city)}</p>
        ${p.opening_hours ? `<p>🕒 ${esc(p.opening_hours)}</p>` : ""}
        <div class="place-actions">
            <a class="btn btn-primary btn-sm" href="${directions}" target="_blank" rel="noopener">Directions ↗</a>
            ${website ? `<a class="btn btn-ghost btn-sm" href="${esc(website)}" target="_blank" rel="noopener">Website ↗</a>` : ""}
        </div>
    </article>`;
}

function renderPlaces() {
    const list = $("[data-care-list]");
    if (!state.places.length) {
        list.innerHTML = `
            <div class="state">
                <div class="state-icon" aria-hidden="true">📍</div>
                <h2>No places found</h2>
                <p>Try another category or city, or search on Google Maps.</p>
                <div class="state-actions"><a class="btn btn-primary" href="${mapsSearchUrl(state.care.specialist || "hospital")}" target="_blank" rel="noopener">Search Google Maps ↗</a></div>
            </div>`;
    } else {
        list.innerHTML = state.places.map(placeCard).join("");
    }
    renderMap();
}

function renderMap() {
    if (!window.L) return;
    const el = $("[data-care-map]");
    if (!state.map) {
        state.map = L.map(el, { scrollWheelZoom: false });
        // Esri street map tiles (no API key). openstreetmap.org's own tile
        // servers block apps served from localhost or tunnels, and CARTO now
        // needs a key. Place data is still from OpenStreetMap.
        L.tileLayer("https://server.arcgisonline.com/ArcGIS/rest/services/World_Street_Map/MapServer/tile/{z}/{y}/{x}", {
            maxZoom: 19,
            attribution: 'Map tiles &copy; <a href="https://www.esri.com">Esri</a> · Places &copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors',
        }).addTo(state.map);
        state.markers = L.layerGroup().addTo(state.map);
    }
    state.map.invalidateSize();
    state.markers.clearLayers();

    const points = [];
    state.places.forEach((p, i) => {
        const marker = L.circleMarker([p.lat, p.lon], {
            radius: 7, weight: 2, color: "#fff", fillColor: CARE_COLORS[p.category] || "#0b7a6a", fillOpacity: 0.95,
        }).bindPopup(`<b>${esc(p.name)}</b><br>${esc(CARE_LABELS[p.category] || "")}`);
        marker.on("click", () => focusPlace(i, false));
        marker.addTo(state.markers);
        p._marker = marker;
        points.push([p.lat, p.lon]);
    });
    if (state.care.lat !== null) {
        L.circleMarker([state.care.lat, state.care.lon], { radius: 8, color: "#fff", weight: 3, fillColor: "#2563eb", fillOpacity: 1 })
            .bindPopup("You are here").addTo(state.markers);
        points.push([state.care.lat, state.care.lon]);
    }
    if (points.length) state.map.fitBounds(points, { padding: [30, 30], maxZoom: 15 });
    else if (state.cities?.length) state.map.setView([28.6, 77.25], 10);
}

function focusPlace(i, fromList = true) {
    const p = state.places[i];
    if (!p) return;
    $$(".place.focus").forEach((el) => el.classList.remove("focus"));
    const card = $(`[data-place="${i}"]`);
    card?.classList.add("focus");
    if (fromList && state.map && p._marker) {
        state.map.setView([p.lat, p.lon], Math.max(state.map.getZoom(), 15));
        p._marker.openPopup();
    } else {
        card?.scrollIntoView({ behavior: "smooth", block: "nearest" });
    }
}

function locate() {
    if (!navigator.geolocation) { toast("Location isn’t available in this browser"); return; }
    toast("Finding your location…");
    navigator.geolocation.getCurrentPosition((pos) => {
        state.care.lat = +pos.coords.latitude.toFixed(5);
        state.care.lon = +pos.coords.longitude.toFixed(5);
        renderCareControls();
        loadPlaces();
    }, () => toast("Couldn’t get your location. Please pick a city instead."), { timeout: 10000 });
}

/* ---------------- pharmacy & labs ---------------- */
async function openPharmacy(preset) {
    const p = state.pharm;
    if (preset && STORE_META[preset]) p.types = new Set([preset]);  // e.g. #/pharmacy/lab
    if (!state.storeCities) {
        try {
            state.storeCities = (await api("/stores/cities")).cities || [];
        } catch (err) {
            console.error(err);
            renderState($("[data-pharm-list]"), "server");
            return;
        }
    }
    const names = state.storeCities.map((c) => c.name);
    if (p.lat === null && !names.includes(p.city) && names.length) p.city = names[0];
    renderPharmControls();
    loadStores();
}

function renderPharmControls(data) {
    const p = state.pharm;
    const near = p.lat !== null;
    $("[data-pharm-cities]").innerHTML = state.storeCities.map((c) =>
        `<button type="button" class="chip ${!near && p.city === c.name ? "active" : ""}" data-pharm-city="${esc(c.name)}">
            ${esc(c.name)} <small>${c.count.toLocaleString()}</small></button>`).join("")
        + (near ? `<button type="button" class="chip active">📍 Near you</button>` : "");

    $("[data-pharm-radius-row]").hidden = !near;
    $("[data-pharm-radius]").innerHTML = RADII.map((r) =>
        `<button type="button" class="tab ${p.radius === r ? "active" : ""}" data-pharm-radius-km="${r}">${r} km</button>`).join("");

    const counts = data?.counts || {};
    const all = Object.values(counts).reduce((a, b) => a + b, 0);
    $("[data-pharm-types]").innerHTML =
        `<button type="button" class="tab ${p.types.size === 0 ? "active" : ""}" data-pharm-type="">All${data ? `<small>${all}</small>` : ""}</button>`
        + Object.entries(STORE_META).map(([key, m]) =>
            `<button type="button" class="tab ${p.types.has(key) ? "active" : ""}" data-pharm-type="${key}" aria-pressed="${p.types.has(key)}">
                ${m.icon} ${esc(m.plural)}${data ? `<small>${counts[key] || 0}</small>` : ""}</button>`).join("");

    const oc = data?.ownership_counts || {};
    $("[data-pharm-owners]").innerHTML = [["", "All"], ["government", "Government"], ["private", "Private"]].map(([key, label]) =>
        `<button type="button" role="radio" aria-checked="${p.ownership === key}" class="${p.ownership === key ? "active" : ""}" data-pharm-owner="${key}">
            ${label}${data && key ? `<small>${oc[key] || 0}</small>` : ""}</button>`).join("");

    $("[data-pharm-open]").checked = p.openNow;
    $("[data-pharm-search] input").value = p.q;
    $("[data-pharm-legend]").innerHTML = Object.entries(STORE_META).map(([key, m]) =>
        `<span><i class="dot dot-${key}"></i>${esc(m.plural)}</span>`).join("")
        + `<span><i class="dot square" style="background:#7a8794"></i>Government</span>`;
}

async function loadStores() {
    const p = state.pharm;
    const list = $("[data-pharm-list]");
    list.innerHTML = skeletons(3);
    $("[data-pharm-summary]").textContent = "";

    const params = new URLSearchParams({ limit: "120" });
    if (p.lat !== null) { params.set("lat", p.lat); params.set("lon", p.lon); params.set("radius_km", p.radius); } else params.set("city", p.city);
    if (p.types.size) params.set("types", [...p.types].join(","));
    if (p.ownership) params.set("ownership", p.ownership);
    if (p.q) params.set("q", p.q);
    if (p.openNow) params.set("open_now", "true");

    try {
        const data = await api(`/stores?${params}`);
        state.stores = data.results || [];
        renderPharmControls(data);
        const where = p.lat !== null ? `within ${p.radius} km of you` : `in ${p.city}`;
        const gov = state.stores.filter((s) => s.ownership === "government").length;
        const open = state.stores.filter((s) => s.open_now === true).length;
        const shown = state.stores.length < data.total ? `Showing <b>${state.stores.length}</b> of ${data.total.toLocaleString()}` : `<b>${data.total.toLocaleString()}</b> found`;
        $("[data-pharm-summary]").innerHTML =
            `<span>${shown} ${esc(where)}</span><span>·</span><span>${gov} government</span><span>·</span><span>${open} open now</span>`;
        renderStores();
    } catch (err) {
        console.error(err);
        renderState(list, "server");
    }
}

function openBadge(s) {
    if (s.open_24x7) return `<span class="badge badge-open">Open 24×7</span>`;
    if (s.open_now === true) return `<span class="badge badge-open">Open now</span>`;
    if (s.open_now === false) return `<span class="badge badge-closed">Closed now</span>`;
    return `<span class="badge badge-unknown">Hours not listed</span>`;
}

function storeCard(s, i) {
    const m = STORE_META[s.type] || { label: s.type, icon: "" };
    const gov = s.ownership === "government";
    const addr = [s.address, s.postcode && `PIN ${s.postcode}`].filter(Boolean).join(" · ");
    const website = /^https?:\/\//i.test(s.website) ? s.website : "";
    const directions = `https://www.google.com/maps/dir/?api=1&destination=${s.lat},${s.lon}`;
    const dist = s.distance_km !== null
        ? `<span class="distance">${s.distance_km < 1 ? Math.round(s.distance_km * 1000) + " m" : s.distance_km.toFixed(1) + " km"} <span class="walk">· ${s.walk_min} min walk</span></span>` : "";
    return `
    <article class="place" data-store="${i}">
        <div class="place-top"><h3>${esc(s.name)}</h3>${dist}</div>
        <div class="place-meta">
            <span class="badge type-${esc(s.type)}">${m.icon} ${esc(m.label)}</span>
            <span class="badge ${gov ? "badge-gov" : "badge-private"}" title="${gov ? "Run by the government" : "Not marked as government"}">${gov ? "🏛️ Government" : "Private"}</span>
            ${openBadge(s)}
            ${s.chain ? `<span class="badge badge-chain">${esc(s.chain)}</span>` : ""}
        </div>
        ${s.jan_aushadhi ? `<p>Jan Aushadhi Kendra: generic medicines at government prices.</p>` : ""}
        ${s.collection_only ? `<p>Sample collection point: samples are tested at another lab.</p>` : ""}
        ${s.speciality ? `<p>${esc(titleCase(s.speciality))}</p>` : ""}
        <p>${esc(addr || s.city)}</p>
        ${s.opening_hours && !s.open_24x7 ? `<p>🕒 ${esc(s.opening_hours)}</p>` : ""}
        <div class="place-actions">
            <a class="btn btn-primary btn-sm" href="${directions}" target="_blank" rel="noopener">Directions ↗</a>
            ${website ? `<a class="btn btn-ghost btn-sm" href="${esc(website)}" target="_blank" rel="noopener">Website ↗</a>` : ""}
        </div>
    </article>`;
}

function renderStores() {
    const list = $("[data-pharm-list]");
    const p = state.pharm;
    if (!state.stores.length) {
        const tips = [];
        if (p.openNow) tips.push("turn off “Open now” (many places don’t list their hours)");
        if (p.ownership === "government") tips.push("include private stores");
        if (p.lat !== null && p.radius < 10) tips.push("widen the distance");
        const query = p.types.has("lab") || p.types.has("imaging") ? "diagnostic lab" : "pharmacy";
        list.innerHTML = `
            <div class="state">
                <div class="state-icon" aria-hidden="true">💊</div>
                <h2>Nothing found with these filters</h2>
                <p>${tips.length ? "Try to " + esc(tips.join(", or ")) + "." : "Try another city or type."}</p>
                <div class="state-actions"><a class="btn btn-primary" href="https://www.google.com/maps/search/?api=1&query=${encodeURIComponent(query + " near me")}" target="_blank" rel="noopener">Search Google Maps ↗</a></div>
            </div>`;
    } else {
        list.innerHTML = state.stores.map(storeCard).join("");
    }
    renderStoreMap();
}

function renderStoreMap() {
    if (!window.L) return;
    if (!state.pmap) {
        state.pmap = L.map($("[data-pharm-map]"), { scrollWheelZoom: false });
        L.tileLayer("https://server.arcgisonline.com/ArcGIS/rest/services/World_Street_Map/MapServer/tile/{z}/{y}/{x}", {
            maxZoom: 19,
            attribution: 'Map tiles &copy; <a href="https://www.esri.com">Esri</a> · Places &copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors',
        }).addTo(state.pmap);
        state.pmarkers = L.layerGroup().addTo(state.pmap);
    }
    state.pmap.invalidateSize();
    state.pmarkers.clearLayers();
    const points = [];
    state.stores.forEach((s, i) => {
        const gov = s.ownership === "government";
        const icon = L.divIcon({ className: "pin-wrap", html: `<div class="pin pin-${esc(s.type)}${gov ? " gov" : ""}"></div>`, iconSize: [18, 18], iconAnchor: [9, 9] });
        const marker = L.marker([s.lat, s.lon], { icon, title: s.name })
            .bindPopup(`<b>${esc(s.name)}</b><br>${esc(STORE_META[s.type]?.label || "")}${gov ? " · Government" : ""}`);
        marker.on("click", () => focusStore(i, false));
        marker.addTo(state.pmarkers);
        s._marker = marker;
        points.push([s.lat, s.lon]);
    });
    if (state.pharm.lat !== null) {
        const you = L.divIcon({ className: "pin-wrap", html: `<div class="pin-you"></div>`, iconSize: [22, 22], iconAnchor: [11, 11] });
        L.marker([state.pharm.lat, state.pharm.lon], { icon: you, title: "You are here" }).bindPopup("You are here").addTo(state.pmarkers);
        points.push([state.pharm.lat, state.pharm.lon]);
    }
    if (points.length) state.pmap.fitBounds(points, { padding: [30, 30], maxZoom: 15 });
    else state.pmap.setView([28.6, 77.25], 10);
}

function focusStore(i, fromList = true) {
    const s = state.stores[i];
    if (!s) return;
    $$("[data-store].focus").forEach((el) => el.classList.remove("focus"));
    const card = $(`[data-store="${i}"]`);
    card?.classList.add("focus");
    if (fromList && state.pmap && s._marker) {
        state.pmap.setView([s.lat, s.lon], Math.max(state.pmap.getZoom(), 16));
        s._marker.openPopup();
    } else {
        card?.scrollIntoView({ behavior: "smooth", block: "nearest" });
    }
}

function locatePharmacy() {
    if (!navigator.geolocation) { toast("Location isn’t available in this browser"); return; }
    toast("Finding your location…");
    navigator.geolocation.getCurrentPosition((pos) => {
        state.pharm.lat = +pos.coords.latitude.toFixed(5);
        state.pharm.lon = +pos.coords.longitude.toFixed(5);
        loadStores();
    }, () => toast("Couldn’t get your location. Please pick a city instead."), { timeout: 10000 });
}

document.addEventListener("click", (e) => {
    const t = e.target;
    const city = t.closest("[data-pharm-city]");
    const type = t.closest("[data-pharm-type]");
    const owner = t.closest("[data-pharm-owner]");
    const radius = t.closest("[data-pharm-radius-km]");
    const card = t.closest("[data-store]");
    const p = state.pharm;
    if (city) {
        p.city = city.dataset.pharmCity;
        p.lat = p.lon = null;
        save("khurakh.city", p.city);
        loadStores();
    } else if (type) {
        const key = type.dataset.pharmType;
        if (!key) p.types.clear();
        else if (p.types.has(key)) p.types.delete(key);
        else p.types.add(key);
        loadStores();
    } else if (owner) {
        p.ownership = owner.dataset.pharmOwner;
        if (parseHash().page !== "pharmacy") return;
        loadStores();
    } else if (radius) {
        p.radius = +radius.dataset.pharmRadiusKm;
        loadStores();
    } else if (t.closest("[data-pharm-locate]")) {
        locatePharmacy();
    } else if (card && !t.closest("a")) {
        focusStore(+card.dataset.store);
    }
});

document.addEventListener("change", (e) => {
    if (e.target.matches("[data-pharm-open]")) {
        state.pharm.openNow = e.target.checked;
        loadStores();
    }
});

document.addEventListener("submit", (e) => {
    if (!e.target.matches("[data-pharm-search]")) return;
    e.preventDefault();
    state.pharm.q = e.target.q.value.trim();
    loadStores();
});

/* ---------------- chat ---------------- */
function addMessage(role, html) {
    const log = $("[data-chat-log]");
    const row = document.createElement("div");
    row.className = `msg ${role}`;
    row.innerHTML = `<div class="bubble">${html}</div>`;
    log.appendChild(row);
    log.scrollTop = log.scrollHeight;
    return row;
}

async function askQuestion(question, fromLink = false) {
    question = String(question || "").trim();
    if (!question || state.chatBusy) return;
    if (fromLink) history.replaceState(null, "", "#/ask");

    state.chatBusy = true;
    $("[data-suggestions]").hidden = true;
    addMessage("user", esc(question));
    const typing = addMessage("bot", `<span class="typing" aria-label="Thinking"><i></i><i></i><i></i></span>`);

    try {
        const data = await api("/chat", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ message: question }),
        });
        const reply = String(data.reply || "");
        if (data.error === "rate_limited") {
            typing.querySelector(".bubble").innerHTML =
                "You’ve asked a lot of questions in a short time. Please wait a minute and try again.";
        } else if (!reply || reply.startsWith("Error:")) {
            console.warn(reply);
            typing.querySelector(".bubble").innerHTML =
                "Sorry, the assistant isn’t available right now. Please try again in a moment.";
        } else {
            typing.querySelector(".bubble").innerHTML = md(reply);
        }
    } catch (err) {
        console.error(err);
        typing.querySelector(".bubble").innerHTML = "I can’t reach the server. Make sure the backend is running.";
    } finally {
        state.chatBusy = false;
        $("[data-chat-log]").scrollTop = $("[data-chat-log]").scrollHeight;
    }
}

/* ---------------- events ---------------- */
document.addEventListener("submit", (e) => {
    const form = e.target;
    if (form.matches("[data-search-form]")) {
        e.preventDefault();
        const q = form.q.value.trim();
        if (!q) { form.q.focus(); return; }
        form.q.blur();
        go(`#/search/${encodeURIComponent(q)}`);
    } else if (form.matches("[data-chat-form]")) {
        e.preventDefault();
        const input = form.message;
        const q = input.value.trim();
        if (!q) return;
        input.value = "";
        askQuestion(q);
    }
});

document.addEventListener("click", (e) => {
    const t = e.target.closest("[data-search],[data-compare],[data-open],[data-remove],[data-ask],[data-action]");
    if (!t) return;

    if (t.dataset.search !== undefined) {
        go(`#/search/${encodeURIComponent(t.dataset.search)}`);
    } else if (t.dataset.compare !== undefined) {
        e.stopPropagation();
        const med = resultAt(t.dataset.compare);
        if (!med) return;
        toggleCompare(med);
        const added = inCompare(med);
        t.className = `btn btn-sm ${added ? "btn-added" : "btn-outline"}`;
        t.textContent = added ? "✓ Added" : "+ Compare";
    } else if (t.dataset.open !== undefined) {
        const med = resultAt(t.dataset.open);
        if (med) openMedicine(med);
    } else if (t.dataset.remove !== undefined) {
        state.compare.splice(+t.dataset.remove, 1);
        persistCompare();
        renderCompare();
    } else if (t.dataset.ask !== undefined) {
        askQuestion(t.dataset.ask);
    } else {
        switch (t.dataset.action) {
            case "toggle-current": toggleCompare(state.current); renderDetail(); break;
            case "clear-compare": state.compare = []; persistCompare(); renderCompare(); break;
            case "open-camera": openCamera(); break;
            case "close-camera": stopCamera(); break;
            case "capture": capture(); break;
            case "reset-scan": resetScan(); break;
            case "scan": runScan(); break;
            case "retry": route(); break;
            case "ai-search": loadAiSummary(); break;
            case "back": if (history.length > 1) history.back(); else go("#/"); break;
        }
    }
});

// Find care controls
document.addEventListener("click", (e) => {
    const city = e.target.closest("[data-care-city]");
    const cat = e.target.closest("[data-care-cat]");
    const place = e.target.closest("[data-place]");
    if (city) {
        state.care.city = city.dataset.careCity;
        state.care.lat = state.care.lon = null;
        save("khurakh.city", state.care.city);
        renderCareControls();
        loadPlaces();
    } else if (cat) {
        state.care.category = cat.dataset.careCat;
        renderCareControls();
        loadPlaces();
    } else if (place && !e.target.closest("a")) {
        focusPlace(+place.dataset.place);
    } else if (e.target.closest('[data-action="locate"]')) {
        locate();
    }
});

document.addEventListener("submit", (e) => {
    if (!e.target.matches("[data-care-search]")) return;
    e.preventDefault();
    state.care.q = e.target.q.value.trim();
    loadPlaces();
});

document.addEventListener("keydown", (e) => {
    if ((e.key === "Enter" || e.key === " ") && e.target.matches(".result")) {
        e.preventDefault();
        e.target.click();
    }
});

function setupDropzone() {
    const zone = $("[data-dropzone]");
    $("[data-file-input]").addEventListener("change", (e) => loadImage(e.target.files[0]));
    ["dragenter", "dragover"].forEach((ev) => zone.addEventListener(ev, (e) => { e.preventDefault(); zone.classList.add("drag"); }));
    ["dragleave", "drop"].forEach((ev) => zone.addEventListener(ev, (e) => { e.preventDefault(); zone.classList.remove("drag"); }));
    zone.addEventListener("drop", (e) => loadImage(e.dataTransfer.files[0]));
}

window.addEventListener("hashchange", route);
document.addEventListener("DOMContentLoaded", () => {
    setupDropzone();
    persistCompare();
    route();
});
