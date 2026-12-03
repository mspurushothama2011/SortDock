"""Safe file move engine with collision avoidance, real-time progress/ETA, and one-click Undo.
SAFETY GUARANTEE: Never deletes any user file. Only creates destination folders and moves files.
"""
import datetime
import glob
import json
import os
import shutil
import time


def sanitize_segment(seg: str) -> str:
    clean = seg.strip()
    for ch in '<>:"/\\|?*':
        clean = clean.replace(ch, "-")
    return clean.strip(". ") or "Other"


def unique_dest_path(target_dir: str, filename: str) -> str:
    candidate = os.path.join(target_dir, filename)
    if not os.path.exists(candidate):
        return candidate
    base, ext = os.path.splitext(filename)
    n = 2
    while True:
        candidate = os.path.join(target_dir, f"{base} ({n}){ext}")
        if not os.path.exists(candidate):
            return candidate
        n += 1


def _estimate_eta(done: int, total: int, bytes_done: int, bytes_total: int, elapsed: float, cross_drive: bool) -> float | None:
    if done <= 0 or done >= total or elapsed <= 0.02:
        return 0.0 if done >= total else None
    if cross_drive and bytes_done > 0 and bytes_total > bytes_done:
        return (bytes_total - bytes_done) / (bytes_done / elapsed)
    return (total - done) / (done / elapsed)


def apply_plan(
    root_folder: str,
    items: list[dict],
    history_dir: str,
    dest_folder: str | None = None,
    progress_cb=None,
) -> dict:
    root_folder = os.path.abspath(root_folder)
    dest_root = os.path.abspath(os.path.expanduser(dest_folder)) if dest_folder else root_folder
    os.makedirs(history_dir, exist_ok=True)
    run_id = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")

    active = [it for it in items if it.get("enabled", True)]
    skipped = [{"name": it["name"], "reason": "skipped by user"} for it in items if not it.get("enabled", True)]
    total = len(active)
    bytes_total = sum(int(it.get("size", 0)) for it in active)
    cross_drive = os.path.splitdrive(root_folder)[0].lower() != os.path.splitdrive(dest_root)[0].lower()

    moves = []
    created_dirs = []
    errors = []
    moved_ids = set()

    started = time.time()
    done = 0
    bytes_done = 0

    if progress_cb:
        progress_cb(0, total, 0, bytes_total, "", 0.0, None)

    if not os.path.isdir(dest_root):
        os.makedirs(dest_root, exist_ok=True)
        created_dirs.append(dest_root)

    for it in active:
        src = it["path"]
        fsize = int(it.get("size", 0))
        elapsed = time.time() - started
        if progress_cb:
            eta = _estimate_eta(done, total, bytes_done, bytes_total, elapsed, cross_drive)
            progress_cb(done, total, bytes_done, bytes_total, it["name"], elapsed, eta)

        is_dir = bool(it.get("is_dir"))
        exists = os.path.isdir(src) if is_dir else os.path.isfile(src)
        if not exists:
            skipped.append({"name": it["name"], "reason": "item no longer exists"})
            done += 1
            bytes_done += fsize
            continue

        cat = sanitize_segment(it["category"])
        sub = sanitize_segment(it["subcategory"])
        cat_dir = os.path.join(dest_root, cat)
        dest_dir = os.path.join(dest_root, cat, sub)

        # Safety guard: never move a folder inside itself
        if is_dir:
            abs_src = os.path.abspath(src)
            abs_dest = os.path.abspath(dest_dir)
            if abs_dest == abs_src or abs_dest.startswith(abs_src + os.sep):
                skipped.append({"name": it["name"], "reason": "cannot move folder into itself"})
                done += 1
                bytes_done += fsize
                continue

        for d in (cat_dir, dest_dir):
            if not os.path.isdir(d):
                os.makedirs(d, exist_ok=True)
                created_dirs.append(d)

        dest_path = unique_dest_path(dest_dir, it["name"])
        if os.path.abspath(src) == os.path.abspath(dest_path):
            skipped.append({"name": it["name"], "reason": "already in destination"})
            done += 1
            bytes_done += fsize
            continue

        try:
            shutil.move(src, dest_path)
            moves.append({
                "from": src,
                "to": dest_path,
                "category": it["category"],
                "subcategory": it["subcategory"],
                "size": fsize,
                "is_dir": is_dir,
            })
            moved_ids.add(it["id"])
        except Exception as e:
            errors.append({"name": it["name"], "error": str(e)[:180]})

        done += 1
        bytes_done += fsize

    total_elapsed = round(time.time() - started, 2)
    if progress_cb:
        progress_cb(total, total, bytes_total, bytes_total, "", total_elapsed, 0.0)

    manifest = {
        "run_id": run_id,
        "timestamp": datetime.datetime.now().isoformat(timespec="seconds"),
        "root_folder": root_folder,
        "dest_folder": dest_root,
        "moved_count": len(moves),
        "skipped_count": len(skipped),
        "error_count": len(errors),
        "deleted_count": 0,
        "elapsed_sec": total_elapsed,
        "undone": False,
        "created_dirs": list(dict.fromkeys(created_dirs)),
        "moves": moves,
        "errors": errors,
        "moved_ids": sorted(moved_ids),
    }

    if moves:
        path = os.path.join(history_dir, f"run_{run_id}.json")
        tmp = path + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(manifest, f, indent=2, ensure_ascii=False)
        os.replace(tmp, path)

    return manifest


def list_history(history_dir: str) -> list[dict]:
    if not os.path.isdir(history_dir):
        return []
    runs = []
    for p in sorted(glob.glob(os.path.join(history_dir, "run_*.json")), reverse=True):
        try:
            with open(p, encoding="utf-8") as f:
                m = json.load(f)
            runs.append({
                "run_id": m["run_id"],
                "timestamp": m["timestamp"],
                "root_folder": m["root_folder"],
                "dest_folder": m.get("dest_folder") or m["root_folder"],
                "moved_count": m["moved_count"],
                "elapsed_sec": m.get("elapsed_sec", 0),
                "undone": bool(m.get("undone")),
            })
        except Exception:
            continue
    return runs


def undo_run(run_id: str, history_dir: str, progress_cb=None) -> dict:
    path = os.path.join(history_dir, f"run_{run_id}.json")
    if not os.path.isfile(path):
        raise ValueError(f"Run {run_id} not found.")
    with open(path, encoding="utf-8") as f:
        manifest = json.load(f)
    if manifest.get("undone"):
        raise ValueError("This run was already undone.")

    moves = list(reversed(manifest.get("moves", [])))
    total = len(moves)
    bytes_total = sum(int(m.get("size", 0)) for m in moves)
    cross_drive = os.path.splitdrive(manifest.get("root_folder", ""))[0].lower() != os.path.splitdrive(manifest.get("dest_folder", ""))[0].lower()

    restored = 0
    errors = []
    started = time.time()
    bytes_done = 0

    if progress_cb:
        progress_cb(0, total, 0, bytes_total, "", 0.0, None)

    for idx, mv in enumerate(moves):
        src, orig = mv["to"], mv["from"]
        fname = os.path.basename(src)
        fsize = int(mv.get("size", 0))
        elapsed = time.time() - started
        if progress_cb:
            eta = _estimate_eta(idx, total, bytes_done, bytes_total, elapsed, cross_drive)
            progress_cb(idx, total, bytes_done, bytes_total, fname, elapsed, eta)

        if not os.path.exists(src):
            errors.append({"file": fname, "error": "file missing from sorted folder"})
            bytes_done += fsize
            continue
        target = orig if not os.path.exists(orig) else unique_dest_path(os.path.dirname(orig), os.path.basename(orig))
        try:
            os.makedirs(os.path.dirname(target), exist_ok=True)
            shutil.move(src, target)
            restored += 1
        except Exception as e:
            errors.append({"file": fname, "error": str(e)[:180]})
        bytes_done += fsize

    # Remove ONLY empty directories that apply_plan created (never deletes files)
    dirs = sorted(manifest.get("created_dirs", []), key=lambda d: len(d), reverse=True)
    for d in dirs:
        try:
            if os.path.isdir(d) and not os.listdir(d):
                os.rmdir(d)
        except OSError:
            pass

    total_elapsed = round(time.time() - started, 2)
    if progress_cb:
        progress_cb(total, total, bytes_total, bytes_total, "", total_elapsed, 0.0)

    manifest["undone"] = True
    manifest["undone_at"] = datetime.datetime.now().isoformat(timespec="seconds")
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(manifest, f, indent=2, ensure_ascii=False)
    os.replace(tmp, path)

    return {
        "run_id": run_id,
        "restored": restored,
        "errors": errors,
        "elapsed_sec": total_elapsed,
        "root_folder": manifest["root_folder"],
    }
