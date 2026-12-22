"""Compare documented Blender trials and save or verify local recovery points."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import tempfile


def unique(pairs):
    data = {}
    for key, value in pairs:
        if key in data:
            raise ValueError(f"Duplicate key: {key}")
        data[key] = value
    return data


def read(path):
    with path.open(encoding="utf-8-sig") as stream:
        return json.load(stream, object_pairs_hook=unique)


def encode(data):
    return json.dumps(data, ensure_ascii=False, sort_keys=True, allow_nan=False,
                      indent=2).encode("utf-8") + b"\n"


def need(condition, message):
    if not condition:
        raise ValueError(message)


def text(value):
    return isinstance(value, str) and bool(value.strip())


def strings(value, name, *, empty=False):
    need(isinstance(value, list) and (empty or value)
         and all(text(x) for x in value) and len(set(value)) == len(value),
         f"{name} must be a list of distinct nonblank strings")
    return value


def compare(trial):
    """Order eligible candidates by the declared criteria, best tier first."""
    need(isinstance(trial, dict) and text(trial.get("question"))
         and text(trial.get("conditions")), "Describe the trial question and shared conditions")
    required = strings(trial.get("required"), "required")
    order = trial.get("priorities", [])
    need(isinstance(order, list), "priorities must be an ordered list")
    scales = {}
    for item in order:
        need(isinstance(item, list) and len(item) == 2 and text(item[0])
             and item[0] not in scales and item[0] not in required,
             "Each priority is [unique name, best-to-worst tiers]")
        scales[item[0]] = strings(item[1], item[0])
    candidates = trial.get("candidates")
    need(isinstance(candidates, list) and len(candidates) >= 2,
         "Compare at least two candidates, or omit trial for a direct change")
    ranks, excluded, pending, paths, ids = {}, {}, {}, [], set()
    for row in candidates:
        need(isinstance(row, dict), "Invalid candidate")
        key = row.get("id")
        need(text(key) and key not in ids, "Use distinct candidate IDs")
        ids.add(key)
        need(all(text(row.get(k)) for k in ("file", "method", "findings")),
             f"{key}: record file, method and findings")
        paths.append(row["file"])
        evidence = strings(row.get("evidence", []), "evidence", empty=True)
        paths.extend(evidence)
        checks, ratings = row.get("checks", {}), row.get("ratings", {})
        need(isinstance(checks, dict) and set(checks) <= set(required)
             and all(v in ("pass", "fail", "unknown") for v in checks.values()),
             f"{key}: checks must match required and use pass/fail/unknown")
        need(isinstance(ratings, dict) and all(k in scales and v in scales[k]
             for k, v in ratings.items()), f"{key}: invalid rating or priority")
        failed = [k for k in required if checks.get(k) == "fail"]
        missing = [k for k in required if checks.get(k, "unknown") == "unknown"]
        missing.extend(k for k in scales if k not in ratings)
        if not evidence:
            missing.append("evidence")
        if failed:
            excluded[key] = failed
        elif missing:
            pending[key] = missing
        else:
            ranks[key] = tuple(tiers.index(ratings[k]) for k, tiers in scales.items())
    incumbent = trial.get("incumbent")
    need(incumbent is None or incumbent in ids, "incumbent must be a candidate ID")
    ranked = sorted(ranks, key=lambda k: (ranks[k], k != incumbent))
    best = [k for k in ranked if ranks[k] == ranks[ranked[0]]]
    return {"recommendation": ranked[0] if ranked else None, "equal_best": best,
            "eligible": ranked, "excluded": excluded, "pending": pending}, paths


def fingerprint(path):
    need(path.is_file(), f"Expected a regular file: {path}")
    h = hashlib.sha256()
    with path.open("rb") as stream:
        before = os.fstat(stream.fileno())
        need(before.st_size > 0, f"Empty file: {path}")
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            h.update(block)
        after = path.stat()
    need(os.path.samestat(before, after) and before.st_size == after.st_size
         and before.st_mtime_ns == after.st_mtime_ns, f"Changed while reading: {path}")
    return h.hexdigest()


def snapshot(root, step):
    need(isinstance(step, dict) and all(text(step.get(k)) for k in ("task", "done", "next")),
         "Record task, done and next")
    state = step.get("status", "working")
    need(state in ("working", "blocked", "delivered"), "Invalid status")
    remaining = strings(step.get("remaining"), "remaining", empty=True)
    paths = list(strings(step.get("watch"), "watch", empty=True))
    if (root / "project.json").is_file():
        paths.append("project.json")
    current = step.get("current")
    if current is not None:
        need(text(current), "current must be a versioned path or null")
        paths.append(current)
    result = None
    if "trial" in step:
        result, files = compare(step["trial"])
        paths.extend(files)
    if state == "delivered":
        need(current and not remaining and step["watch"] and not result,
             "Record delivery separately with the final file, evidence and no open requirements")
    else:
        need(remaining, "List the remaining work")
    return {"format": 1, "step": step, "comparison": result,
            "files": {p: fingerprint(root / p) for p in dict.fromkeys(paths)}}


def history(folder):
    return sorted((p for p in folder.glob("*.json") if p.stem.isdigit()),
                  key=lambda p: int(p.stem), reverse=True)


def save(folder, data):
    folder.mkdir(parents=True, exist_ok=True)
    logs = history(folder)
    number = (int(logs[0].stem) + 1) if logs else 1
    dest = folder / f"{number:08d}.json"
    wrapper = {"record": data, "sha256": hashlib.sha256(encode(data)).hexdigest()}
    with tempfile.NamedTemporaryFile(dir=folder, delete=False) as stream:
        tmp = Path(stream.name)
        stream.write(encode(wrapper))
        stream.flush()
        os.fsync(stream.fileno())
    try:
        # Publish a complete file without replacing another writer's checkpoint.
        if os.name == "nt":
            tmp.rename(dest)
        else:
            os.link(tmp, dest)
    finally:
        tmp.unlink(missing_ok=True)
    return dest


def resume(root, folder):
    logs = history(folder)
    if not logs:
        return {"status": "no_checkpoint"}
    issues, inspected = [], {}
    unverified = None
    for log in logs:
        try:
            wrapper = read(log)
            data = wrapper["record"]
            need(hashlib.sha256(encode(data)).hexdigest() == wrapper["sha256"]
                 and data["format"] == 1, "Damaged or unsupported checkpoint")
            need(isinstance(data["files"], dict) and isinstance(data["step"], dict)
                 and "comparison" in data, "Invalid checkpoint structure")
        except (OSError, ValueError, KeyError, TypeError) as exc:
            issues.append({"checkpoint": log.name, "error": str(exc)})
            continue
        # Verify every watched file, even when another one already differs.
        # Unchanged shared files are read just once during this invocation.
        changes = {}
        for name, digest in data["files"].items():
            if name not in inspected:
                try:
                    inspected[name] = (fingerprint(root / name), None)
                except (OSError, ValueError) as exc:
                    inspected[name] = (None, str(exc))
            actual, error = inspected[name]
            if error or actual != digest:
                changes[name] = error or "content changed"
        if changes:
            issues.append({"checkpoint": log.name, "changes": changes})
            if unverified is None:
                unverified = {"checkpoint": log.name, "current": data["step"].get("current"),
                              "watch": list(data["files"])}
            continue
        return {"status": "review" if issues else "verified", "issues": issues,
                "latest_unverified": unverified, "checkpoint": log.name, "step": data["step"],
                "comparison": None if issues else data["comparison"]}
    return {"status": "review", "issues": issues, "latest_unverified": unverified,
            "checkpoint": None}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("preview", "save", "resume"))
    parser.add_argument("root", type=Path, help="Existing project folder")
    parser.add_argument("step", nargs="?", type=Path, help="Step JSON relative to root")
    args = parser.parse_args()
    root = args.root.resolve()
    folder = root / "audit" / "checkpoints"
    try:
        need(root.is_dir() and folder.resolve().is_relative_to(root),
             "Use an existing project and a local audit directory")
        if args.action == "resume":
            need(args.step is None, "resume takes only the project folder")
            output = resume(root, folder)
        else:
            need(args.step is not None, "Supply a step JSON file")
            data = snapshot(root, read(root / args.step))
            output = {"comparison": data["comparison"], "files": data["files"]}
            if args.action == "save":
                output["checkpoint"] = save(folder, data).name
        print(json.dumps(output, ensure_ascii=False, indent=2))
        if output.get("status") == "review":
            raise SystemExit(2)
    except (OSError, ValueError, TypeError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
