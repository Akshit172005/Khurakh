const API = "http://127.0.0.1:8000";

let compareList = [];
let currentResults = [];
let currentQuery = "";
let cropper;
let cameraStream = null;

function esc(value) {
    return String(value ?? "")
        .replace(/&/g, "&amp;")
        .replace(/</g, "&lt;")
        .replace(/>/g, "&gt;")
        .replace(/"/g, "&quot;");
}

function cleanText(value) {
    return String(value || "")
        .split(",")
        .map((part) => part.trim())
        .filter(Boolean)
        .join(", ");
}

function money(price) {
    if (price === undefined || price === null || price === "" || price === "N/A") return "";
    const amount = Number(price);
    if (Number.isNaN(amount)) return "";
    return "₹" + amount.toFixed(2);
}

function titleCase(value) {
    return String(value || "").toLowerCase().replace(/\b\w/g, (letter) => letter.toUpperCase());
}

function showPage(id) {
    document.querySelectorAll("[data-page]").forEach((section) => {
        section.hidden = section.id !== id;
    });
    const intro = document.getElementById("finder-head");
    if (intro) intro.hidden = id !== "page-home";
    window.scrollTo(0, 0);
}

function setLoading(on) {
    document.getElementById("loader").hidden = !on;
}

function showHome() {
    const input = document.getElementById("search-input");
    if (input) input.value = "";
    showPage("page-home");
}

function focusSearch() {
    const input = document.getElementById("search-input");
    input.focus();
    input.select();
}

function showConditions() {
    showPage("page-home");
    document.getElementById("conditions").scrollIntoView({ behavior: "smooth", block: "start" });
}

function showUpload() {
    showPage("page-upload");
}

function showProfile() {
    showPage("page-profile");
}

function showChat() {
    showPage("page-chat");
}

function usableResults(results) {
    return (results || []).filter((item) => item && item.source !== "error");
}

async function searchMedicine(preset) {
    const input = document.getElementById("search-input");
    const query = String(preset || input.value || "").trim();
    if (!query) {
        focusSearch();
        return;
    }

    input.value = query;
    currentQuery = query;
    showPage("page-results");
    document.getElementById("results-crumbs").innerHTML =
        `<button type="button" onclick="showHome()">Home</button> <span>›</span> Search: ${esc(query)}`;
    document.getElementById("results-title").textContent = `Search Results for "${query}"`;
    document.getElementById("results-count").textContent = "";
    document.getElementById("results-list").innerHTML = "";
    setLoading(true);

    try {
        const response = await fetch(`${API}/search?query=${encodeURIComponent(query)}`);
        const data = await response.json();
        currentResults = usableResults(data.results);
        renderResults();
    } catch (error) {
        console.error(error);
        currentResults = [];
        document.getElementById("results-list").innerHTML =
            `<div class="empty-note">Could not reach the medicine server.</div>`;
    } finally {
        setLoading(false);
    }
}

function renderResults() {
    const count = currentResults.length;
    document.getElementById("results-count").textContent =
        count === 1 ? "1 result" : `${count} results`;

    const list = document.getElementById("results-list");
    if (!count) {
        list.innerHTML = `<div class="empty-note">No medicines found for "${esc(currentQuery)}".</div>`;
        return;
    }

    list.innerHTML = currentResults.map((med, index) => resultCard(med, index)).join("");
}

function resultCard(med, index) {
    const inCompare = compareList.some((item) => item.name === med.name);
    let badge = "";
    if (med.source === "database" && index === 0) badge = `<span class="badge">Top Match</span>`;
    if (med.source === "ai") badge = `<span class="badge">AI Generated</span>`;
    if (med.badge) badge = `<span class="badge">${esc(med.badge)}</span>`;

    const price = money(med.price);
    return `
    <article class="result-card">
        <div class="result-main">
            <div class="result-title">
                <h3>${esc(med.name)}</h3>
                ${badge}
            </div>
            <p><b>Composition:</b> ${esc(cleanText(med.composition) || "Not Available")}</p>
            <p><b>Uses:</b> ${esc(cleanText(med.uses) || "Not Available")}</p>
        </div>
        <div class="result-side">
            <div class="price">${price}</div>
            <div class="result-actions">
                <button type="button" class="btn ${inCompare ? "btn-added" : "btn-ghost"}" onclick="toggleCompare(${index})">
                    ${inCompare ? "Added" : "+ Compare"}
                </button>
                <button type="button" class="btn btn-green" onclick="viewDetails(${index})">View Details</button>
            </div>
        </div>
    </article>`;
}

function viewDetails(index) {
    const med = currentResults[index];
    if (!med) return;

    const alternatives = (med.alternatives || []).filter(Boolean);
    document.getElementById("detail-crumbs").innerHTML =
        `<button type="button" onclick="showHome()">Home</button> <span>›</span> ` +
        `<button type="button" onclick="searchMedicine(${JSON.stringify(currentQuery)})">Search: ${esc(currentQuery)}</button> ` +
        `<span>›</span> ${esc(med.name)}`;

    document.getElementById("detail-card").innerHTML = `
        <div class="detail-top">
            <h1>${esc(med.name)}</h1>
            <div class="price">${money(med.price)}</div>
        </div>
        ${detailRow("Composition", cleanText(med.composition))}
        ${detailRow("Uses", cleanText(med.uses))}
        ${detailRow("Side effects", med.side_effects)}
        ${detailRow("Precautions", med.precautions)}
        ${detailRow("Alternatives", alternatives.join(", ") || "Not Available")}
        <div style="margin-top:16px;">
            <button type="button" class="btn btn-outline" onclick="toggleCompare(${index})">
                ${compareList.some((item) => item.name === med.name) ? "Remove from Compare" : "+ Compare"}
            </button>
        </div>`;
    showPage("page-detail");
}

function detailRow(label, value) {
    return `<div class="detail-row"><span>${esc(label)}</span><div>${esc(value || "Not Available")}</div></div>`;
}

function toggleCompare(index) {
    const med = currentResults[index];
    if (!med) return;

    const existing = compareList.findIndex((item) => item.name === med.name);
    if (existing !== -1) {
        compareList.splice(existing, 1);
    } else {
        if (compareList.length >= 4) {
            alert("Maximum 4 medicines allowed");
            return;
        }
        compareList.push(med);
    }

    if (!document.getElementById("page-results").hidden) renderResults();
    if (!document.getElementById("page-detail").hidden) viewDetails(index);
}

function goToCompare() {
    showPage("page-compare");
    renderCompare();
}

function clearCompare() {
    compareList = [];
    renderCompare();
}

function renderCompare() {
    const body = document.getElementById("compare-body");
    if (!compareList.length) {
        body.innerHTML = `
        <div class="empty-panel">
            <div class="empty-icon" aria-hidden="true">
                <svg viewBox="0 0 24 24" width="42" height="42" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round">
                    <path d="M4 19V11"/><path d="M10 19V6"/><path d="M16 19v-8"/><path d="M22 19H2"/>
                </svg>
            </div>
            <h2>No Medicines Selected</h2>
            <p>Search for medicines and add them to compare.</p>
            <button type="button" class="btn btn-green" onclick="showHome()">Browse Medicines</button>
        </div>`;
        return;
    }

    body.innerHTML = `<div class="compare-grid">${compareList.map((med, index) => `
        <article class="compare-card">
            <h3>${esc(med.name)}</h3>
            <p class="price">${money(med.price) || "Price unavailable"}</p>
            <p><b>Composition:</b> ${esc(cleanText(med.composition) || "Not Available")}</p>
            <p><b>Uses:</b> ${esc(cleanText(med.uses) || "Not Available")}</p>
            <p><b>Side effects:</b> ${esc(med.side_effects || "Not Available")}</p>
            <button type="button" class="btn btn-outline" onclick="removeFromCompare(${index})">Remove</button>
        </article>
    `).join("")}</div>`;
}

function removeFromCompare(index) {
    compareList.splice(index, 1);
    renderCompare();
}

async function showClasses() {
    showPage("page-classes");
    const grid = document.getElementById("class-grid");
    grid.innerHTML = `<div class="empty-note">Loading therapeutic classes...</div>`;

    try {
        const response = await fetch(`${API}/classes`);
        const data = await response.json();
        const classes = data.classes || [];
        if (!classes.length) {
            grid.innerHTML = `<div class="empty-note">No therapeutic classes found.</div>`;
            return;
        }
        grid.innerHTML = classes.map((item) => `
            <button type="button" class="class-card" onclick="searchClass(${JSON.stringify(item.name)})">
                <strong>${esc(titleCase(item.name))}</strong>
                <span>${item.count} medicines</span>
            </button>
        `).join("");
    } catch (error) {
        console.error(error);
        grid.innerHTML = `<div class="empty-note">Could not load therapeutic classes.</div>`;
    }
}

async function searchClass(name) {
    const label = titleCase(name);
    const input = document.getElementById("search-input");
    input.value = label;
    currentQuery = label;
    showPage("page-results");
    document.getElementById("results-crumbs").innerHTML =
        `<button type="button" onclick="showHome()">Home</button> <span>›</span> ` +
        `<button type="button" onclick="showClasses()">Therapeutic Classes</button> <span>›</span> ${esc(label)}`;
    document.getElementById("results-title").textContent = `Search Results for "${label}"`;
    document.getElementById("results-list").innerHTML = "";
    setLoading(true);

    try {
        const response = await fetch(`${API}/class?name=${encodeURIComponent(name)}`);
        const data = await response.json();
        currentResults = usableResults(data.results);
        renderResults();
    } catch (error) {
        console.error(error);
        currentResults = [];
        document.getElementById("results-list").innerHTML =
            `<div class="empty-note">Could not load medicines for this class.</div>`;
    } finally {
        setLoading(false);
    }
}

document.addEventListener("DOMContentLoaded", () => {
    const input = document.getElementById("imageInput");
    if (!input) return;

    input.addEventListener("change", function () {
        const file = this.files[0];
        if (!file) return;

        const preview = document.getElementById("preview");
        preview.src = URL.createObjectURL(file);
        preview.hidden = false;

        if (cropper) cropper.destroy();
        cropper = new Cropper(preview, { viewMode: 1 });
        document.getElementById("crop-btn").hidden = false;
    });
});

function cropImage() {
    if (!cropper) return;
    const canvas = cropper.getCroppedCanvas();
    canvas.toBlob((blob) => {
        const file = new File([blob], "cropped.jpg", { type: "image/jpeg" });
        const transfer = new DataTransfer();
        transfer.items.add(file);
        document.getElementById("imageInput").files = transfer.files;
        document.getElementById("preview").src = URL.createObjectURL(blob);
    });
}

function openCamera() {
    const box = document.getElementById("camera-box");
    const video = document.getElementById("camera");
    box.hidden = false;

    navigator.mediaDevices.getUserMedia({ video: true })
        .then((stream) => {
            cameraStream = stream;
            video.srcObject = stream;
            video.play();
        })
        .catch((error) => {
            console.error(error);
            alert("Unable to access camera.");
        });
}

function captureImage() {
    const video = document.getElementById("camera");
    const canvas = document.getElementById("canvas");
    canvas.width = video.videoWidth || 640;
    canvas.height = video.videoHeight || 480;
    canvas.getContext("2d").drawImage(video, 0, 0);

    canvas.toBlob((blob) => {
        const file = new File([blob], "camera.jpg", { type: "image/jpeg" });
        const transfer = new DataTransfer();
        transfer.items.add(file);
        document.getElementById("imageInput").files = transfer.files;

        const preview = document.getElementById("preview");
        preview.src = URL.createObjectURL(blob);
        preview.hidden = false;

        if (cropper) cropper.destroy();
        cropper = new Cropper(preview, { viewMode: 1 });
        document.getElementById("crop-btn").hidden = false;

        if (cameraStream) cameraStream.getTracks().forEach((track) => track.stop());
        document.getElementById("camera-box").hidden = true;
    }, "image/jpeg");
}

async function uploadImage() {
    const input = document.getElementById("imageInput");
    if (!input.files.length) {
        alert("Please choose an image first.");
        return;
    }

    const formData = new FormData();
    formData.append("file", input.files[0]);
    setLoading(true);

    try {
        const response = await fetch(`${API}/upload`, { method: "POST", body: formData });
        const data = await response.json();
        setLoading(false);

        if (data.source === "ocr_error" || data.source === "not_found" || data.source === "error") {
            alert(data.message || "No medicine detected. Please try a clearer image.");
            return;
        }

        if ((data.source === "database" || data.source === "ai") && data.medicine) {
            const medicine = data.medicine;
            medicine.source = data.source;
            medicine.badge = data.source === "database" ? "OCR Match" : "AI Generated";
            currentResults = [medicine];
            currentQuery = medicine.name || "Scan";
            document.getElementById("search-input").value = currentQuery;
            showPage("page-results");
            document.getElementById("results-crumbs").innerHTML =
                `<button type="button" onclick="showHome()">Home</button> <span>›</span> Scan Medicine`;
            document.getElementById("results-title").textContent = `Search Results for "${currentQuery}"`;
            renderResults();
            return;
        }

        alert("Unexpected response from the scanner.");
    } catch (error) {
        console.error(error);
        setLoading(false);
        alert("Error connecting to server. Is the API running?");
    }
}

function formatText(text) {
    if (!text) return "";
    return esc(text)
        .replace(/\*\*(.*?)\*\*/g, "<strong>$1</strong>")
        .replace(/Uses:/g, "<br><br><b>Uses:</b><br>")
        .replace(/Side Effects:/g, "<br><br><b>Side Effects:</b><br>")
        .replace(/Precautions:/g, "<br><br><b>Precautions:</b><br>")
        .replace(/-\s/g, "• ")
        .replace(/\n/g, "<br>");
}

function addMessage(text, type) {
    const chatBox = document.getElementById("chat-box");
    const line = document.createElement("div");
    line.className = `chat-line ${type === "user" ? "user" : "bot"}`;

    const message = document.createElement("div");
    message.className = type === "user" ? "user-message" : "bot-message";
    message.innerHTML = type === "user" ? esc(text) : formatText(text);
    line.appendChild(message);
    chatBox.appendChild(line);
    chatBox.scrollTop = chatBox.scrollHeight;
}

async function sendMessage() {
    const input = document.getElementById("chat-input");
    const message = input.value.trim();
    if (!message) return;

    addMessage(message, "user");
    input.value = "";

    try {
        const response = await fetch(`${API}/chat`, {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ message })
        });
        const data = await response.json();
        addMessage(data.reply || "No response", "bot");
    } catch (error) {
        console.error(error);
        addMessage("Server error. Please try again.", "bot");
    }
}
