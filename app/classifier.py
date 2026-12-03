"""Three-pass two-level rule engine + optional local Ollama AI classifier.
Pass 1: High-precision filename keywords/regex + dedicated extensions (.env, .dwg, .exe, .pptx, .zip...)
Pass 2: Extracted file content text keywords (reads inside PDFs, DOCX, PPTX, XLSX, TXT/JSON)
Pass 3: Smart image metadata heuristics + catch-all file-type rules
"""
import json
import os
import re
import urllib.error
import urllib.request

SCREEN_RESOLUTIONS = {
    (1920, 1080), (1080, 1920), (2560, 1440), (1440, 2560),
    (1366, 768), (1280, 720), (1440, 900), (1600, 900),
    (3840, 2160), (2560, 1600), (1920, 1200), (1080, 2400),
    (1080, 2340), (1170, 2532), (1284, 2778), (1080, 2280),
}
OLLAMA_URL = os.environ.get("OLLAMA_URL", "http://127.0.0.1:11434")


def _clean_name_score(name: str) -> tuple:
    """Prefer keeping the cleanest original name when picking a duplicate keeper."""
    low = name.lower()
    has_copy_num = bool(re.search(r"\(\d+\)|_compressed| - copy|copy\b", low))
    return (1 if has_copy_num else 0, len(name), low)


def detect_duplicates(files: list[dict]) -> dict[int, dict]:
    """Return map of duplicate_id -> {keep_id, keep_name} for exact SHA-256 matches."""
    by_hash: dict[str, list[dict]] = {}
    for f in files:
        if f.get("sha256") and f["size"] > 0:
            by_hash.setdefault(f["sha256"], []).append(f)

    dupe_map = {}
    for group in by_hash.values():
        if len(group) < 2:
            continue
        group.sort(key=lambda r: _clean_name_score(r["name"]))
        keeper = group[0]
        for dup in group[1:]:
            dupe_map[dup["id"]] = {"keep_id": keeper["id"], "keep_name": keeper["name"]}
    return dupe_map


def _match_pass1_filename_or_dedicated(f: dict, rule: dict) -> tuple[bool, str, str]:
    name = f["name"]
    low_name = name.lower()
    ext = f["ext"]

    ded_exts = [e.lower() for e in rule.get("dedicated_extensions", [])]
    if ded_exts and ext in ded_exts:
        return True, f"Dedicated file type ({ext})", "high"

    allowed = [e.lower() for e in rule.get("allowed_extensions", [])]
    if allowed and ext not in allowed:
        return False, "", ""

    for rx in rule.get("filename_regex", []):
        try:
            if re.search(rx, name, re.I):
                return True, f"Filename matched pattern `{rx}`", "high"
        except re.error:
            pass

    for kw in rule.get("filename_keywords", []):
        if kw.lower() in low_name:
            return True, f"Filename matched '{kw}'", "high"

    return False, "", ""


def _match_pass2_content(f: dict, rule: dict) -> tuple[bool, str, str]:
    ct_kws = [k.lower() for k in rule.get("content_keywords", [])]
    snippet = (f.get("snippet") or "").lower()
    if not ct_kws or not snippet:
        return False, "", ""

    allowed = [e.lower() for e in rule.get("allowed_extensions", [])]
    if allowed and f["ext"] not in allowed:
        return False, "", ""

    min_ct = int(rule.get("min_content_hits", 1))
    hits = [kw for kw in ct_kws if kw in snippet]
    if len(hits) >= min_ct:
        shown = ", ".join(f"'{h}'" for h in hits[:3])
        return True, f"File content matched {shown}", "high"
    return False, "", ""


def _match_pass3_extension(f: dict, rule: dict) -> tuple[bool, str, str]:
    exts = [e.lower() for e in rule.get("extensions", [])]
    if exts and f["ext"] in exts:
        conf = "low" if rule.get("id") in ("docs_general", "img_general") else "medium"
        return True, f"File type ({f['ext']})", conf
    return False, "", ""


def _image_heuristic(f: dict) -> tuple[str, str, str, str, str] | None:
    meta = f.get("meta") or {}
    w, h = meta.get("width", 0), meta.get("height", 0)
    if not w or not h:
        return None
    if meta.get("camera"):
        return "Images", "WhatsApp & Personal Photos", "📸", f"Camera EXIF: {meta['camera']}", "high"
    if f["ext"] == ".png" and (w, h) in SCREEN_RESOLUTIONS:
        return "Images", "Screenshots", "📱", f"Screen resolution PNG ({w}x{h})", "medium"
    if f["ext"] == ".png" and meta.get("has_alpha") and w <= 512 and h <= 512:
        return "Images", "Wallpapers & Assets", "🎨", f"Transparent PNG icon/asset ({w}x{h})", "medium"
    if max(w, h) >= 3200 and min(w, h) >= 1800 and not meta.get("camera"):
        return "Images", "Wallpapers & Assets", "🎨", f"High-res wallpaper ({w}x{h})", "medium"
    return None


def _classify_folder_item(f: dict, rules: list[dict]) -> tuple[str, str, str, str, str]:
    """Classify an existing subfolder by name, code markers, and dominant file types inside."""
    name = f["name"]
    low = name.lower()
    meta = f.get("meta") or {}
    count = int(meta.get("item_count", 0))
    ext_counts = meta.get("ext_counts") or {}
    markers = set(meta.get("markers") or [])

    if count == 0:
        return "Review & Cleanup", "Empty Folders", "🧹", "Empty folder (0 files)", "high"

    # 1. Strong folder-name matches against high-priority rules (CAD, Academic, Career, Gov, etc.)
    for rule in rules:
        for kw in rule.get("filename_keywords", []):
            if kw.lower() in low:
                return rule["category"], rule["subcategory"], rule.get("emoji", "📁"), f"Folder name matched '{kw}'", "high"

    # 2. Saved browser webpage asset folders ("..._files") or code projects
    if low.endswith("_files") or (markers & {"package.json", "requirements.txt", "pyproject.toml", "cargo.toml", "go.mod", ".git", "node_modules", "manage.py"}):
        why = "Saved webpage folder" if low.endswith("_files") else f"Code project folder ({', '.join(sorted(markers)[:2])})"
        return "Dev & Data", "Code, Notes & Web", "💻", why, "high"

    # 3. Dominant file types inside the folder
    total = sum(ext_counts.values()) or 1
    img_n = sum(ext_counts.get(e, 0) for e in (".jpg", ".jpeg", ".png", ".webp", ".gif", ".heic", ".bmp", ".svg"))
    vid_n = sum(ext_counts.get(e, 0) for e in (".mp4", ".mov", ".mkv", ".avi", ".webm"))
    cad_n = sum(ext_counts.get(e, 0) for e in (".dwg", ".dxf", ".bak"))
    doc_n = sum(ext_counts.get(e, 0) for e in (".pdf", ".docx", ".doc", ".pptx", ".xlsx", ".txt"))
    code_n = sum(ext_counts.get(e, 0) for e in (".py", ".js", ".ts", ".jsx", ".tsx", ".html", ".css", ".json", ".md", ".sql"))

    if cad_n > 0 and (cad_n / total >= 0.25 or "dwg" in low or "plan" in low):
        return "Personal & Legal", "Building Plans & CAD", "📐", f"Folder contains {cad_n} CAD/plan files", "high"
    if (img_n + vid_n) / total >= 0.65:
        if vid_n > img_n:
            return "Media", "Videos", "🎬", f"Folder contains {vid_n} videos", "medium"
        return "Images", "Photo & Image Folders", "📸", f"Folder contains {img_n} images", "high"
    if code_n / total >= 0.5 or low in ("backend", "frontend", "src", "docs", "application flow"):
        return "Dev & Data", "Code, Notes & Web", "💻", f"Folder contains code/docs ({count} files)", "medium"
    if doc_n / total >= 0.6:
        return "Documents", "Document Folders", "📑", f"Folder contains {doc_n} documents", "medium"

    return "Review & Cleanup", "Uncategorized", "📁", f"Folder with mixed files ({count} items)", "low"


def classify_files(files: list[dict], rules_cfg: dict) -> list[dict]:
    """Attach category, subcategory, emoji, reason, confidence, dupe_of, enabled to each file/folder."""
    rules = sorted(rules_cfg.get("rules", []), key=lambda r: -int(r.get("priority", 50)))
    dupe_map = detect_duplicates([f for f in files if not f.get("is_dir")])

    out = []
    for f in files:
        item = dict(f)
        item["enabled"] = True
        item["source"] = "rule"
        item["dupe_of"] = None

        if f.get("is_dir"):
            cat, sub, em, rsn, cnf = _classify_folder_item(f, rules)
            item.update(category=cat, subcategory=sub, emoji=em, reason=rsn, confidence=cnf)
            out.append(item)
            continue

        if f["id"] in dupe_map:
            info = dupe_map[f["id"]]
            item.update(
                category="Review & Cleanup",
                subcategory="Duplicates",
                emoji="🗂️",
                reason=f"Exact duplicate of {info['keep_name']}",
                confidence="high",
                dupe_of=info,
            )
            out.append(item)
            continue

        matched = False
        # Pass 1: Filename & dedicated extensions
        for rule in rules:
            ok, reason, conf = _match_pass1_filename_or_dedicated(f, rule)
            if ok:
                item.update(category=rule["category"], subcategory=rule["subcategory"],
                            emoji=rule.get("emoji", "📁"), reason=reason, confidence=conf)
                matched = True
                break

        # Pass 2: Extracted file content text
        if not matched:
            for rule in rules:
                ok, reason, conf = _match_pass2_content(f, rule)
                if ok:
                    item.update(category=rule["category"], subcategory=rule["subcategory"],
                                emoji=rule.get("emoji", "📁"), reason=reason, confidence=conf)
                    matched = True
                    break

        # Pass 3: Image heuristics & catch-all extension rules
        if not matched:
            for rule in rules:
                ok, reason, conf = _match_pass3_extension(f, rule)
                if ok:
                    if rule.get("id") == "img_general":
                        h = _image_heuristic(f)
                        if h:
                            cat, sub, em, rsn, cnf = h
                            item.update(category=cat, subcategory=sub, emoji=em, reason=rsn, confidence=cnf)
                            matched = True
                            break
                    item.update(category=rule["category"], subcategory=rule["subcategory"],
                                emoji=rule.get("emoji", "📁"), reason=reason, confidence=conf)
                    matched = True
                    break

        if not matched:
            item.update(
                category="Review & Cleanup",
                subcategory="Uncategorized",
                emoji="❓",
                reason="No specific rule matched",
                confidence="low",
            )
        out.append(item)
    return out


def check_ollama() -> dict:
    try:
        req = urllib.request.Request(f"{OLLAMA_URL}/api/tags")
        with urllib.request.urlopen(req, timeout=1.5) as resp:
            data = json.loads(resp.read().decode("utf-8"))
            models = [m["name"] for m in data.get("models", [])]
            return {"available": True, "models": models, "url": OLLAMA_URL}
    except Exception:
        return {"available": False, "models": [], "url": OLLAMA_URL}


def classify_with_ollama(items: list[dict], rules_cfg: dict, model: str, only_low: bool = True, progress_cb=None) -> int:
    """Use a local Ollama model to classify low-confidence (or all non-dupe) files in-place."""
    targets = [
        it for it in items
        if not it.get("dupe_of") and (not only_low or it.get("confidence") == "low")
    ]
    if not targets:
        return 0

    buckets = []
    seen = set()
    for r in rules_cfg.get("rules", []):
        pair = (r["category"], r["subcategory"], r.get("emoji", "📁"))
        if (pair[0], pair[1]) not in seen:
            seen.add((pair[0], pair[1]))
            buckets.append(pair)
    bucket_lines = "\n".join(f"- {c} / {s}" for c, s, _ in buckets)
    emoji_map = {(c, s): em for c, s, em in buckets}

    updated = 0
    total = len(targets)
    if progress_cb:
        progress_cb(0, total)

    for idx, it in enumerate(targets, 1):
        snippet = (it.get("snippet") or "")[:700]
        meta = it.get("meta") or {}
        prompt = (
            "Classify this Windows Downloads file into ONE of these Category / Subcategory folders:\n"
            f"{bucket_lines}\n\n"
            f"Filename: {it['name']}\n"
            f"Extension: {it['ext']}\n"
            f"Size bytes: {it['size']}\n"
            + (f"Metadata: {json.dumps(meta)}\n" if meta else "")
            + (f"Content snippet: {snippet}\n" if snippet else "")
            + '\nRespond ONLY with JSON: {"category": "...", "subcategory": "...", "reason": "short 5-word reason"}'
        )
        body = json.dumps({"model": model, "prompt": prompt, "format": "json", "stream": False}).encode("utf-8")
        req = urllib.request.Request(
            f"{OLLAMA_URL}/api/generate",
            data=body,
            headers={"Content-Type": "application/json"},
        )
        try:
            with urllib.request.urlopen(req, timeout=45) as resp:
                raw = json.loads(resp.read().decode("utf-8")).get("response", "{}")
                ans = json.loads(raw)
                cat, sub = ans.get("category", "").strip(), ans.get("subcategory", "").strip()
                if (cat, sub) in emoji_map:
                    it["category"] = cat
                    it["subcategory"] = sub
                    it["emoji"] = emoji_map[(cat, sub)]
                    it["reason"] = f"Ollama ({model}): {ans.get('reason', 'classified')[:80]}"
                    it["confidence"] = "high"
                    it["source"] = "ollama"
                    updated += 1
        except Exception:
            pass
        if progress_cb:
            progress_cb(idx, total)

    return updated
