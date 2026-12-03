"""Deep local content inspector for SortDock.
Read-only: never modifies or moves any file.
Extracts SHA-256, text snippets (PDF, DOCX, PPTX, XLSX, TXT/MD/CSV/JSON/HTML),
ZIP member previews, and image dimensions/EXIF/transparency.
"""
import hashlib
import logging
import os
import re
import xml.etree.ElementTree as ET
import zipfile
from concurrent.futures import ThreadPoolExecutor

logging.getLogger("pypdf").setLevel(logging.ERROR)

TEXT_EXTS = {
    ".txt", ".md", ".csv", ".tsv", ".json", ".html", ".htm", ".xml",
    ".yaml", ".yml", ".env", ".url", ".py", ".js", ".ts", ".css",
    ".sql", ".sh", ".bat", ".ini", ".cfg", ".log",
}
IMG_EXTS = {".png", ".jpg", ".jpeg", ".webp", ".gif", ".bmp", ".tif", ".tiff"}
MAX_SNIPPET = 1800
MAX_HASH_MB = 512  # fast partial+size fingerprint for >512MB files, full sha256 otherwise


def file_hash(path: str, size: int) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        if size <= MAX_HASH_MB * 1024 * 1024:
            for chunk in iter(lambda: f.read(1 << 20), b""):
                h.update(chunk)
        else:
            # For giant installers/ISOs (>512MB): size + first 2MB + middle 2MB + last 2MB
            h.update(str(size).encode())
            h.update(f.read(2 << 20))
            f.seek(size // 2)
            h.update(f.read(2 << 20))
            f.seek(max(0, size - (2 << 20)))
            h.update(f.read(2 << 20))
    return h.hexdigest()


def clean_text(s: str) -> str:
    return re.sub(r"\s+", " ", s or "").strip()[:MAX_SNIPPET]


def extract_pdf(path: str) -> str:
    try:
        from pypdf import PdfReader
        reader = PdfReader(path, strict=False)
        if reader.is_encrypted:
            return "[encrypted pdf]"
        parts = []
        for page in reader.pages[:2]:
            txt = page.extract_text() or ""
            if txt.strip():
                parts.append(txt)
            if sum(len(p) for p in parts) >= MAX_SNIPPET:
                break
        return clean_text(" ".join(parts))
    except Exception:
        return ""


def extract_xml_text(zf: zipfile.ZipFile, member: str) -> str:
    try:
        data = zf.read(member)
        root = ET.fromstring(data)
        return " ".join(t.strip() for t in root.itertext() if t and t.strip())
    except Exception:
        return ""


def extract_office(path: str, ext: str) -> str:
    try:
        with zipfile.ZipFile(path, "r") as zf:
            names = zf.namelist()
            if ext == ".docx" and "word/document.xml" in names:
                return clean_text(extract_xml_text(zf, "word/document.xml"))
            if ext == ".pptx":
                slides = sorted(n for n in names if re.match(r"ppt/slides/slide\d+\.xml$", n))[:4]
                return clean_text(" ".join(extract_xml_text(zf, s) for s in slides))
            if ext == ".xlsx" and "xl/sharedStrings.xml" in names:
                return clean_text(extract_xml_text(zf, "xl/sharedStrings.xml"))
    except Exception:
        pass
    return ""


def extract_zip_preview(path: str) -> tuple[str, list[str]]:
    try:
        with zipfile.ZipFile(path, "r") as zf:
            entries = [n for n in zf.namelist() if not n.endswith("/")][:20]
            preview = ", ".join(entries[:12])
            return clean_text(f"ZIP contents ({len(zf.namelist())} items): {preview}"), entries
    except Exception:
        return "", []


def extract_image_meta(path: str) -> dict:
    try:
        from PIL import Image
        with Image.open(path) as im:
            w, h = im.size
            has_alpha = im.mode in ("RGBA", "LA") or ("transparency" in im.info)
            camera = ""
            try:
                exif = im.getexif()
                if exif:
                    make = str(exif.get(271, "")).strip()
                    model = str(exif.get(272, "")).strip()
                    camera = f"{make} {model}".strip()
            except Exception:
                pass
            return {"width": w, "height": h, "has_alpha": bool(has_alpha), "camera": camera}
    except Exception:
        return {}


def inspect_one(entry_info: tuple[int, str, str, int, float]) -> dict:
    fid, path, name, size, mtime = entry_info
    ext = os.path.splitext(name)[1].lower()
    rec = {
        "id": fid,
        "name": name,
        "path": path,
        "ext": ext,
        "size": size,
        "mtime": mtime,
        "sha256": "",
        "snippet": "",
        "meta": {},
    }
    try:
        rec["sha256"] = file_hash(path, size)
    except Exception as e:
        rec["error"] = str(e)[:160]
        return rec

    if ext == ".pdf":
        rec["snippet"] = extract_pdf(path)
    elif ext in (".docx", ".pptx", ".xlsx"):
        rec["snippet"] = extract_office(path, ext)
    elif ext in TEXT_EXTS:
        try:
            with open(path, "r", encoding="utf-8", errors="replace") as f:
                rec["snippet"] = clean_text(f.read(3000))
        except Exception:
            pass
    elif ext == ".zip":
        snippet, entries = extract_zip_preview(path)
        rec["snippet"] = snippet
        rec["meta"]["zip_entries"] = entries
    elif ext in IMG_EXTS:
        rec["meta"] = extract_image_meta(path)

    return rec


def inspect_directory_entry(fid: int, path: str, name: str, mtime: float) -> dict:
    """Inspect an existing subfolder quickly (capped sample walk so huge node_modules stay fast)."""
    ext_counts: dict[str, int] = {}
    sample_names: list[str] = []
    markers: set[str] = set()
    total_files = 0
    total_size = 0
    capped = False
    CODE_MARKERS = {"package.json", "requirements.txt", "pyproject.toml", "cargo.toml", "go.mod", ".git", "node_modules", "dockerfile", "index.html", "manage.py"}

    for dp, dirs, fs in os.walk(path):
        for d in list(dirs):
            if d.lower() in CODE_MARKERS:
                markers.add(d.lower())
        # Don't descend deep into massive vendor/dependency dirs during quick inspection
        dirs[:] = [d for d in dirs if d.lower() not in {"node_modules", ".git", ".venv", "venv", "__pycache__"}]
        for f in fs:
            total_files += 1
            low = f.lower()
            if low in CODE_MARKERS:
                markers.add(low)
            ext = os.path.splitext(low)[1] or "(no ext)"
            ext_counts[ext] = ext_counts.get(ext, 0) + 1
            if len(sample_names) < 15:
                sample_names.append(f)
            try:
                total_size += os.path.getsize(os.path.join(dp, f))
            except OSError:
                pass
            if total_files >= 400:
                capped = True
                break
        if capped:
            break

    top_exts = sorted(ext_counts.items(), key=lambda kv: -kv[1])[:6]
    ext_summary = ", ".join(f"{e} ({c})" for e, c in top_exts)
    count_label = f"{total_files}+" if capped else str(total_files)
    snippet_lines = [f"Folder with {count_label} files" + (f" · Types: {ext_summary}" if ext_summary else " (empty)")]
    if sample_names:
        snippet_lines.append("Sample files: " + ", ".join(sample_names[:12]))

    return {
        "id": fid,
        "name": name,
        "path": path,
        "ext": "(folder)",
        "is_dir": True,
        "size": total_size,
        "mtime": mtime,
        "sha256": "",
        "snippet": "\n".join(snippet_lines),
        "meta": {
            "item_count": total_files,
            "capped": capped,
            "ext_counts": ext_counts,
            "markers": sorted(markers),
            "sample_names": sample_names,
        },
    }


def inspect_folder(
    folder: str,
    ignore_files: list[str],
    ignore_exts: list[str],
    progress_cb=None,
    include_folders: bool = False,
    protected_folders: set[str] | None = None,
) -> dict:
    folder = os.path.abspath(os.path.expanduser(folder))
    if not os.path.isdir(folder):
        raise ValueError(f"Folder does not exist: {folder}")

    ign_files = {x.lower() for x in (ignore_files or [])}
    ign_exts = {x.lower() for x in (ignore_exts or [])}
    prot = {x.lower() for x in (protected_folders or set())}

    raw_files = []
    raw_dirs = []
    existing_folders = []
    for entry in os.scandir(folder):
        try:
            if entry.is_dir(follow_symlinks=False):
                existing_folders.append(entry.name)
                low = entry.name.lower()
                if include_folders and low not in prot and not low.startswith(".") and not low.startswith("$"):
                    st = entry.stat()
                    raw_dirs.append((entry.path, entry.name, st.st_mtime))
            elif entry.is_file(follow_symlinks=False):
                low = entry.name.lower()
                ext = os.path.splitext(low)[1]
                if low in ign_files or ext in ign_exts:
                    continue
                st = entry.stat()
                raw_files.append((entry.path, entry.name, st.st_size, st.st_mtime))
        except OSError:
            continue

    raw_files.sort(key=lambda x: x[1].lower())
    raw_dirs.sort(key=lambda x: x[1].lower())
    indexed_files = [(i, p, n, sz, mt) for i, (p, n, sz, mt) in enumerate(raw_files)]
    offset = len(indexed_files)
    total = len(indexed_files) + len(raw_dirs)
    results = []
    if progress_cb:
        progress_cb(0, total)

    with ThreadPoolExecutor(max_workers=8) as ex:
        for n, rec in enumerate(ex.map(inspect_one, indexed_files), 1):
            rec["is_dir"] = False
            results.append(rec)
            if progress_cb and (n % 10 == 0 or n == total):
                progress_cb(n, total)

    for k, (dp, dname, dmtime) in enumerate(raw_dirs):
        rec = inspect_directory_entry(offset + k, dp, dname, dmtime)
        results.append(rec)
        done = offset + k + 1
        if progress_cb and (done % 5 == 0 or done == total):
            progress_cb(done, total)

    return {
        "folder": folder,
        "files": results,
        "existing_folders": sorted(existing_folders),
        "total_bytes": sum(r["size"] for r in results),
    }
