/* =========================================================
   Khurakh frontend
   Hash routes: #/  #/search/<q>  #/category/<name>  #/medicine/<name>
                #/scan  #/ask[/<question>]  #/compare  #/browse  #/about  #/mymeds
   ========================================================= */

// When the backend serves this page (port 8000 or a shared/forwarded link),
// call the API on the same address. When opened from a separate dev server
// (e.g. python -m http.server 5500 or Live Server), call the local backend.
const API = (location.port === "5500" || location.protocol === "file:") ? "http://127.0.0.1:8000" : "";
const MAX_COMPARE = 4;

const POPULAR = ["Dolo 650", "Crocin", "Pan 40", "Azithral 500", "Combiflam"];

const CATEGORY_INFO = {
    "PAIN ANALGESICS": { label: "Pain & fever", icon: "pain" },
    "ANTI INFECTIVES": { label: "Infections", icon: "germ" },
    "RESPIRATORY": { label: "Cough, cold & breathing", icon: "breath" },
    "CARDIAC": { label: "Heart & blood pressure", icon: "heart" },
    "NEURO CNS": { label: "Brain & nerves", icon: "nerve" },
    "GASTRO INTESTINAL": { label: "Stomach & digestion", icon: "food" },
    "DERMA": { label: "Skin care", icon: "lotion" },
    "OPHTHAL": { label: "Eye care", icon: "eye" },
    "VITAMINS MINERALS NUTRIENTS": { label: "Vitamins & supplements", icon: "leaf" },
    "ANTI DIABETIC": { label: "Diabetes", icon: "drop" },
    "UROLOGY": { label: "Kidney & urinary", icon: "kidney" },
    "ANTI NEOPLASTICS": { label: "Cancer care", icon: "ribbon" },
    "BLOOD RELATED": { label: "Blood related", icon: "tube" },
    "GYNAECOLOGICAL": { label: "Women's health", icon: "female" },
    "HORMONES": { label: "Hormones & thyroid", icon: "molecule" },
    "SEX STIMULANTS REJUVENATORS": { label: "Sexual wellness", icon: "rings" },
    "ANTI MALARIALS": { label: "Malaria", icon: "bug" },
    "OTOLOGICALS": { label: "Ear care", icon: "ear" },
    "OPHTHAL OTOLOGICALS": { label: "Eye & ear care", icon: "eye" },
    "VACCINES": { label: "Vaccines", icon: "syringe" },
    "STOMATOLOGICALS": { label: "Mouth & dental", icon: "tooth" },
    "OTHERS": { label: "Others", icon: "inside" },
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
    pharmacy: { label: "Pharmacy", plural: "Pharmacies", icon: "shop" },
    general_store: { label: "Medicine store", plural: "Medicine stores", icon: "inside" },
    medical_supply: { label: "Medical supplies", plural: "Medical supplies", icon: "kit" },
    lab: { label: "Diagnostic lab", plural: "Labs", icon: "flask" },
    imaging: { label: "Imaging & scans", plural: "Imaging & scans", icon: "scan" },
    blood_bank: { label: "Blood bank", plural: "Blood banks", icon: "drop" },
};
const STORES_PER_PAGE = 20;
const RADII = [1, 2, 5, 10];
const CARE_TYPES = [["hospital", "Hospitals", "hospital"], ["clinic", "Clinics", "clinic"], ["doctors", "Doctors", "doctor"], ["dentist", "Dentists", "tooth"], ["pharmacy", "Pharmacies", "shop"]];
const CARE_COLORS = { hospital: "#c01c1c", clinic: "#14181f", doctors: "#5b2bc9", dentist: "#0b7285", pharmacy: "#0a7a4b" };

/* ---------------- state ---------------- */
const state = {
    results: [],
    resultsKey: "",
    cache: new Map(),
    compare: load("khurakh.compare", [], sessionStorage),
    current: load("khurakh.current", null, sessionStorage),
    categories: null,
    chatBusy: false,
    chat: load("khurakh.chat", [], sessionStorage),
    about: load("khurakh.about", { age: "", pregnant: false, conditions: "", medicines: "" }, sessionStorage),
    listening: null,
    cropper: null,
    stream: null,
    scanFile: null,
    care: { city: load("khurakh.city", ""), category: "", q: "", lat: null, lon: null, specialist: "", shown: 20, map: false },
    cities: null,
    places: [],
    map: null,
    markers: null,
    search: null,
    aiCache: new Map(),
    pharm: { city: load("khurakh.city", ""), types: new Set(), ownership: "", q: "", lat: null, lon: null, radius: 2, openNow: false, shown: STORES_PER_PAGE, map: false },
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
    return CATEGORY_INFO[String(name).toUpperCase()] || { label: titleCase(name), icon: "inside" };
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

function decode(text) {
    try { return decodeURIComponent(text); } catch { return text; }
}

function parseHash() {
    const raw = location.hash.replace(/^#\/?/, "");
    const [page, ...rest] = raw.split("/");
    return { page: page || "home", arg: rest.length ? decode(rest.join("/")) : "" };
}

function showPage(name) {
    $$("[data-page]").forEach((s) => { s.hidden = s.dataset.page !== name; });
    $$("[data-nav]").forEach((a) => a.classList.toggle("active", a.dataset.nav === name));
    $(".header-search").hidden = name === "home";
    if (name !== "results") $$("[data-search-form] input").forEach((i) => { i.value = ""; });
    if (name !== "scan") stopCamera();
    if (name !== "ask") stopListening();
    document.body.classList.toggle("on-ask", name === "ask");
    $$(".tool-btn[href]").forEach((a) => a.classList.toggle("active", name === "mymeds"));
    updateTray(name);
    window.scrollTo(0, 0);
}

function route() {
    const { page, arg } = parseHash();
    switch (page) {
        case "search": return arg ? runSearch(arg) : go("#/");
        case "category": return arg ? runCategory(arg) : go("#/browse");
        case "medicine": return openDetail(arg);
        case "mymeds": showPage("mymeds"); return openMine();
        case "scan": showPage("scan"); return resetScan();
        case "ask":
            showPage("ask");
            if (arg) askQuestion(arg, true); else renderChat();
            // On phones, don't open the keyboard over the suggestions.
            if (matchMedia("(pointer: fine)").matches) $("[data-chat-form] textarea").focus();
            return;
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
    $("[data-clear-recent]").hidden = !recent.length;
    const items = recent.length ? recent.slice(0, 4) : POPULAR;
    $("[data-quick-chips]").innerHTML = items.map((q) =>
        `<button type="button" class="chip" data-search="${esc(q)}" data-no-i18n>${recent.length ? ICON.clock : ""}${esc(q)}</button>`
    ).join("");

    const saved = mine.list.length;
    $("[data-home-meds]").textContent = !saved ? "Some medicines are dangerous together. Add yours and we’ll check them for well-known clashes."
        : saved === 1 ? "You’ve saved 1 medicine. Add the others you take to check them together."
        : `You’ve saved ${saved} medicines. See if any of them clash.`;
    $("[data-home-meds-btn]").textContent = saved ? "Open My medicines" : "Check my medicines";

    $("[data-home-asks]").innerHTML = askChips(ASK_STARTERS.slice(0, 2).concat(ASK_STARTERS[3]));

    $("[data-concerns]").innerHTML = HOME_CONCERNS.map((key) => {
        const info = catInfo(key);
        return `<a class="concern" href="#/category/${encodeURIComponent(key)}"><span class="info-icon">${icon(info.icon)}</span><span>${esc(info.label)}</span></a>`;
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
    setResultsBack("#/", "← Home");
    $("[data-results-sub]").textContent = "Searching…";
    $("[data-results]").innerHTML = skeletons();

    const key = "s:" + query.toLowerCase();
    try {
        let data = state.cache.get(key);
        if (!data) {
            data = await api(`/search?query=${encodeURIComponent(query)}`);
            state.cache.set(key, data);
        }
        // Only searches that found something: a mistyped word isn't worth offering again.
        if ((data.results || []).length && !data.ai_suggested) remember(query);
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
                <span class="muted small">${n ? (aiSuggested ? "Closest names we have; they may be a different medicine" : "From our medicine list") : ""}</span>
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

const CATEGORY_PAGE = 24, CATEGORY_MAX = 100;

function runCategory(name) {
    const info = catInfo(name);
    // Coming back from a medicine keeps the condition and how far the list was opened.
    if (state.category?.name !== name) state.category = { name, use: "", limit: CATEGORY_PAGE };
    showPage("results");
    $$("[data-search-form] input").forEach((i) => { i.value = ""; });
    $("[data-results-title]").textContent = info.label;
    setResultsBack("#/browse", "← Browse");
    return loadCategory();
}

function setResultsBack(href, label) {
    const back = $("[data-results-back]");
    back.href = href;
    back.textContent = label;
    $("[data-category-uses]").hidden = true;
}

async function loadCategory(keepList = false) {
    const c = state.category;
    const key = `c:${c.name}|${c.use}|${c.limit}`.toLowerCase();
    c.key = key;
    if (!keepList) {
        $("[data-results-sub]").textContent = "Loading…";
        $("[data-results]").innerHTML = skeletons();
    }
    // Another category, condition or page may have been opened while this loaded.
    const current = () => state.category.key === key && parseHash().page === "category";
    try {
        let data = state.cache.get(key);
        if (!data) {
            data = await api(`/class?${new URLSearchParams({ name: c.name, use: c.use, limit: c.limit })}`);
            state.cache.set(key, data);
        }
        if (!current()) return;
        setResults(key, data.results || []);
        renderCategoryUses(data);
        renderResults(catInfo(c.name).label);
        if (!state.results.length) return;
        $("[data-results-sub]").textContent = `${data.total.toLocaleString()} ${data.total === 1 ? "medicine" : "medicines"}`;
        if (state.results.length < data.total) {
            $("[data-results]").insertAdjacentHTML("beforeend", c.limit < CATEGORY_MAX
                ? `<button type="button" class="btn btn-outline btn-block" data-category-more>Show more</button>`
                : `<p class="muted small">These are the first 100. Search by name to find others.</p>`);
        }
    } catch (err) {
        console.error(err);
        if (!current()) return;
        renderState($("[data-results]"), "server");
        $("[data-results-sub]").textContent = "";
    }
}

function renderCategoryUses(data) {
    const row = $("[data-category-uses]");
    const uses = data.uses || [];
    row.hidden = uses.length < 2;
    const pill = (use, label, count) => {
        const on = state.category.use === use;
        return `<button type="button" class="pill ${on ? "active" : ""}" aria-pressed="${on}" data-category-use="${esc(use)}"><span>${esc(label)}</span><small>${count.toLocaleString()}</small></button>`;
    };
    row.firstElementChild.innerHTML = pill("", "All", data.class_total) + uses.map((u) => pill(u.name, trTerms(u.name), u.count)).join("");
}

document.addEventListener("click", (e) => {
    const use = e.target.closest("[data-category-use]");
    if (use) {
        Object.assign(state.category, { use: use.dataset.categoryUse, limit: CATEGORY_PAGE });
        loadCategory(true);
    } else if (e.target.closest("[data-category-more]")) {
        state.category.limit = Math.min(state.category.limit + CATEGORY_PAGE, CATEGORY_MAX);
        loadCategory(true);
    }
});

// A result card's index: a number for catalogue results, "ai" for the AI summary.
function resultAt(index) {
    if (index === "ai") return state.aiCache.get(state.search?.key)?.medicine;
    return state.results[+index];
}

function setResults(key, list) {
    state.resultsKey = key;
    state.results = list;
}

function renderResults(query, problem = "") {
    const list = state.results;
    const box = $("[data-results]");
    const n = list.length;

    if (!n) {
        $("[data-results-sub]").textContent = "";
        renderState(box, problem || "empty", query);
        return;
    }
    $("[data-results-sub]").textContent = `${n} match${n === 1 ? "" : "es"} found`;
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
    const top = i === 0 && med.source === "database" && med.score >= 85 && state.resultsKey.startsWith("s:") && state.results.length > 1
        ? `<span class="badge badge-top">Best match</span>` : "";
    return `
    <article class="result" data-open="${i}" tabindex="0" role="button" aria-label="View ${esc(med.name)}">
        <div>
            <div class="result-name"><h3>${esc(med.name)}</h3>${top}${med.source === "ai" ? sourceBadge(med) : ""}</div>
            ${uses ? `<p class="result-line"><b>Used for:</b> ${esc(trTerms(uses))}</p>` : ""}
            ${comp ? `<p class="result-line"><b>Contains:</b> ${esc(comp)}${med.missing_ingredients ? ` <b class="more-inside">+ more, see pack</b>` : ""}</p>` : ""}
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
            icon: "search", title: `No results for “${q}”`,
            text: "Check the spelling, try the brand name, or scan the strip instead.",
            actions: `<a class="btn btn-primary" href="#/scan">Scan the strip</a>
                      <a class="btn btn-outline" href="${askHref}">Ask AI about it</a>`,
        },
        "ai-down": {
            icon: "search", title: `“${q}” isn’t in our catalogue`,
            text: "We tried an AI lookup too, but the AI service isn’t responding right now. Try a different spelling or scan the strip.",
            actions: `<a class="btn btn-primary" href="#/scan">Scan the strip</a>
                      <a class="btn btn-outline" href="#/">Back to home</a>`,
        },
        gone: {
            icon: "search", title: "We couldn’t find that medicine",
            text: "The link may be old. Try searching for its name.",
            actions: `<a class="btn btn-primary" href="#/search/${encodeURIComponent(query)}">Search</a>`,
        },
        server: {
            icon: "alert", title: navigator.onLine ? "Can’t reach the server" : "You’re offline",
            text: navigator.onLine ? "The Khurakh server isn’t responding right now. Please try again in a moment."
                : "Search needs the internet. Your saved medicines still open from My medicines.",
            actions: `<button type="button" class="btn btn-primary" data-action="retry">Try again</button>`,
        },
    };
    const v = views[kind] || views.empty;
    box.innerHTML = `
        <div class="state">
            <div class="state-icon" aria-hidden="true">${icon(v.icon, 28)}</div>
            <h2>${v.title}</h2><p>${v.text}</p>
            <div class="state-actions">${v.actions}</div>
        </div>`;
}

/* ---------------- detail ---------------- */
function openMedicine(med) {
    state.current = med;
    save("khurakh.current", med, sessionStorage);
    go(`#/medicine/${encodeURIComponent(med.name)}`);
}

/* A medicine page can be opened from a link: use what we have, else look it up by name. */
async function openDetail(name) {
    const same = (m) => m && m.name.toLowerCase() === name.toLowerCase();
    if (!name || same(state.current)) return renderDetail();
    state.current = null;
    showPage("medicine");
    const box = $("[data-detail]");
    box.innerHTML = skeletons(2);
    let med, problem = "";
    try { med = (await api(`/medicine?name=${encodeURIComponent(name)}`)).medicine; }
    catch (err) {
        console.error(err);
        med = mine.list.find(same);
        problem = err.status === 404 ? "gone" : "server";
    }
    const now = parseHash();
    if (now.page !== "medicine" || now.arg !== name) return;
    if (!med) return renderState(box, problem, name);
    state.current = med;
    save("khurakh.current", med, sessionStorage);
    renderDetail();
}

/* One set of line icons, so the page doesn't mix emoji styles from phone to phone. */
const ICONS = {
    inside: `<path d="m10.5 20.5 10-10a4.95 4.95 0 1 0-7-7l-10 10a4.95 4.95 0 1 0 7 7Z"/><path d="m8.5 8.5 7 7"/>`,
    effects: `<path d="M22 12h-4l-3 8L9 4l-3 8H2"/>`,
    mixing: `<circle cx="9" cy="12" r="6"/><circle cx="15" cy="12" r="6"/>`,
    swap: `<path d="M3 9h15l-4-4M21 15H6l4 4"/>`,
    shield: `<path d="M12 3 5 6v5c0 4.6 2.9 8.3 7 10 4.1-1.7 7-5.4 7-10V6z"/>`,
    ask: `<path d="M21 12a8 8 0 0 1-8 8H4l1.8-3A8 8 0 1 1 21 12Z"/>`,
    compare: `<path d="M12 4v16M7 20h10M5 7h14M5 7l-3 7a3.2 3.2 0 0 0 6 0zM19 7l-3 7a3.2 3.2 0 0 0 6 0z"/>`,
    doctor: `<path d="M5 4H4v5a5 5 0 0 0 10 0V4h-1M9 14v2a5 5 0 0 0 10 0v-3"/><circle cx="19" cy="11" r="2"/>`,
    shop: `<path d="M4 10v10h16V10M3 10l2-6h14l2 6zM12 12.5v5M9.5 15h5"/>`,
    alert: `<path d="M12 4 2.5 20h19zM12 10v4M12 17h.01"/>`,
    pain: `<path d="M14 4v10.5a4 4 0 1 1-4 0V4a2 2 0 0 1 4 0Z"/>`,
    germ: `<circle cx="12" cy="12" r="5"/><path d="M12 7V3M12 21v-4M7 12H3M21 12h-4M8.5 8.5 5.6 5.6M18.4 18.4l-2.9-2.9M15.5 8.5l2.9-2.9M5.6 18.4l2.9-2.9"/>`,
    breath: `<path d="M9.6 4.6A2 2 0 1 1 11 8H2M12.6 19.4A2 2 0 1 0 14 16H2M17.5 8a2.5 2.5 0 1 1 2 4H2"/>`,
    food: `<path d="M5 3v5a3 3 0 0 0 6 0V3M8 3v18M18 13V3c-2.5 1-4 3.5-4 6.5V13h4zM18 13v8"/>`,
    heart: `<path d="M12 20S3 14.5 3 8.8A4.8 4.8 0 0 1 12 6.5a4.8 4.8 0 0 1 9 2.3C21 14.5 12 20 12 20z"/>`,
    drop: `<path d="M12 3s7 7 7 11a7 7 0 0 1-14 0c0-4 7-11 7-11z"/>`,
    lotion: `<path d="M7 11h10v9a1 1 0 0 1-1 1H8a1 1 0 0 1-1-1zM10 11V7h4v4M12 7V3h4M10 16h4"/>`,
    leaf: `<path d="M5 19C4 9 10 4 20 4c0 10-5 16-15 15zM4 21c2-5 5-8 9-10"/>`,
    nerve: `<path d="M13 2 4 14h7l-1 8 9-12h-7z"/>`,
    eye: `<path d="M2 12s3.5-7 10-7 10 7 10 7-3.5 7-10 7S2 12 2 12z"/><circle cx="12" cy="12" r="3"/>`,
    hospital: `<path d="M5 21V4a1 1 0 0 1 1-1h12a1 1 0 0 1 1 1v17M3 21h18M12 7v6M9 10h6M10 21v-4h4v4"/>`,
    clinic: `<path d="m3 11 9-7 9 7M5 10v11h14V10M12 11v6M9 14h6"/>`,
    tooth: `<path d="M12 5.5C10 4 7.5 3 5.7 4.5 3.5 6.5 4.5 10 5.5 12.5 6.4 14.8 6.2 21 8.2 21S10 15 12 15s1.800 6 3.800 6 1.800-6.200 2.700-8.500c1-2.500 2-6-.2-8C16.500 3 14 4 12 5.500z"/>`,
    phone: `<path d="M8 3H5a2 2 0 0 0-2 2c0 9 7 16 16 16a2 2 0 0 0 2-2v-3l-5-2-2 2.500A13 13 0 0 1 7.500 10L10 8z"/>`,
    kidney: `<path d="M9 4C5 4 3 7.500 3 11.500S5 20 8.500 20c2.500 0 3-2 3-3.500 0-2-2-2.500-2-4.500s2-2.500 2-4.500S11 4 9 4zM11.500 12H15a3 3 0 0 1 3 3v6"/>`,
    ribbon: `<path d="M7 21 15.500 8.500C17 6 15 3 12 3S7 6 8.500 8.500L17 21M9.500 10c1.500-1 3.500-1 5 0"/>`,
    tube: `<path d="M8 3h8M9 3v15a3 3 0 0 0 6 0V3M9 12h6"/>`,
    female: `<circle cx="12" cy="8.500" r="5.500"/><path d="M12 14v8M8.500 18h7"/>`,
    molecule: `<circle cx="12" cy="6" r="3"/><circle cx="5.500" cy="17" r="3"/><circle cx="18.500" cy="17" r="3"/><path d="m10.500 8.600-3.500 5.800M13.500 8.600l3.500 5.800M8.500 17h7"/>`,
    rings: `<path d="M9 18S3 14 3 9.800A3.300 3.300 0 0 1 9 8a3.300 3.300 0 0 1 6 1.800C15 14 9 18 9 18zM16 6.500a3.200 3.200 0 0 1 5 2.700c0 3-2.500 5.500-4.500 7.300"/>`,
    bug: `<ellipse cx="12" cy="14" rx="4.500" ry="6"/><path d="M9 9a3 3 0 0 1 6 0M12 9v11M7.500 13H3M21 13h-4.500M8 17l-4 3M16 17l4 3M8 10.500 4.500 7M16 10.500 19.500 7"/>`,
    ear: `<path d="M6 9a6 6 0 1 1 12 0c0 4-4 4.500-4 8a3.500 3.500 0 0 1-6.500 1.800M9.500 9.500a2.500 2.500 0 0 1 5 0c0 2-2.500 2-2.500 4"/>`,
    syringe: `<path d="m17 3 4 4M19 5l-3 3M9 7l8 8M11 9l-6 6v4h4l6-6 1.500-1.500M3 21l2-2M13 5l6 6"/>`,
    search: `<circle cx="11" cy="11" r="7"/><path d="m20 20-4-4"/>`,
    stop: `<circle cx="12" cy="12" r="9"/><path d="M6 6l12 12"/>`,
    clock: `<circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 2"/>`,
    sound: `<path d="M4 9v6h4l5 4V5L8 9zM16.5 9a4 4 0 0 1 0 6M19 6.5a8 8 0 0 1 0 11"/>`,
    kit: `<path d="M4 8h16v11H4zM9 8V5h6v3M12 11v5M9.5 13.5h5"/>`,
    flask: `<path d="M9 3h6M10 3v6L5 18a2 2 0 0 0 2 3h10a2 2 0 0 0 2-3l-5-9V3M8 14h8"/>`,
    pin: `<path d="M20 10c0 6-8 12-8 12s-8-6-8-12a8 8 0 0 1 16 0Z"/><circle cx="12" cy="10" r="3"/>`,
    scan: `<path d="M4 8V5a1 1 0 0 1 1-1h3M16 4h3a1 1 0 0 1 1 1v3M20 16v3a1 1 0 0 1-1 1h-3M8 20H5a1 1 0 0 1-1-1v-3M8 12h8"/>`,
};
const icon = (name, size = 22) => `<svg viewBox="0 0 24 24" width="${size}" height="${size}" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">${ICONS[name]}</svg>`;
const LISTEN = `${icon("sound", 18)} Listen`;
const MAX_EFFECTS = 6; // side effects shown before "Show all"

function infoBlock(name, title, body) {
    return `<section class="card info"><h2><span class="info-icon">${icon(name)}</span><span>${title}</span></h2>${body}</section>`;
}

function warnNote(html) {
    return `<div class="note">${icon("alert", 20)}<span>${html}</span></div>`;
}

// Commas inside brackets belong to one item: "Insomnia (difficulty in sleeping, waking)".
const splitList = (v) => clean(v).split(/,\s*(?![^(]*\))/).filter(Boolean);

/* "Amoxycillin (500mg), Clavulanic Acid (125mg)" as rows with the strength on the right. */
function ingredientRows(composition) {
    return `<ul class="ingredients">${splitList(composition).map((part) => {
        const [, name, strength] = part.match(/^(.*?)\s*\(([^()]*)\)$/) || [null, part, ""];
        return `<li><span>${esc(name)}</span>${strength && !EMPTY.has(strength.toLowerCase()) ? `<b>${esc(strength)}</b>` : ""}</li>`;
    }).join("")}</ul>`;
}

function effectTags(sideEffects) {
    const all = splitList(sideEffects).map((e) => `<li>${esc(trTerms(e))}</li>`);
    const list = (items) => `<ul class="tags">${items.join("")}</ul>`;
    return all.length <= MAX_EFFECTS + 1 ? list(all)
        : `${list(all.slice(0, MAX_EFFECTS))}<details class="more"><summary>Show ${all.length - MAX_EFFECTS} more</summary>${list(all.slice(MAX_EFFECTS))}</details>`;
}

function renderDetail() {
    const med = state.current;
    if (!med) return go("#/");
    showPage("medicine");

    const price = money(med.price);
    const isAI = med.source === "ai";
    const alts = alternatives(med);
    // Our source never lists more than two, so two may not be all of them.
    const twoListed = med.source === "database" && !med.composition_status && !med.missing_ingredients && clean(med.composition).split("),").length === 2;
    const saved = mine.has(med.name), added = inCompare(med);
    const askQ = `Explain ${med.name} in simple language: what it is used for, how to take it, and common side effects.`;
    const specialist = CLASS_SPECIALIST[String(med.therapeutic_class || "").toUpperCase()] || "General physician";
    const small = (t) => `<p class="muted small">${t}</p>`;

    $("[data-detail]").innerHTML = `
        <button type="button" class="back back-btn" data-action="back">← Back</button>
        <div data-my-clash></div>
        <div class="card detail-hero">
            <div class="detail-facts">
                <div class="detail-badges">${sourceBadge(med)}${med.scanned ? `<span class="badge badge-top">${icon("scan", 14)} <span>From your scan</span></span>` : ""}</div>
                <h1>${esc(med.name)}</h1>
                ${has(med.manufacturer) ? `<p class="muted maker"><span>Made by</span> <span data-no-i18n>${esc(clean(med.manufacturer))}</span></p>` : ""}
                <h2 class="label">Used for</h2>
                ${!has(med.uses) ? `<p class="muted">Not listed</p>` : isAI ? `<div class="uses">${md(med.uses)}</div>` : `<p class="uses">${esc(trTerms(clean(med.uses)))}</p>`}
                ${price ? `<p class="price">${price} <small>Listed price. Shops may charge a different amount.</small></p>` : ""}
            </div>
            <div class="detail-actions">
                <button type="button" class="btn btn-block ${saved ? "btn-added" : "btn-primary"}" data-med-toggle>${saved ? "✓ In My medicines" : "+ Add to My medicines"}</button>
                <div class="quick">
                    <a href="#/ask/${encodeURIComponent(askQ)}">${icon("ask")}<span>Ask AI</span></a>
                    <button type="button" class="${added ? "on" : ""}" aria-pressed="${added}" data-action="toggle-current">${icon("compare")}<span>${added ? "Added" : "Compare"}</span></button>
                    <a href="#/care/${encodeURIComponent(specialist)}">${icon("doctor")}<span>Doctor</span></a>
                    <a href="#/pharmacy/pharmacy">${icon("shop")}<span>Pharmacy</span></a>
                </div>
            </div>
            <div class="detail-notes">
                ${med.strength_unclear ? warnNote("<b>Check the strength on your strip.</b> We recognised the brand but couldn’t read its strength, so your medicine may be a different strength from this one.") : ""}
                ${med.missing_ingredients ? warnNote("<b>Ingredient missing from this page.</b> The name shows this medicine has more ingredients than we list. Read the full list on the pack before taking it with any other medicine, as both could contain the same ingredient.") : ""}
                ${med.composition_status === "varies" ? warnNote("<b>Ingredients differ by maker.</b> More than one medicine is sold under this name. Go by the ingredients on your pack, not this page.") : ""}
                ${med.habit_forming ? warnNote("<b>Habit forming.</b> Take only as prescribed and don’t stop suddenly without your doctor’s advice.") : ""}
                ${isAI ? `<div class="note note-ai"><span>✦</span><span>This medicine isn’t in our catalogue, so this summary was written by AI. It may be incomplete or wrong. Please confirm with a pharmacist.</span></div>` : ""}
            </div>
        </div>

        <div class="info-grid">
            ${infoBlock("inside", "What’s inside", has(med.composition)
                ? ingredientRows(med.composition)
                    + (med.composition_inferred ? small("Matched from its substitutes. Check the strip to confirm the strength.") : "")
                    + (med.composition_status === "worked_out" ? small("We worked out the last ingredient from medicines with the same ingredients and strengths. Check the pack to confirm.") : "")
                    + (twoListed ? small("We can list only two ingredients. Check the pack for any others.") : "")
                : `<p class="muted">Not listed. Check the pack.</p>`)}
            ${infoBlock("mixing", "Mixing with other medicines", `<div data-mixing><p class="muted">Loading…</p></div>`)}
            ${infoBlock("effects", "Side effects", (!has(med.side_effects) ? `<p class="muted">Not listed</p>` : isAI ? md(med.side_effects) : effectTags(med.side_effects))
                + `<p class="urgent"><span>Swollen face, trouble breathing or a sudden bad rash?</span> <a href="tel:112">Call 112 now</a></p>`)}
            ${isAI && has(med.precautions) ? infoBlock("shield", "Precautions", md(med.precautions)) : ""}
            ${infoBlock("swap", "Alternatives", alts.length
                ? `<div class="alt-list">${alts.map((a) => `<button type="button" data-search="${esc(a)}"><span data-no-i18n>${esc(titleCase(a))}</span><span aria-hidden="true">→</span></button>`).join("")}</div>${small("Ask your doctor or pharmacist before you switch.")}`
                : `<p class="muted">No alternatives listed</p>`)}
        </div>

        <p class="detail-foot muted small">For information only. Don’t start, stop or change a medicine without talking to your doctor.</p>`;
    renderMixing(med);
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
                <div class="state-icon" aria-hidden="true">${icon("compare", 28)}</div>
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
        <div class="compare-wrap"><table class="compare-table" style="--n:${list.length}">
            <thead><tr><th scope="row" class="only-wide">Medicine</th>${list.map((m, i) => `
                <th><div class="compare-name"><strong>${esc(m.name)}</strong>
                <button type="button" class="icon-btn" data-remove="${i}" aria-label="Remove ${esc(m.name)}">×</button></div></th>`).join("")}
            </tr></thead>
            <tbody>
                ${row("Price", (m) => {
                    const p = money(m.price);
                    if (!p) return `<span class="muted">Not listed</span>`;
                    return `<b>${p}</b>${min !== null && Number(m.price) === min ? `<span class="badge badge-db cheapest">Lowest</span>` : ""}`;
                })}
                ${row("Composition", (m) => cell(m.composition) + (m.missing_ingredients ? ` <b class="more-inside">+ more, see pack</b>` : ""))}
                ${row("Used for", (m) => cell(trTerms(clean(m.uses))))}
                ${row("Side effects", (m) => cell(trTerms(clean(m.side_effects))))}
                ${row("Alternatives", (m) => esc(alternatives(m).map(titleCase).join(", ")) || `<span class="muted">—</span>`)}
                ${list.some((m) => m.source === "ai") ? row("Source", (m) => sourceBadge(m)) : ""}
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
    // Everyday concerns first, "Others" last: the order they are written in above.
    const order = Object.keys(CATEGORY_INFO);
    const place = (c) => (order.indexOf(c.name) + 1 || order.length) - (c.name === "OTHERS" ? 0 : 0.5);
    box.innerHTML = [...state.categories].sort((a, b) => place(a) - place(b)).map((c) => {
        const info = catInfo(c.name);
        return `<a class="concern" href="#/category/${encodeURIComponent(c.name)}"><span class="info-icon">${icon(info.icon)}</span>
            <span><span>${esc(info.label)}</span><small>${c.count.toLocaleString()} medicines</small></span></a>`;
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
        else scanError("Can’t reach the server.", " Check your internet connection, then try again.");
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
    if (state.care.specialist === "Dentist") {
        // Dentists have their own list, which is better than a search by speciality.
        state.care.specialist = "";
        state.care.category = "dentist";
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
    const near = c.lat !== null;
    $("[data-care-city-select]").innerHTML = (near ? `<option value="" selected>Near you</option>` : "")
        + state.cities.map((city) => `<option value="${esc(city.name)}" ${!near && c.city === city.name ? "selected" : ""}>${esc(city.name)}</option>`).join("");
    $("[data-care-cats]").innerHTML = [["", "All"], ...CARE_TYPES].map(([key, label]) =>
        `<button type="button" class="pill ${c.category === key ? "active" : ""}" aria-pressed="${c.category === key}" data-care-cat="${key}">${label}</button>`).join("");
    $("[data-care-specialist]").innerHTML = `<option value="">Any specialist</option>`
        + Object.keys(SPECIALISTS).filter((s) => s !== "Dentist").map((s) => `<option value="${esc(s)}" ${c.specialist === s ? "selected" : ""}>${esc(s)}</option>`).join("");
    $("[data-care-search] input").value = c.q;
    $("[data-care-legend]").innerHTML = CARE_TYPES.map(([key, label]) => `<span><i class="dot" style="background:${CARE_COLORS[key]}"></i>${label}</span>`).join("");
    $("[data-specialist-banner]").hidden = true;
}

// Very few places list a speciality, so say plainly what the list below is.
function renderSpecialistTip(listed) {
    const who = state.care.specialist;
    const tip = $("[data-specialist-banner]");
    tip.hidden = !who;
    if (who) tip.innerHTML = `<div><b>${esc(who)}</b>
        <p>${listed ? "These places list this speciality. Call first to check timings." : "No place here lists this speciality, so these are hospitals. Call first to ask."}</p></div>
        <a class="btn btn-primary btn-sm" href="${mapsSearchUrl(who)}" target="_blank" rel="noopener">Search Google Maps ↗</a>`;
}

/* A type or a name search replaces the chosen specialist. */
function reloadCare() {
    if (state.care.specialist) location.hash = "#/care";  // the router reloads the list
    else { renderCareControls(); loadPlaces(); }
}

const PLACES_PER_PAGE = 60;

async function loadPlaces(more = false) {
    const c = state.care;
    const list = $("[data-care-list]");
    c.limit = more ? c.limit + PLACES_PER_PAGE : PLACES_PER_PAGE;
    if (!more) c.shown = STORES_PER_PAGE;
    if (!more) list.innerHTML = skeletons(3);
    $("[data-care-count]").textContent = "";

    const params = new URLSearchParams({ limit: c.limit });
    if (c.lat !== null) { params.set("lat", c.lat); params.set("lon", c.lon); } else if (c.city) params.set("city", c.city);
    if (c.category) params.set("category", c.category);
    if (c.q) params.set("q", c.q);

    try {
        let data;
        let listed = true;
        const keyword = SPECIALISTS[c.specialist];
        if (keyword && !c.category && !c.q) {
            params.set("speciality", keyword);
            data = await api(`/places?${params}`);
            if (!data.total) {
                params.delete("speciality");
                params.set("category", "hospital");
                data = await api(`/places?${params}`);
                listed = false;
            }
        } else {
            data = await api(`/places?${params}`);
        }
        state.places = data.results || [];
        state.placesTotal = data.total;
        $("[data-care-count]").textContent = c.lat !== null ? "Closest to you first"
            : `${data.total.toLocaleString()} ${data.total === 1 ? "place" : "places"} in ${c.city}`;
        renderSpecialistTip(listed);
        renderPlaces();
    } catch (err) {
        console.error(err);
        renderState(list, "server");
    }
}

// First number that can be dialled, as +91…, or "". Listings mix landlines
// without an area code, several numbers in one field, and incomplete numbers.
function dialable(phone, city) {
    for (const part of String(phone || "").split(/[;,/]/)) {
        let d = part.replace(/\D/g, "").replace(/^0+/, "");
        if (d.startsWith("1800") && d.length >= 10) return d;
        if (d.length > 10 && d.startsWith("91")) d = d.slice(2).replace(/^0+/, "");
        if (d.length === 8 && city === "Delhi") d = "11" + d;
        if (d.length === 10) return "+91" + d;
    }
    return "";
}

// A bare house number ("8") helps nobody find a place.
function placeAddress(p) {
    const street = /[a-z\u0900-\u097F]{3}/i.test(p.address) ? p.address : "";
    const addr = [street, p.postcode && `PIN ${p.postcode}`].filter(Boolean).join(" · ");
    return `<p>${addr ? `<span data-no-i18n>${esc(addr)}</span>` : "Address not listed. Use directions to find it."}</p>`;
}

// Some hospitals list fifteen: show three, starting with the one asked for.
function placeSpecialities(p) {
    const wanted = SPECIALISTS[state.care.specialist];
    const all = String(p.speciality || "").split(/\s*[;,]\s*/).filter(Boolean)
        .sort((a, b) => (wanted ? b.toLowerCase().includes(wanted) - a.toLowerCase().includes(wanted) : 0));
    if (!all.length) return "";
    const names = all.slice(0, 3).map((s) => titleCase(s.replace(/_/g, " "))).join(", ");
    return `<span>${esc(names)}${all.length > 3 ? ` +${all.length - 3}` : ""}</span>`;
}

function placeCard(p, i) {
    const phone = dialable(p.phone, p.city);
    const label = CARE_LABELS[p.category] || p.category;
    const directions = `https://www.google.com/maps/dir/?api=1&destination=${p.lat},${p.lon}`;
    const website = /^https?:\/\//i.test(p.website) ? p.website : "";
    return `
    <article class="place store" data-place="${i}">
        <span class="info-icon">${icon((CARE_TYPES.find(([key]) => key === p.category) || [])[2] || "hospital")}</span>
        <div class="store-main">
            <h3 data-no-i18n>${esc(p.name)}</h3>
            <p class="store-line"><span>${esc(label)}</span>${placeSpecialities(p)}${p.distance_km !== null ? `<b>${p.distance_km || "&lt; 0.1"} km</b>` : ""}</p>
            ${placeAddress(p)}
            ${p.opening_hours ? `<p data-no-i18n>${esc(p.opening_hours === "24/7" ? "24×7" : niceHours(p.opening_hours))}</p>` : ""}
            ${website ? `<a class="link" href="${esc(website)}" target="_blank" rel="noopener">Website ↗</a>` : ""}
        </div>
        <div class="care-acts">
            ${phone ? `<a class="btn btn-green" href="tel:${phone}">${icon("phone", 18)}<span>Call</span><span class="only-wide" data-no-i18n>${phone}</span></a>` : ""}
            <a class="btn btn-outline" href="${directions}" target="_blank" rel="noopener">${icon("pin", 18)}<span>Directions</span></a>
        </div>
    </article>`;
}

function renderPlaces() {
    const list = $("[data-care-list]");
    if (!state.places.length) {
        list.innerHTML = `
            <div class="state">
                <h2>No places found</h2>
                <p>Try another category or city, or search on Google Maps.</p>
                <div class="state-actions"><a class="btn btn-primary" href="${mapsSearchUrl(state.care.specialist || "hospital")}" target="_blank" rel="noopener">Search Google Maps ↗</a></div>
            </div>`;
    } else {
        list.innerHTML = state.places.slice(0, state.care.shown).map(placeCard).join("")
            + (state.care.shown < state.placesTotal ? `<button type="button" class="btn btn-outline btn-block" data-care-more>Show more</button>` : "");
    }
    renderMap();
}

function renderMap() {
    const el = $("[data-care-map]");
    // On a phone the map is hidden until asked for; a hidden map can't size itself.
    if (!window.L || !el.offsetWidth) return;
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
    if (i >= state.care.shown) {
        state.care.shown = i + 1;
        renderPlaces();
        state.places[i]._marker?.openPopup();
    }
    $$(".place.focus").forEach((el) => el.classList.remove("focus"));
    const card = $(`[data-place="${i}"]`);
    card?.classList.add("focus");
    if (fromList && state.map && p._marker && $("[data-care-map]").offsetWidth) {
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
    const chip = (on, attrs, label, n) => `<button type="button" class="pill ${on ? "active" : ""}" aria-pressed="${on}" ${attrs}><span>${label}</span>${n === undefined ? "" : `<small>${n.toLocaleString()}</small>`}</button>`;
    $("[data-pharm-city-select]").innerHTML = (near ? `<option value="" selected>Near you</option>` : "")
        + state.storeCities.map((c) => `<option value="${esc(c.name)}" ${!near && p.city === c.name ? "selected" : ""}>${esc(c.name)}</option>`).join("");

    $("[data-pharm-radius-row]").hidden = !near;
    $("[data-pharm-radius]").innerHTML = RADII.map((r) => chip(p.radius === r, `data-pharm-radius-km="${r}"`, `${r} km`)).join("");

    const counts = data?.counts || {};
    const n = (v) => data ? v || 0 : undefined;
    $("[data-pharm-types]").innerHTML = chip(!p.types.size, `data-pharm-type=""`, "All", n(Object.values(counts).reduce((a, b) => a + b, 0)))
        + Object.entries(STORE_META).map(([key, m]) => chip(p.types.has(key), `data-pharm-type="${key}"`, esc(m.plural), n(counts[key]))).join("");
    $("[data-pharm-toggles]").innerHTML = chip(p.openNow, "data-pharm-open", "Open now")
        + chip(p.ownership === "government", "data-pharm-gov", "Government stores", n(data?.ownership_counts?.government));
    $("[data-pharm-view]").innerHTML = p.map ? "Show list" : "Show map";
    $("[data-pharm-layout]").classList.toggle("map-on", p.map);

    $("[data-pharm-search] input").value = p.q;
    $("[data-pharm-legend]").innerHTML = Object.entries(STORE_META).map(([key, m]) =>
        `<span><i class="dot dot-${key}"></i>${esc(m.plural)}</span>`).join("")
        + `<span><i class="dot square" style="background:#7a8794"></i>Government</span>`;
}

async function loadStores() {
    const p = state.pharm;
    const list = $("[data-pharm-list]");
    p.shown = STORES_PER_PAGE;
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
        p.govCount = data.ownership_counts?.government || 0;
        renderPharmControls(data);
        const where = p.lat !== null ? `within ${p.radius} km of you` : `in ${p.city}`;
        $("[data-pharm-summary]").textContent = `${data.total.toLocaleString()} ${data.total === 1 ? "place" : "places"} ${where}`;
        renderStores();
    } catch (err) {
        console.error(err);
        renderState(list, "server");
    }
}

const DAYS = { Mo: "Mon", Tu: "Tue", We: "Wed", Th: "Thu", Fr: "Fri", Sa: "Sat", Su: "Sun", PH: "holidays" };
const DAYS_HI = { Mo: "सोम", Tu: "मंगल", We: "बुध", Th: "गुरु", Fr: "शुक्र", Sa: "शनि", Su: "रवि", PH: "छुट्टी के दिन" };

/* "Mo-Sa 09:00-19:30; Su off" as "Mon–Sat 9 am–7:30 pm, Sun closed". Anything unusual is shown as written. */
function niceHours(raw) {
    const hi = LANG === "hi", names = hi ? DAYS_HI : DAYS;
    const time = (t) => {
        const [h, m] = t.split(":").map(Number);
        return `${h % 12 || 12}${m ? ":" + String(m).padStart(2, "0") : ""} ${h % 24 < 12 ? "am" : "pm"}`;
    };
    const parts = raw.split(/\s*;\s*/).filter(Boolean).map((rule) => {
        const m = rule.match(/^((?:Mo|Tu|We|Th|Fr|Sa|Su|PH)(?:\s*[-,]\s*(?:Mo|Tu|We|Th|Fr|Sa|Su|PH))*)?\s*(\d\d:\d\d-\d\d:\d\d|off)$/);
        if (!m) return null;
        const days = !m[1] || /^Mo-Su\b/.test(m[1]) ? (hi ? "रोज़" : "Daily")
            : m[1].replace(/[A-Z][a-zH]/g, (d) => names[d]).replace(/\s*-\s*/g, "–").replace(/\s*,\s*/g, ", ");
        return `${days} ${m[2] === "off" ? (hi ? "बंद" : "closed") : m[2].split("-").map(time).join("–")}`;
    });
    return parts.includes(null) ? raw : parts.join(", ");
}

function openStatus(s) {
    if (s.open_24x7) return `<span class="st-open">Open 24×7</span>`;
    if (s.open_now === true) return `<span class="st-open">Open now</span>`;
    if (s.open_now === false) return `<span class="st-closed">Closed now</span>`;
    return `<span class="muted">Hours not listed</span>`;
}

function storeCard(s, i) {
    const m = STORE_META[s.type] || { label: s.type, icon: "shop" };
    const website = /^https?:\/\//i.test(s.website) ? s.website : "";
    const directions = `https://www.google.com/maps/dir/?api=1&destination=${s.lat},${s.lon}`;
    const dist = s.distance_km !== null
        ? `<p class="distance"><span>${s.distance_km < 1 ? Math.round(s.distance_km * 1000) + " m" : s.distance_km.toFixed(1) + " km"}</span> <span class="walk">· ${s.walk_min} min walk</span></p>` : "";
    return `
    <article class="place store" data-store="${i}">
        <span class="info-icon">${icon(m.icon)}</span>
        <div class="store-main">
            <h3 data-no-i18n>${esc(s.name)}</h3>
            <p class="store-line"><span>${esc(m.label)}</span><span>${openStatus(s)}</span></p>
            ${s.ownership === "government" ? `<p><span class="badge badge-gov">Government</span></p>` : ""}
            ${dist}
            ${s.jan_aushadhi ? `<p>Jan Aushadhi Kendra: generic medicines at government prices.</p>` : ""}
            ${s.collection_only ? `<p>Sample collection point: samples are tested at another lab.</p>` : ""}
            ${s.speciality ? `<p>${esc(titleCase(s.speciality))}</p>` : ""}
            ${placeAddress(s)}
            ${s.opening_hours && !s.open_24x7 ? `<p data-no-i18n>${esc(niceHours(s.opening_hours))}</p>` : ""}
            ${website ? `<a class="link" href="${esc(website)}" target="_blank" rel="noopener">Website ↗</a>` : ""}
        </div>
        <a class="store-go" href="${directions}" target="_blank" rel="noopener">${icon("pin", 20)}<span>Directions</span></a>
    </article>`;
}

const GOV_TIP = `
    <div class="gov-tip"><div><b>Pay less at government stores</b>
        <p>Jan Aushadhi Kendras sell generic medicines with the same active ingredients at lower prices.</p></div>
        <button type="button" class="btn btn-primary btn-sm" data-pharm-gov>Show them</button></div>`;

function renderStores() {
    const list = $("[data-pharm-list]");
    const p = state.pharm;
    if (!state.stores.length) {
        const tips = [];
        if (p.openNow) tips.push("turn off “Open now” (many places don’t list their hours)");
        if (p.ownership === "government") tips.push("include all stores");
        if (p.lat !== null && p.radius < 10) tips.push("widen the distance");
        const query = p.types.has("lab") || p.types.has("imaging") ? "diagnostic lab" : "pharmacy";
        list.innerHTML = `
            <div class="state">
                <h2>Nothing found with these filters</h2>
                <p>${tips.length ? "Try to " + esc(tips.join(", or ")) + "." : "Try another city or type."}</p>
                <div class="state-actions"><a class="btn btn-primary" href="https://www.google.com/maps/search/?api=1&query=${encodeURIComponent(query + " near me")}" target="_blank" rel="noopener">Search Google Maps ↗</a></div>
            </div>`;
    } else {
        const cards = state.stores.slice(0, p.shown).map(storeCard);
        if (!p.ownership && p.govCount && (!p.types.size || p.types.has("pharmacy"))) cards.splice(3, 0, GOV_TIP);
        const more = state.stores.length > p.shown ? `<button type="button" class="btn btn-outline btn-block" data-pharm-more>Show more</button>`
            : state.stores.length === 120 ? `<p class="muted small">These are the first 120. Search by name or area to find others.</p>` : "";
        list.innerHTML = cards.join("") + more;
    }
    renderStoreMap();
}

function renderStoreMap() {
    // On a phone the map is hidden until asked for; a hidden map can't size itself.
    if (!window.L || !$("[data-pharm-map]").offsetWidth) return;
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
    if (i >= state.pharm.shown) {
        state.pharm.shown = i + 1;
        const open = s._marker;
        renderStores();
        if (open) s._marker?.openPopup();
    }
    $$("[data-store].focus").forEach((el) => el.classList.remove("focus"));
    const card = $(`[data-store="${i}"]`);
    card?.classList.add("focus");
    if (fromList && state.pmap && s._marker && $("[data-pharm-map]").offsetWidth) {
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
    const type = t.closest("[data-pharm-type]");
    const radius = t.closest("[data-pharm-radius-km]");
    const card = t.closest("[data-store]");
    const p = state.pharm;
    if (type) {
        const key = type.dataset.pharmType;
        if (!key) p.types.clear();
        else if (p.types.has(key)) p.types.delete(key);
        else p.types.add(key);
        loadStores();
    } else if (t.closest("[data-pharm-gov]")) {
        p.ownership = p.ownership ? "" : "government";
        loadStores();
        window.scrollTo(0, 0);
    } else if (t.closest("[data-pharm-open]")) {
        p.openNow = !p.openNow;
        loadStores();
    } else if (t.closest("[data-pharm-more]")) {
        p.shown += STORES_PER_PAGE;
        renderStores();
    } else if (t.closest("[data-pharm-view]")) {
        p.map = !p.map;
        $("[data-pharm-view]").textContent = p.map ? "Show list" : "Show map";
        $("[data-pharm-layout]").classList.toggle("map-on", p.map);
        if (p.map) renderStoreMap();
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
    if (e.target.matches("[data-pharm-city-select]") && e.target.value) {
        const p = state.pharm;
        p.city = state.care.city = e.target.value;
        p.lat = p.lon = null;
        save("khurakh.city", p.city);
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
const ASK_STARTERS = [
    "What is Dolo 650 used for?",
    "Can I take ibuprofen on an empty stomach?",
    "Which medicines should not be taken together?",
    "बुखार में कौन सी दवा सुरक्षित है?",
];
const EMPTY_ABOUT = { age: "", pregnant: false, conditions: "", medicines: "" };
const AVATAR = `<span class="avatar" aria-hidden="true"><svg class="mark" viewBox="14 14 72 72" width="21" height="21"><g transform="rotate(45 50 50)"><path class="mark-a" d="M47 16a28 28 0 0 0 0 56z"/><path class="mark-b" d="M53 28a28 28 0 0 1 0 56z"/></g></svg></span>`;

const askChips = (items) => items.map((q) =>
    `<button type="button" class="chip" data-ask="${esc(q)}">${esc(q)}</button>`).join("");

function helpCard(help) {
    return `
    <div class="help-card" role="alert">
        <h3>${esc(help.title)}</h3>
        <p>${esc(help.text)}</p>
        <div class="help-calls">${help.calls.map((c) =>
            `<a class="btn" href="tel:${esc(c.number)}">${icon("phone", 18)} ${esc(c.label)}: <b>${esc(c.number.replace(/^1800(\d{3})(\d{3})$/, "1800 $1 $2"))}</b></a>`).join("")}</div>
    </div>`;
}

function answerExtras(m, i, last) {
    const meds = (m.medicines || []).map((med, j) => `
        <button type="button" class="med-link" data-chat-med="${i}:${j}">
            <span><b>${esc(med.name)}</b><small>${esc(clean(med.uses) || clean(med.composition) || "See details")}</small></span>
            <span aria-hidden="true">→</span>
        </button>`).join("");
    const doctor = SPECIALISTS[m.specialist] !== undefined
        ? `<a class="btn btn-green btn-sm" href="#/care/${encodeURIComponent(m.specialist)}">${icon("doctor", 18)} Find a ${esc(m.specialist.toLowerCase())}</a>` : "";
    const listen = "speechSynthesis" in window && !m.error
        ? `<button type="button" class="btn btn-ghost btn-sm" data-listen="${i}">${LISTEN}</button>` : "";
    const retry = (m.error || m.from_list) && last ? `<button type="button" class="btn btn-outline btn-sm" data-action="chat-retry">Try again</button>` : "";
    return (meds ? `<div class="med-links">${meds}</div>` : "")
        + (doctor || listen || retry ? `<div class="msg-actions">${doctor}${retry}${listen}</div>` : "")
        + (last && m.follow_ups?.length ? `<div class="chips follow-ups">${askChips(m.follow_ups)}</div>` : "");
}

function renderChat() {
    const log = $("[data-chat-log]");
    const chat = state.chat;
    $("[data-new-chat]").hidden = !chat.length;
    $("[data-use-meds]").hidden = !mine.list.length;
    log.innerHTML = chat.length ? "" : `
        <div class="msg bot">${AVATAR}<div class="msg-body"><div class="bubble" data-i18n>
            <p><strong>Namaste! 👋 How can I help?</strong></p>
            <p>Ask me what a medicine is for, its side effects, or what to be careful about. I can’t diagnose you or prescribe a dose.</p>
        </div></div></div>
        <div class="starters"><p>Try asking</p><div class="chips">${askChips(ASK_STARTERS)}</div></div>`;
    log.insertAdjacentHTML("beforeend", chat.map((m, i) => m.role === "user"
        ? `<div class="msg user"><div class="bubble">${esc(m.content)}</div></div>`
        : `<div class="msg bot">${AVATAR}<div class="msg-body">
            ${m.help ? helpCard(m.help) : ""}
            ${m.from_list ? `<span class="badge badge-db">From our medicine list, not AI</span>` : ""}
            <div class="bubble"${m.error ? " data-i18n" : ""}>${m.error ? `<p>${esc(m.content)}</p>` : md(m.content)}</div>
            ${answerExtras(m, i, i === chat.length - 1)}</div></div>`).join(""));
    if (state.chatBusy) {
        log.insertAdjacentHTML("beforeend",
            `<div class="msg bot">${AVATAR}<div class="msg-body"><div class="bubble"><span class="typing" aria-label="Writing an answer"><i></i><i></i><i></i></span></div></div></div>`);
    }
    // Show the latest question at the top, so a long answer is read from its start.
    const asked = $$(".msg.user", log).pop();
    log.scrollTop = asked ? asked.offsetTop - 12 : 0;
}

function stopListening() { if ("speechSynthesis" in window) speechSynthesis.cancel(); }

function newChat() {
    if (state.chatBusy) return;
    stopListening();
    state.chat = [];
    save("khurakh.chat", state.chat, sessionStorage);
    renderChat();
    $("[data-chat-form] textarea").focus();
}

async function askQuestion(question, fromLink = false) {
    question = String(question || "").trim().slice(0, 2000);
    if (!question || state.chatBusy) return;
    if (fromLink) history.replaceState(null, "", "#/ask");
    stopListening();

    const earlier = state.chat.filter((m) => !m.error).slice(-8).map((m) => ({ role: m.role, content: m.content.slice(0, 4000) }));
    state.chat.push({ role: "user", content: question });
    state.chatBusy = true;
    renderChat();

    let answer;
    try {
        const data = await api("/chat", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ message: question, history: earlier, about: state.about, lang: LANG }),
        });
        if (data.reply) {
            answer = { content: data.reply, help: data.help, follow_ups: data.follow_ups, medicines: data.medicines, specialist: data.specialist, from_list: data.from_list };
        } else {
            answer = { error: true, help: data.help, content: data.error === "rate_limited"
                ? "Lots of questions right now. Please wait a minute, then try again."
                : "Sorry, I can’t answer just now. Please try again in a moment." };
            if (data.type_in_english) answer.content += " कृपया दवा का नाम अंग्रेज़ी अक्षरों में लिखें, जैसा पत्ते पर छपा है।";
        }
    } catch (err) {
        console.error(err);
        answer = { error: true, content: err.status === 429
            ? "Lots of questions right now. Please wait a minute, then try again."
            : "I can’t connect right now. Check your internet and try again. In an emergency, call 112." };
    }
    state.chat.push({ role: "assistant", ...answer });
    state.chat = state.chat.slice(-40);
    state.chatBusy = false;
    save("khurakh.chat", state.chat, sessionStorage);
    renderChat();
}

function retryChat() {
    if (state.chatBusy) return;
    state.chat.pop();
    const question = state.chat.pop();
    if (question) askQuestion(question.content);
}

function listen(button) {
    const speaking = speechSynthesis.speaking;
    stopListening();
    $$("[data-listen]").forEach((b) => { b.innerHTML = LISTEN; });
    if (speaking && state.listening === button.dataset.listen) { state.listening = null; return; }
    const text = state.chat[+button.dataset.listen].content.replace(/\*\*|^\s*[-*•]\s+/gm, "");
    const speech = new SpeechSynthesisUtterance(text);
    speech.lang = /[\u0900-\u097F]/.test(text) ? "hi-IN" : "en-IN";
    speech.onend = () => { button.innerHTML = LISTEN; };
    state.listening = button.dataset.listen;
    button.textContent = "Stop";
    speechSynthesis.speak(speech);
}

/* Who the medicine is for: optional, kept for this tab only */
function renderAbout() {
    const a = state.about;
    const parts = [{ child: "Child", adult: "Adult", senior: "Over 60" }[a.age], a.pregnant && "Pregnant or breastfeeding", a.conditions, a.medicines && `Takes ${a.medicines}`].filter(Boolean);
    $("[data-about-summary]").textContent = parts.join(" · ") || "Optional. Makes answers safer.";
}

function setupAbout() {
    const form = $("[data-about-form]");
    const fill = () => {
        form.age.value = state.about.age;
        form.pregnant.checked = state.about.pregnant;
        form.conditions.value = state.about.conditions;
        form.medicines.value = state.about.medicines;
        renderAbout();
    };
    form.addEventListener("input", () => {
        state.about = { age: form.age.value, pregnant: form.pregnant.checked, conditions: form.conditions.value.trim(), medicines: form.medicines.value.trim() };
        save("khurakh.about", state.about, sessionStorage);
        renderAbout();
    });
    form.addEventListener("submit", (e) => e.preventDefault());
    $('[data-action="clear-about"]').addEventListener("click", () => {
        state.about = { ...EMPTY_ABOUT };
        save("khurakh.about", state.about, sessionStorage);
        form.reset();
        fill();
    });
    fill();
    // Open beside the chat on wide screens, tucked away above it on small ones.
    const wide = matchMedia("(min-width: 961px)");
    const place = () => { $("[data-about-box]").open = wide.matches; };
    wide.addEventListener("change", place);
    place();

    const box = $("[data-chat-form] textarea");
    const grow = () => { box.style.height = "auto"; box.style.height = `${Math.min(box.scrollHeight + 3, 140)}px`; };
    box.addEventListener("input", grow);
    box.addEventListener("keydown", (e) => {
        if (e.key === "Enter" && !e.shiftKey && !e.isComposing) { e.preventDefault(); box.form.requestSubmit(); }
    });
    box.form.addEventListener("submit", () => setTimeout(grow));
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
        if (state.chatBusy) return;
        input.value = "";
        askQuestion(q);
    }
});

document.addEventListener("click", (e) => {
    const t = e.target.closest("[data-search],[data-compare],[data-open],[data-remove],[data-ask],[data-listen],[data-chat-med],[data-action]");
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
        if (parseHash().page === "ask") askQuestion(t.dataset.ask);
        else go(`#/ask/${encodeURIComponent(t.dataset.ask)}`);
    } else if (t.dataset.listen !== undefined) {
        listen(t);
    } else if (t.dataset.chatMed !== undefined) {
        const [i, j] = t.dataset.chatMed.split(":");
        const med = state.chat[i]?.medicines?.[j];
        if (med) openMedicine(med);
    } else {
        switch (t.dataset.action) {
            case "toggle-current": toggleCompare(state.current); renderDetail(); break;
            case "clear-recent": save("khurakh.recent", []); renderHome(); break;
            case "clear-compare": state.compare = []; persistCompare(); renderCompare(); break;
            case "open-camera": openCamera(); break;
            case "close-camera": stopCamera(); break;
            case "capture": capture(); break;
            case "reset-scan": resetScan(); break;
            case "scan": runScan(); break;
            case "retry": route(); break;
            case "new-chat": newChat(); break;
            case "chat-retry": retryChat(); break;
            case "ai-search": loadAiSummary(); break;
            case "back": if (history.length > 1) history.back(); else go("#/"); break;
        }
    }
});

// Find care controls
document.addEventListener("click", (e) => {
    const cat = e.target.closest("[data-care-cat]");
    if (e.target.closest("[data-care-more]")) {
        state.care.shown += STORES_PER_PAGE;
        if (state.care.shown > state.places.length && state.places.length < state.placesTotal) loadPlaces(true);
        else renderPlaces();
        return;
    }
    if (e.target.closest("[data-care-view]")) {
        const on = state.care.map = !state.care.map;
        $("[data-care-view]").textContent = on ? "Show list" : "Show map";
        $("[data-care-layout]").classList.toggle("map-on", on);
        if (on) renderMap();
        return;
    }
    const place = e.target.closest("[data-place]");
    if (cat) {
        state.care.category = cat.dataset.careCat;
        reloadCare();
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
    reloadCare();
});

document.addEventListener("change", (e) => {
    if (e.target.matches("[data-care-city-select]") && e.target.value) {
        const c = state.care;
        c.city = state.pharm.city = e.target.value;
        c.lat = c.lon = null;
        save("khurakh.city", c.city);
        renderCareControls();
        loadPlaces();
    } else if (e.target.matches("[data-care-specialist]")) {
        location.hash = e.target.value ? `#/care/${encodeURIComponent(e.target.value)}` : "#/care";
    }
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
    setupAbout();
    persistCompare();
    route();
});
