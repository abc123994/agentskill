"""Create a fresh character ledger. Never edit an existing directory."""
from pathlib import Path
import argparse, hashlib, json

def digest(path):
    h = hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(1048576), b""):
            h.update(block)
    return h.hexdigest()

def main():
    a = argparse.ArgumentParser(description=__doc__)
    a.add_argument("directory", type=Path)
    a.add_argument("--name", required=True)
    a.add_argument("--stop", required=True, choices=["V%02d"%i for i in range(1,13)])
    a.add_argument("--input", type=Path, action="append", default=[])
    a.add_argument("--profile",default="custom",help="body plan or hybrid label")
    a.add_argument("--motion",action="append",default=[],help="one requested movement per flag")
    x = a.parse_args()
    root = x.directory.expanduser()
    if not x.name.strip() or root.exists() or root.is_symlink():
        a.error("Provide a name and a NEW directory, not an existing project.")
    data = json.loads((Path(__file__).resolve().parents[1]/"assets/project.json").read_text(encoding="utf8"))
    for p in x.input:
        p = p.expanduser().resolve()
        if not p.is_file():
            a.error("Not a file: "+str(p))
        data["inputs"].append({"path":str(p), "sha256":digest(p)})
    data["character"] = x.name
    data["profile"].update(body_plan=x.profile,locomotion=x.motion)
    data["scope"]["stop_after"] = x.stop
    root.mkdir(parents=True, exist_ok=False)
    for folder in ("stages","audit","renders","delivery"):
        (root/folder).mkdir()
    with (root/"project.json").open("x",encoding="utf8") as f:
        json.dump(data,f,ensure_ascii=False,indent=2)
    print(root/"project.json")

if __name__ == "__main__":
    main()
