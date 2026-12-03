# SortDock

A local-first Windows web app for organizing messy folders (like `Downloads`) with **two-level classification**, **deep file content inspection**, **exact duplicate detection**, **whole-folder sorting**, **live progress & ETA**, and **one-click Undo** — all without ever deleting a file or uploading anything to the cloud.

---

## Features

- **Two-Level Classification (`Category \ Subcategory`)** — Goes far beyond file extensions (e.g., `Academic \ Lab Records & Reports`, `Career \ Resumes & CVs`, `Finance \ Invoices & Receipts`, `Personal & Legal \ IDs & Gov Forms`, `Dev & Data \ Secrets & Keys`, `Images \ Diagrams & Architecture`, `Software & Archives \ Installers & Apps`).
- **Deep Local Content Inspector** — Reads inside `.pdf` (`pypdf`), `.docx`, `.pptx`, `.xlsx`, `.txt`/`.md`/`.json`/`.csv`, `.zip` member lists, and image dimensions/EXIF/transparency (`pillow`) so even generic filenames like `download.pdf` or numeric invoice PDFs get sorted accurately.
- **Optional Local AI (Ollama)** — Runs 100% offline without Ollama, or optionally connects to a local Ollama server (`http://127.0.0.1:11434`) to classify ambiguous/low-confidence files.
- **Include Existing Subfolders (Optional Toggle)** — Inspects and moves existing subfolders **intact** (preserving their internal files) while automatically protecting the app folder, destination folder, and organizer category folders.
- **Preview Before Moving & Live Progress / ETA** — Inspect proposed folder cards or browse the searchable file table, preview images and extracted text, skip or reassign individual/bulk items, choose any **From** and **Save to** path using the full-PC folder browser, and track live move progress and remaining time.
- **Exact Duplicate Detection** — Finds identical files via SHA-256 hash and groups extra copies safely into `Review & Cleanup \ Duplicates` while keeping the cleanest original filename.
- **Zero Deletions & One-Click Undo** — Only creates folders and moves files (with collision-safe renaming like `file (2).ext`). Every sort saves a persistent manifest in `history/` so you can restore all files to their exact original locations in one click.
- **Visual Rule Editor** — Add, edit, reorder, or delete categories, keywords, and extensions directly from the dashboard (`rules.json`).

---

## Quick Start (Windows)

### Prerequisites
- Windows 10/11
- Python 3.10+ (or [`uv`](https://docs.astral.sh/uv/) — `start.bat` uses `uv` if installed, otherwise falls back to standard `python` / `py -3`)

### Option 1: One-Click Launcher
Double-click **`start.bat`** inside the `sortdock` folder. It sets up the Python virtual environment (on first run), starts the local server, and opens the dashboard at:

```text
http://127.0.0.1:8770/
```

### Option 2: Run Manually from PowerShell
```powershell
python -m venv .venv
.venv\Scripts\pip install -r requirements.txt
.venv\Scripts\python app\server.py
```
Then open **http://127.0.0.1:8770/** in your browser.

---

## How Classification Works

The local engine in `app/classifier.py` runs in **3 passes**:

1. **Pass 1 — High-Precision Rules:** Matches exact SHA-256 duplicates, dedicated file types (`.env`, `.dwg`, `.exe`, `.pptx`, `.zip`), and filename keywords/regex patterns.
2. **Pass 2 — Content Inspection:** Searches extracted text from PDFs, Office docs, and text files against rule content keywords.
3. **Pass 3 — Smart Heuristics & Fallbacks:** Uses image metadata (camera EXIF, standard screen resolutions for PNG screenshots, small transparent PNG assets, high-res wallpapers) and file-type catch-alls.

When **Include folders** is enabled, subfolders are classified by name, code-project markers (`package.json`, `.git`, `requirements.txt`, `node_modules`), and dominant file types inside.

---

## Optional Local AI Setup (Ollama)

1. Install [Ollama](https://ollama.com/download) (free, runs locally).
2. Pull a fast model:
   ```powershell
   ollama pull qwen2.5:3b
   ```
3. Click **Local AI** in the dashboard top bar to refine low-confidence (*Worth checking*) files.

---

## Privacy & Safety

- **Localhost only:** The server binds exclusively to `127.0.0.1:8770` with `Origin` validation on all `POST` endpoints.
- **No cloud uploads:** File contents, thumbnails, and metadata never leave your PC.
- **No deletions:** Files are only moved into folders—never deleted or overwritten.
- **Persistent state & history:** Scan cache is stored locally in `state_cache.json` and undo manifests in `history/run_*.json`.

---

## Project Structure

```text
sortdock/
├── app/
│   ├── inspector.py     # Read-only content, metadata, ZIP, and folder inspector
│   ├── classifier.py    # 3-pass rule engine, duplicate detector, and Ollama client
│   ├── organizer.py     # Collision-safe move engine with live ETA and Undo manifests
│   └── server.py        # Local HTTP server (127.0.0.1:8770) and REST API
├── web/
│   ├── index.html       # Single-page dashboard layout
│   ├── styles.css       # Light/dark theme design system
│   └── app.js           # Interactive UI, folder picker, previews, and live progress
├── rules.json           # Editable two-level classification rules
├── requirements.txt     # Python dependencies (pypdf, pillow)
├── start.bat            # Windows double-click launcher
├── .gitignore           # Excludes .venv/, history/, and state_cache.json
├── README.md
└── LICENSE
```

---

## License

MIT License — see [LICENSE](LICENSE) for details.
