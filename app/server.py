"""Local HTTP server for SortDock.
Runs strictly on 127.0.0.1:8770. Nothing leaves your computer.
Persists scan/plan state in state_cache.json and move manifests in history/.
"""
import json
import mimetypes
import os
import shutil
import string
import subprocess
import sys
import threading
import time
import urllib.parse
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WEB = os.path.join(ROOT, "web")
RULES_PATH = os.path.join(ROOT, "rules.json")
HISTORY_DIR = os.path.join(ROOT, "history")
STATE_CACHE = os.path.join(ROOT, "state_cache.json")
PORT = int(os.environ.get("PORT", 8770))

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from classifier import check_ollama, classify_files, classify_with_ollama
from inspector import inspect_folder
from organizer import apply_plan, list_history, undo_run

DEFAULT_DOWNLOADS = os.path.join(os.path.expanduser("~"), "Downloads")
THIS_PC = "__THIS_PC__"


def _empty_job() -> dict:
    return {
        "running": False,
        "kind": None,
        "done": 0,
        "total": 0,
        "remaining": 0,
        "bytes_done": 0,
        "bytes_total": 0,
        "current_file": "",
        "elapsed_sec": 0.0,
        "eta_sec": None,
        "message": "",
        "error": None,
        "result": None,
    }


STATE = {
    "folder": DEFAULT_DOWNLOADS if os.path.isdir(DEFAULT_DOWNLOADS) else os.path.expanduser("~"),
    "dest_folder": "",
    "include_folders": False,
    "raw_files": [],
    "items": [],
    "existing_folders": [],
    "total_bytes": 0,
    "scanned_at": None,
    "job": _empty_job(),
}
LOCK = threading.Lock()


def protected_folder_names(rules: dict) -> set[str]:
    """Never move this app's own folder, the destination folder, or organizer category folders."""
    names = {os.path.basename(ROOT).lower(), "review & cleanup"}
    for r in rules.get("rules", []):
        if r.get("category"):
            names.add(r["category"].strip().lower())
    if STATE["dest_folder"]:
        names.add(os.path.basename(STATE["dest_folder"].rstrip("/\\")).lower())
    return names


def save_state_cache():
    payload = {
        "folder": STATE["folder"],
        "dest_folder": STATE["dest_folder"],
        "include_folders": STATE["include_folders"],
        "existing_folders": STATE["existing_folders"],
        "total_bytes": STATE["total_bytes"],
        "scanned_at": STATE["scanned_at"],
        "items": STATE["items"],
        "raw_files": STATE["raw_files"],
    }
    tmp = STATE_CACHE + ".tmp"
    try:
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(payload, f, ensure_ascii=False)
        os.replace(tmp, STATE_CACHE)
    except Exception:
        pass


def load_state_cache():
    if not os.path.isfile(STATE_CACHE):
        return
    try:
        with open(STATE_CACHE, encoding="utf-8") as f:
            data = json.load(f)
        folder = data.get("folder") or STATE["folder"]
        if os.path.isdir(folder):
            STATE["folder"] = folder
        STATE["dest_folder"] = data.get("dest_folder") or ""
        STATE["include_folders"] = bool(data.get("include_folders", False))
        # Keep only items that still exist on disk
        items = [it for it in (data.get("items") or []) if os.path.exists(it.get("path", ""))]
        raw = [it for it in (data.get("raw_files") or []) if os.path.exists(it.get("path", ""))]
        STATE["items"] = items
        STATE["raw_files"] = raw
        STATE["existing_folders"] = data.get("existing_folders") or []
        STATE["total_bytes"] = sum(int(i.get("size", 0)) for i in items)
        STATE["scanned_at"] = data.get("scanned_at") if items else None
    except Exception:
        pass


def load_rules() -> dict:
    with open(RULES_PATH, encoding="utf-8") as f:
        return json.load(f)


def save_rules(cfg: dict):
    with open(RULES_PATH, "w", encoding="utf-8") as f:
        json.dump(cfg, f, indent=2, ensure_ascii=False)


def build_summary() -> dict:
    items = STATE["items"]
    dupes = [i for i in items if i.get("dupe_of")]
    installers = [i for i in items if i.get("subcategory") == "Installers & Apps" and not i.get("dupe_of")]
    low_conf = [i for i in items if i.get("confidence") == "low" and not i.get("dupe_of")]
    secrets = [i for i in items if i.get("subcategory") == "Secrets & Keys" and not i.get("dupe_of")]
    return {
        "total_files": len(items),
        "folder_items_count": sum(1 for i in items if i.get("is_dir")),
        "enabled_files": sum(1 for i in items if i.get("enabled", True)),
        "total_bytes": sum(i.get("size", 0) for i in items),
        "dupe_count": len(dupes),
        "dupe_bytes": sum(i.get("size", 0) for i in dupes),
        "installer_count": len(installers),
        "installer_bytes": sum(i.get("size", 0) for i in installers),
        "low_conf_count": len(low_conf),
        "secrets_count": len(secrets),
        "existing_folders_count": len(STATE["existing_folders"]),
    }


def compact_item(it: dict) -> dict:
    return {
        "id": it["id"],
        "name": it["name"],
        "path": it["path"],
        "ext": it["ext"],
        "is_dir": bool(it.get("is_dir")),
        "size": it["size"],
        "mtime": it["mtime"],
        "category": it["category"],
        "subcategory": it["subcategory"],
        "emoji": it.get("emoji", "📁"),
        "reason": it.get("reason", ""),
        "confidence": it.get("confidence", "medium"),
        "source": it.get("source", "rule"),
        "dupe_of": it.get("dupe_of"),
        "enabled": it.get("enabled", True),
        "has_snippet": bool(it.get("snippet")),
        "snippet": (it.get("snippet") or "")[:600],
        "meta": it.get("meta") or {},
    }


def list_drives() -> list[dict]:
    drives = []
    if sys.platform.startswith("win"):
        for c in string.ascii_uppercase:
            p = f"{c}:\\"
            if os.path.isdir(p):
                free_gb, total_gb = 0.0, 0.0
                try:
                    u = shutil.disk_usage(p)
                    free_gb = round(u.free / 1e9, 1)
                    total_gb = round(u.total / 1e9, 1)
                except OSError:
                    pass
                drives.append({
                    "name": f"Local Disk ({c}:)",
                    "label": f"{c}:\\",
                    "path": p,
                    "free_gb": free_gb,
                    "total_gb": total_gb,
                    "is_drive": True,
                })
    else:
        drives.append({"name": "Root (/)", "label": "/", "path": "/", "free_gb": 0, "total_gb": 0, "is_drive": True})
    return drives


def quick_places() -> list[dict]:
    home = os.path.expanduser("~")
    onedrive = os.environ.get("OneDrive") or os.environ.get("OneDriveConsumer") or os.path.join(home, "OneDrive")
    places = [{"name": "This PC", "path": THIS_PC, "icon": "drive"}]
    seen = set()

    def add_if(label, candidates):
        for p in candidates:
            if p and os.path.isdir(p):
                norm = os.path.normcase(os.path.abspath(p))
                if norm not in seen:
                    seen.add(norm)
                    places.append({"name": label, "path": os.path.abspath(p), "icon": "folder"})
                    return

    add_if("Downloads", [os.path.join(home, "Downloads")])
    add_if("Desktop", [os.path.join(home, "Desktop"), os.path.join(onedrive, "Desktop")])
    add_if("Documents", [os.path.join(home, "Documents"), os.path.join(onedrive, "Documents")])
    add_if("Pictures", [os.path.join(home, "Pictures"), os.path.join(onedrive, "Pictures")])
    add_if("Videos", [os.path.join(home, "Videos"), os.path.join(onedrive, "Videos")])
    add_if("Music", [os.path.join(home, "Music"), os.path.join(onedrive, "Music")])
    add_if("OneDrive", [onedrive])
    add_if("User Home", [home])
    for d in list_drives():
        places.append({"name": d["label"], "path": d["path"], "icon": "drive"})
    return places


def build_breadcrumbs(target: str) -> list[dict]:
    crumbs = [{"name": "This PC", "path": THIS_PC}]
    if target == THIS_PC:
        return crumbs
    drive, rest = os.path.splitdrive(target)
    if drive:
        acc = drive + "\\"
        crumbs.append({"name": acc, "path": acc})
        parts = [p for p in rest.strip("\\/").split(os.sep) if p]
    else:
        acc = "/"
        crumbs.append({"name": "/", "path": "/"})
        parts = [p for p in target.strip("/").split("/") if p]
    for part in parts:
        acc = os.path.join(acc, part)
        crumbs.append({"name": part, "path": acc})
    return crumbs


def browse_directory(path: str | None, show_hidden: bool = False) -> dict:
    places = quick_places()
    if not path or path == THIS_PC:
        return {
            "path": THIS_PC,
            "is_root": True,
            "parent": "",
            "breadcrumbs": build_breadcrumbs(THIS_PC),
            "folders": list_drives(),
            "quick": places,
        }

    target = os.path.abspath(os.path.expanduser(path))
    if not os.path.isdir(target):
        return browse_directory(THIS_PC, show_hidden=show_hidden)

    parent = os.path.dirname(target)
    if parent == target:
        parent = THIS_PC

    folders = []
    try:
        for entry in os.scandir(target):
            try:
                if not entry.is_dir(follow_symlinks=False):
                    continue
                if not show_hidden and (entry.name.startswith(".") or entry.name.startswith("$")):
                    continue
                folders.append({"name": entry.name, "path": entry.path, "is_drive": False})
            except OSError:
                continue
    except OSError:
        pass
    folders.sort(key=lambda x: x["name"].lower())

    return {
        "path": target,
        "is_root": False,
        "parent": parent,
        "breadcrumbs": build_breadcrumbs(target),
        "folders": folders,
        "quick": places,
    }


def pick_folder_dialog(prompt: str = "Choose folder") -> str | None:
    prompt = prompt.replace('"', "'")[:120]
    if sys.platform.startswith("win"):
        ps = (
            "Add-Type -AssemblyName System.Windows.Forms; "
            "$f = New-Object System.Windows.Forms.Form; $f.TopMost = $true; $f.StartPosition = 'CenterScreen'; "
            "$d = New-Object System.Windows.Forms.FolderBrowserDialog; "
            f"$d.Description = \"{prompt}\"; "
            "if ($d.ShowDialog($f) -eq [System.Windows.Forms.DialogResult]::OK) { Write-Output $d.SelectedPath }; "
            "$f.Dispose()"
        )
        r = subprocess.run(["powershell", "-NoProfile", "-STA", "-Command", ps],
                           capture_output=True, text=True, encoding="utf-8", errors="replace")
        return r.stdout.strip().rstrip("/\\") or None
    return None


def open_in_explorer(path: str, reveal: bool = True):
    norm = os.path.normpath(path)
    if sys.platform.startswith("win"):
        if reveal:
            subprocess.Popen(["explorer", "/select," + norm])
        else:
            os.startfile(norm)
    elif sys.platform == "darwin":
        subprocess.Popen(["open", "-R", norm] if reveal else ["open", norm])
    else:
        subprocess.Popen(["xdg-open", os.path.dirname(norm) if reveal else norm])


def _set_job_progress(done, total, bytes_done=0, bytes_total=0, current_file="", elapsed=0.0, eta=None, message=""):
    STATE["job"].update(
        done=done,
        total=total,
        remaining=max(0, total - done),
        bytes_done=bytes_done,
        bytes_total=bytes_total,
        current_file=current_file,
        elapsed_sec=round(elapsed, 1),
        eta_sec=round(eta, 1) if eta is not None else None,
        message=message,
    )


def run_scan_job(folder: str, include_folders: bool = False):
    started = time.time()

    def progress(done, total):
        elapsed = time.time() - started
        eta = ((total - done) / (done / elapsed)) if done > 0 and elapsed > 0.05 else None
        _set_job_progress(done, total, 0, 0, "", elapsed, eta, f"Inspecting {done}/{total} items...")

    try:
        rules = load_rules()
        prot = protected_folder_names(rules)
        res = inspect_folder(
            folder,
            rules.get("ignore_files", []),
            rules.get("ignore_extensions", []),
            progress,
            include_folders=include_folders,
            protected_folders=prot,
        )
        STATE["job"].update(message="Classifying files & checking duplicates...")
        classified = classify_files(res["files"], rules)
        with LOCK:
            old_folder = STATE["folder"]
            STATE["folder"] = res["folder"]
            STATE["include_folders"] = include_folders
            if not STATE["dest_folder"] or os.path.normcase(STATE["dest_folder"]) == os.path.normcase(old_folder):
                STATE["dest_folder"] = ""
            STATE["raw_files"] = res["files"]
            STATE["items"] = classified
            STATE["existing_folders"] = res["existing_folders"]
            STATE["total_bytes"] = res["total_bytes"]
            STATE["scanned_at"] = time.time()
            save_state_cache()
            f_cnt = sum(1 for i in classified if i.get("is_dir"))
            lbl = f"Scanned {len(classified) - f_cnt} files & {f_cnt} folders" if f_cnt else f"Scanned {len(classified)} loose files"
            STATE["job"].update(
                running=False,
                done=len(classified),
                total=len(classified),
                remaining=0,
                eta_sec=0.0,
                message=lbl,
                error=None,
                result={"kind": "scan", "count": len(classified)},
            )
    except Exception as e:
        STATE["job"].update(running=False, error=str(e), message="Scan failed")


def run_apply_job(dest_folder: str):
    def progress(done, total, b_done, b_total, cur, elapsed, eta):
        rem = max(0, total - done)
        _set_job_progress(
            done, total, b_done, b_total, cur, elapsed, eta,
            f"Moving files into folders ({done}/{total} · {rem} remaining)",
        )

    try:
        with LOCK:
            folder = STATE["folder"]
            items_snapshot = list(STATE["items"])
        manifest = apply_plan(folder, items_snapshot, HISTORY_DIR, dest_folder=dest_folder or None, progress_cb=progress)
        moved_ids = set(manifest.get("moved_ids", []))
        with LOCK:
            STATE["items"] = [it for it in STATE["items"] if it["id"] not in moved_ids and os.path.exists(it["path"])]
            STATE["raw_files"] = [it for it in STATE["raw_files"] if it["id"] not in moved_ids and os.path.exists(it["path"])]
            STATE["total_bytes"] = sum(int(i.get("size", 0)) for i in STATE["items"])
            # Refresh existing folders list in source
            try:
                STATE["existing_folders"] = sorted(
                    e.name for e in os.scandir(folder) if e.is_dir(follow_symlinks=False)
                )
            except OSError:
                pass
            save_state_cache()
            STATE["job"].update(
                running=False,
                remaining=0,
                eta_sec=0.0,
                current_file="",
                message=f"Moved {manifest['moved_count']} files in {manifest['elapsed_sec']}s (0 deleted)",
                error=None,
                result={
                    "kind": "apply",
                    "run_id": manifest["run_id"],
                    "moved_count": manifest["moved_count"],
                    "skipped_count": manifest["skipped_count"],
                    "error_count": manifest["error_count"],
                    "deleted_count": 0,
                    "elapsed_sec": manifest["elapsed_sec"],
                    "dest_folder": manifest["dest_folder"],
                    "errors": manifest["errors"][:10],
                },
            )
    except Exception as e:
        STATE["job"].update(running=False, error=str(e), message="Sorting failed")


def run_undo_job(run_id: str):
    def progress(done, total, b_done, b_total, cur, elapsed, eta):
        rem = max(0, total - done)
        _set_job_progress(
            done, total, b_done, b_total, cur, elapsed, eta,
            f"Restoring files ({done}/{total} · {rem} remaining)",
        )

    try:
        res = undo_run(run_id, HISTORY_DIR, progress_cb=progress)
        # Re-inspect source folder right after undo so UI reflects restored files immediately
        rules = load_rules()
        folder = res.get("root_folder") or STATE["folder"]
        if os.path.isdir(folder):
            inc = STATE["include_folders"]
            insp = inspect_folder(
                folder,
                rules.get("ignore_files", []),
                rules.get("ignore_extensions", []),
                include_folders=inc,
                protected_folders=protected_folder_names(rules),
            )
            classified = classify_files(insp["files"], rules)
            with LOCK:
                STATE["folder"] = insp["folder"]
                STATE["raw_files"] = insp["files"]
                STATE["items"] = classified
                STATE["existing_folders"] = insp["existing_folders"]
                STATE["total_bytes"] = insp["total_bytes"]
                STATE["scanned_at"] = time.time()
                save_state_cache()
        STATE["job"].update(
            running=False,
            remaining=0,
            eta_sec=0.0,
            current_file="",
            message=f"Restored {res['restored']} files back to original locations",
            error=None,
            result={"kind": "undo", **res},
        )
    except Exception as e:
        STATE["job"].update(running=False, error=str(e), message="Undo failed")


def run_ollama_job(model: str, only_low: bool):
    started = time.time()

    def progress(done, total):
        elapsed = time.time() - started
        eta = ((total - done) / (done / elapsed)) if done > 0 and elapsed > 0.05 else None
        _set_job_progress(done, total, 0, 0, "", elapsed, eta, f"Ollama ({model}) classifying {done}/{total}...")

    try:
        rules = load_rules()
        updated = classify_with_ollama(STATE["items"], rules, model=model, only_low=only_low, progress_cb=progress)
        with LOCK:
            save_state_cache()
        STATE["job"].update(running=False, remaining=0, eta_sec=0.0, message=f"Ollama refined {updated} files", error=None, result={"kind": "ollama", "updated": updated})
    except Exception as e:
        STATE["job"].update(running=False, error=str(e), message="Ollama failed")


class Handler(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=WEB, **kwargs)

    def log_message(self, *args):
        pass

    def end_headers(self):
        if self.path.startswith("/api/") or self.path.endswith((".js", ".css", ".html")) or self.path == "/":
            self.send_header("Cache-Control", "no-store")
        super().end_headers()

    def send_json(self, obj, code=200):
        data = json.dumps(obj, ensure_ascii=False).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        u = urllib.parse.urlparse(self.path)
        if u.path == "/api/state":
            rules = load_rules()
            return self.send_json({
                "folder": STATE["folder"],
                "dest_folder": STATE["dest_folder"] or STATE["folder"],
                "include_folders": STATE["include_folders"],
                "scanned_at": STATE["scanned_at"],
                "summary": build_summary(),
                "existing_folders": STATE["existing_folders"],
                "items": [compact_item(i) for i in STATE["items"]],
                "rules": rules,
                "history": list_history(HISTORY_DIR),
                "ollama": check_ollama(),
                "job": STATE["job"],
            })
        if u.path == "/api/job":
            return self.send_json({"job": STATE["job"], "scanned_at": STATE["scanned_at"]})
        if u.path == "/api/ollama":
            return self.send_json(check_ollama())
        if u.path == "/api/browse":
            qs = urllib.parse.parse_qs(u.query)
            req_path = (qs.get("path") or [THIS_PC])[0]
            show_hidden = (qs.get("hidden") or ["0"])[0] == "1"
            return self.send_json(browse_directory(req_path, show_hidden=show_hidden))
        if u.path == "/api/preview":
            qs = urllib.parse.parse_qs(u.query)
            fid = int((qs.get("id") or ["-1"])[0])
            rec = next((i for i in STATE["items"] if i["id"] == fid), None)
            if not rec or not os.path.isfile(rec["path"]):
                return self.send_error(404)
            ctype = mimetypes.guess_type(rec["path"])[0] or "application/octet-stream"
            if not ctype.startswith("image/"):
                return self.send_error(415)
            size = os.path.getsize(rec["path"])
            self.send_response(200)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(size))
            self.end_headers()
            with open(rec["path"], "rb") as f:
                self.wfile.write(f.read())
            return
        return super().do_GET()

    def do_POST(self):
        if self.headers.get("Origin") not in (None, f"http://127.0.0.1:{PORT}", f"http://localhost:{PORT}"):
            return self.send_json({"error": "forbidden"}, 403)
        length = int(self.headers.get("Content-Length", 0) or 0)
        body = json.loads(self.rfile.read(length) or b"{}")
        p = urllib.parse.urlparse(self.path).path

        try:
            if p == "/api/pick":
                return self.send_json({"path": pick_folder_dialog(body.get("prompt", "Choose folder"))})

            if p == "/api/mkdir":
                base = (body.get("path") or "").strip()
                name = (body.get("name") or "").strip()
                if not base or not os.path.isdir(base) or not name or any(c in name for c in '<>:"/\\|?*'):
                    raise ValueError("Enter a valid folder name.")
                new_path = os.path.join(base, name)
                os.makedirs(new_path, exist_ok=True)
                return self.send_json({"ok": True, "path": new_path})

            if p == "/api/scan":
                if STATE["job"]["running"]:
                    raise RuntimeError("A task is already running.")
                folder = (body.get("folder") or STATE["folder"] or "").strip().rstrip("/\\")
                if len(folder) == 2 and folder[1] == ":":
                    folder += "\\"
                if not folder or not os.path.isdir(os.path.expanduser(folder)):
                    raise ValueError("Folder does not exist.")
                inc = bool(body["include_folders"]) if "include_folders" in body else STATE["include_folders"]
                STATE["include_folders"] = inc
                STATE["job"] = {**_empty_job(), "running": True, "kind": "scan", "message": "Starting scan..."}
                threading.Thread(target=run_scan_job, args=(folder, inc), daemon=True).start()
                return self.send_json({"ok": True, "job": STATE["job"]})

            if p == "/api/override":
                raw_ids = body.get("ids") if "ids" in body else ([body["id"]] if "id" in body else [])
                ids = {int(x) for x in raw_ids}
                if not STATE["items"]:
                    raise ValueError("No active scan loaded — click Rescan first.")
                changed = 0
                with LOCK:
                    for it in STATE["items"]:
                        if it["id"] in ids:
                            if "category" in body and "subcategory" in body:
                                it["category"] = body["category"]
                                it["subcategory"] = body["subcategory"]
                                it["emoji"] = body.get("emoji", it.get("emoji", "📁"))
                                it["reason"] = "Manually assigned"
                                it["confidence"] = "high"
                                it["source"] = "manual"
                            if "enabled" in body:
                                it["enabled"] = bool(body["enabled"])
                            changed += 1
                    save_state_cache()
                return self.send_json({"ok": True, "changed": changed, "summary": build_summary()})

            if p == "/api/rules":
                cfg = body.get("rules")
                if not isinstance(cfg, dict) or not isinstance(cfg.get("rules"), list):
                    raise ValueError("Invalid rules payload.")
                save_rules(cfg)
                if STATE["raw_files"]:
                    with LOCK:
                        STATE["items"] = classify_files(STATE["raw_files"], cfg)
                        save_state_cache()
                return self.send_json({"ok": True, "summary": build_summary(), "items": [compact_item(i) for i in STATE["items"]]})

            if p == "/api/ollama/classify":
                if STATE["job"]["running"]:
                    raise RuntimeError("A task is already running.")
                ol = check_ollama()
                if not ol["available"] or not ol["models"]:
                    raise ValueError("Ollama is not running or has no models pulled.")
                model = body.get("model") or ol["models"][0]
                only_low = bool(body.get("only_low", True))
                STATE["job"] = {**_empty_job(), "running": True, "kind": "ollama", "message": f"Starting Ollama ({model})..."}
                threading.Thread(target=run_ollama_job, args=(model, only_low), daemon=True).start()
                return self.send_json({"ok": True, "job": STATE["job"]})

            if p == "/api/dest":
                dest = (body.get("dest_folder") or "").strip().rstrip("/\\")
                if len(dest) == 2 and dest[1] == ":":
                    dest += "\\"
                STATE["dest_folder"] = os.path.abspath(os.path.expanduser(dest)) if dest else ""
                save_state_cache()
                return self.send_json({"ok": True, "dest_folder": STATE["dest_folder"] or STATE["folder"]})

            if p == "/api/apply":
                if STATE["job"]["running"]:
                    raise RuntimeError("Wait for the current task to finish.")
                if not STATE["items"]:
                    raise ValueError("No files loaded — click Rescan first.")
                dest = (body.get("dest_folder") or STATE["dest_folder"] or STATE["folder"]).strip().rstrip("/\\")
                if len(dest) == 2 and dest[1] == ":":
                    dest += "\\"
                STATE["dest_folder"] = os.path.abspath(os.path.expanduser(dest)) if dest else ""
                save_state_cache()
                enabled_count = sum(1 for i in STATE["items"] if i.get("enabled", True))
                if enabled_count == 0:
                    raise ValueError("All files are skipped — include at least one file to sort.")
                STATE["job"] = {
                    **_empty_job(),
                    "running": True,
                    "kind": "apply",
                    "total": enabled_count,
                    "remaining": enabled_count,
                    "message": f"Preparing to move {enabled_count} files...",
                }
                threading.Thread(target=run_apply_job, args=(STATE["dest_folder"],), daemon=True).start()
                return self.send_json({"ok": True, "job": STATE["job"]})

            if p == "/api/undo":
                if STATE["job"]["running"]:
                    raise RuntimeError("Wait for the current task to finish.")
                run_id = body.get("run_id")
                if not run_id:
                    hist = [h for h in list_history(HISTORY_DIR) if not h["undone"]]
                    if not hist:
                        raise ValueError("No active sort run to undo.")
                    run_id = hist[0]["run_id"]
                STATE["job"] = {**_empty_job(), "running": True, "kind": "undo", "message": "Restoring files..."}
                threading.Thread(target=run_undo_job, args=(run_id,), daemon=True).start()
                return self.send_json({"ok": True, "job": STATE["job"]})

            if p == "/api/open":
                target = body.get("path") or STATE["folder"]
                reveal = bool(body.get("reveal", False))
                if not os.path.exists(target):
                    raise ValueError("File or folder no longer exists at that path.")
                open_in_explorer(target, reveal=reveal)
                return self.send_json({"ok": True})

            return self.send_json({"error": "not found"}, 404)
        except Exception as e:
            return self.send_json({"error": str(e)}, 400)


if __name__ == "__main__":
    os.makedirs(HISTORY_DIR, exist_ok=True)
    load_state_cache()
    print(f"SortDock running at http://127.0.0.1:{PORT}  (Ctrl+C to stop)", flush=True)
    ThreadingHTTPServer(("127.0.0.1", PORT), Handler).serve_forever()
