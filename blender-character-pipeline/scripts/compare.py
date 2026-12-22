"""Build a diagnostic board from already registered, display-ready stills."""
import argparse
from pathlib import Path

try:
    from PIL import Image, ImageChops, ImageDraw
except ImportError:
    raise SystemExit("Optional comparison needs Pillow. Otherwise compare the same views manually.")


def load(path, box, background):
    with Image.open(path) as raw:
        if getattr(raw, "n_frames", 1) != 1 or raw.getexif().get(274, 1) != 1:
            raise ValueError(f"{path}: supply one upright frame with orientation applied")
        if raw.mode not in {"L", "LA", "RGB", "RGBA", "P"}:
            raise ValueError(f"{path}: export a display-ready 8-bit image")
        width, height = raw.size
        if box:
            x, y, w, h = box
            if min(x, y) < 0 or min(w, h) <= 0 or x + w > width or y + h > height:
                raise ValueError(f"{path}: region outside image")
            region = raw.crop((x, y, x + w, y + h))
        else:
            region = raw
        rgba = region.convert("RGBA")
        flat = Image.new("RGB", region.size, (background,) * 3)
        flat.paste(rgba, mask=rgba.getchannel("A"))
        return raw.size, raw.info.get("icc_profile"), flat


def board(images):
    target, candidate, *previous = images
    w, h = target.size
    column = max(w, 144)
    title = 24
    row = h + title
    result = Image.new("RGB", (column * 4, row * (1 + len(previous))), "#202124")
    draw = ImageDraw.Draw(result)
    for i, left in enumerate([target] + previous):
        panels = (
            ("Before" if i else "Target", left),
            ("Candidate", candidate),
            ("50% overlay", Image.blend(left, candidate, 0.5)),
            ("Absolute RGB delta", ImageChops.difference(left, candidate)),
        )
        for j, (label, panel) in enumerate(panels):
            x = column * j + (column - w) // 2
            y = row * i
            draw.text((column * j + 6, y + 4), label, fill="white")
            result.paste(panel, (x, y + title))
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--target", required=True, type=Path)
    parser.add_argument("--candidate", required=True, type=Path)
    parser.add_argument("--before", type=Path, help="Optional accepted baseline")
    parser.add_argument("--region", nargs=4, type=int, metavar=("X", "Y", "WIDTH", "HEIGHT"))
    parser.add_argument("--background", type=int, default=128, help="Neutral gray 0..255")
    parser.add_argument("--out", required=True, type=Path)
    args = parser.parse_args()
    if not 0 <= args.background <= 255:
        parser.error("Choose --background between 0 and 255.")
    if args.out.suffix.lower() != ".png" or args.out.exists() or args.out.is_symlink():
        parser.error("Choose a new .png file.")
    paths = [args.target, args.candidate]
    if args.before:
        paths.append(args.before)
    try:
        frames = [load(p, args.region, args.background) for p in paths]
        if len({size for size, _, _ in frames}) != 1:
            parser.error("Canvas sizes differ. Check registration before comparing.")
        if len({icc for _, icc, _ in frames}) != 1:
            parser.error("ICC profiles differ. Export to the same display space.")
        result = board([frame for _, _, frame in frames])
        with args.out.open("xb") as stream:
            result.save(stream, format="PNG")
    except (OSError, ValueError, Image.DecompressionBombError) as exc:
        parser.error(str(exc))
    print("BOARD", args.out, "region", args.region or "full", "background", args.background)


if __name__ == "__main__":
    main()
