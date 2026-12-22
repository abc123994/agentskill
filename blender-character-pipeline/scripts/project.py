"""Create a new task-based character project. Never modify an existing project."""
import argparse
import hashlib
import json
from pathlib import Path


def nonempty(value):
    value = value.strip()
    if not value:
        raise argparse.ArgumentTypeError("Expected non-empty text.")
    return value


def digest(path):
    with path.open("rb") as stream:
        h = hashlib.sha256()
        for chunk in iter(lambda: stream.read(1048576), b""):
            h.update(chunk)
    return h.hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    parser.add_argument("--name", required=True, type=nonempty)
    parser.add_argument("--goal", type=nonempty, help="Requested result in the user's words")
    parser.add_argument("--stop", type=nonempty, help="Optional stopping point, including legacy Vxx")
    parser.add_argument("--profile", type=nonempty, help="Optional description of this character")
    parser.add_argument("--input", type=Path, action="append", default=[])
    for flag in ("motion", "protect", "allow", "deliver"):
        parser.add_argument("--" + flag, type=nonempty, action="append", default=[])
    args = parser.parse_args()
    if not (args.goal or args.stop):
        parser.error("Supply --goal or a specific --stop.")
    root = args.directory.expanduser()
    if root.exists() or root.is_symlink():
        parser.error("Choose a new directory. Existing projects are never overwritten.")

    template = Path(__file__).resolve().parents[1] / "assets" / "project.json"
    data = json.loads(template.read_text(encoding="utf-8"))
    data["character"] = args.name
    data["scope"].update(target=args.goal or "", stop_after=args.stop or "",
                         deliverables=args.deliver)
    data["profile"].update(body_plan=args.profile or "", locomotion=args.motion)
    data["protected"] = args.protect
    data["allowed_changes"] = args.allow
    for supplied in args.input:
        path = supplied.expanduser().resolve()
        if not path.is_file():
            parser.error(f"Not a file: {path}")
        data["inputs"].append({"path": str(path), "sha256": digest(path)})

    root.mkdir(parents=True, exist_ok=False)
    for folder in ("work", "audit", "renders", "delivery"):
        (root / folder).mkdir()
    with (root / "project.json").open("x", encoding="utf-8") as stream:
        json.dump(data, stream, ensure_ascii=False, indent=2)
        stream.write("\n")
    print(root / "project.json")


if __name__ == "__main__":
    main()
