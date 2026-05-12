const dropZone = document.getElementById("drop-zone");
const fileInput = document.getElementById("file-input");
const fileName = document.getElementById("file-name");
const submitBtn = document.getElementById("submit-btn");
const uploadForm = document.getElementById("upload-form");
const progressSection = document.getElementById("progress-section");
const resultSection = document.getElementById("result-section");
const resultMeta = document.getElementById("result-meta");
const resultBody = document.getElementById("result-body");
const historyList = document.getElementById("history-list");

let selectedFile = null;

// Drag & drop
dropZone.addEventListener("dragover", (e) => {
  e.preventDefault();
  dropZone.classList.add("drag-over");
});

dropZone.addEventListener("dragleave", () => {
  dropZone.classList.remove("drag-over");
});

dropZone.addEventListener("drop", (e) => {
  e.preventDefault();
  dropZone.classList.remove("drag-over");
  const files = e.dataTransfer.files;
  if (files.length > 0) handleFile(files[0]);
});

dropZone.addEventListener("click", () => fileInput.click());
fileInput.addEventListener("change", () => {
  if (fileInput.files.length > 0) handleFile(fileInput.files[0]);
});

function handleFile(file) {
  if (!file.name.toLowerCase().endsWith(".pdf")) {
    showError("Please select a PDF file.");
    return;
  }
  if (file.size > 50 * 1024 * 1024) {
    showError("File exceeds the 50MB limit.");
    return;
  }
  selectedFile = file;
  fileName.textContent = `Selected: ${file.name} (${formatSize(file.size)})`;
  fileName.hidden = false;
  submitBtn.disabled = false;
}

uploadForm.addEventListener("submit", async (e) => {
  e.preventDefault();
  if (!selectedFile) return;

  hideError();
  resultSection.hidden = true;
  progressSection.hidden = false;
  submitBtn.disabled = true;

  const formData = new FormData();
  formData.append("file", selectedFile);

  try {
    const res = await fetch("/api/documents", {
      method: "POST",
      body: formData,
    });

    if (!res.ok) {
      const err = await res.json().catch(() => ({}));
      throw new Error(err.detail || `Upload failed (${res.status})`);
    }

    const doc = await res.json();
    showResult(doc);
    loadHistory();
  } catch (err) {
    showError(err.message);
  } finally {
    progressSection.hidden = true;
    submitBtn.disabled = false;
    selectedFile = null;
    fileInput.value = "";
    fileName.hidden = true;
  }
});

function showResult(doc) {
  resultMeta.innerHTML = `
    <span>${doc.filename}</span>
    <span>${doc.page_count} pages</span>
    <span>${formatSize(doc.file_size)}</span>
  `;
  resultBody.innerHTML = markdownToHtml(doc.summary);
  resultSection.hidden = false;
  resultSection.scrollIntoView({ behavior: "smooth", block: "start" });
}

function showError(msg) {
  hideError();
  const el = document.createElement("div");
  el.className = "error-message";
  el.id = "error-msg";
  el.textContent = msg;
  document.querySelector(".upload-section").prepend(el);
}

function hideError() {
  const el = document.getElementById("error-msg");
  if (el) el.remove();
}

async function loadHistory() {
  try {
    const res = await fetch("/api/documents");
    const docs = await res.json();

    if (docs.length === 0) {
      historyList.innerHTML = '<p class="empty-state">No documents processed yet.</p>';
      return;
    }

    historyList.innerHTML = docs
      .map(
        (d) => `
      <div class="history-card" onclick="this.classList.toggle('expanded')">
        <div class="history-card-header">
          <span class="history-card-title">${escapeHtml(d.filename)}</span>
          <span class="history-card-date">${formatDate(d.created_at)}</span>
        </div>
        <div class="history-card-meta">${d.page_count} pages &middot; ${formatSize(d.file_size)}</div>
        <div class="history-card-summary">${markdownToHtml(d.summary)}</div>
      </div>
    `
      )
      .join("");
  } catch {
    historyList.innerHTML = '<p class="empty-state">Failed to load history.</p>';
  }
}

// Simple markdown to HTML (headings, bold, italic, lists, paragraphs)
function markdownToHtml(md) {
  if (!md) return "";
  let html = escapeHtml(md);
  // Headings
  html = html.replace(/^### (.+)$/gm, "<h3>$1</h3>");
  html = html.replace(/^## (.+)$/gm, "<h2>$1</h2>");
  html = html.replace(/^# (.+)$/gm, "<h1>$1</h1>");
  // Bold & italic
  html = html.replace(/\*\*(.+?)\*\*/g, "<strong>$1</strong>");
  html = html.replace(/\*(.+?)\*/g, "<em>$1</em>");
  // Unordered lists
  html = html.replace(/^- (.+)$/gm, "<li>$1</li>");
  html = html.replace(/((?:<li>.*<\/li>\n?)+)/g, "<ul>$1</ul>");
  // Line breaks → paragraphs
  html = html
    .split(/\n{2,}/)
    .map((p) => {
      p = p.trim();
      if (!p || p.startsWith("<h") || p.startsWith("<ul")) return p;
      return `<p>${p.replace(/\n/g, "<br>")}</p>`;
    })
    .join("\n");
  return html;
}

function escapeHtml(str) {
  const div = document.createElement("div");
  div.textContent = str;
  return div.innerHTML;
}

function formatSize(bytes) {
  if (bytes < 1024) return bytes + " B";
  if (bytes < 1024 * 1024) return (bytes / 1024).toFixed(1) + " KB";
  return (bytes / (1024 * 1024)).toFixed(1) + " MB";
}

function formatDate(iso) {
  if (!iso) return "";
  const d = new Date(iso);
  return d.toLocaleDateString(undefined, {
    month: "short",
    day: "numeric",
    hour: "2-digit",
    minute: "2-digit",
  });
}

// Load history on page load
loadHistory();
