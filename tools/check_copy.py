"""Make sure the presenting computer really has the files you think it has (a copy can silently fail).

    python tools/check_copy.py  SOURCE_FOLDER  OTHER_FOLDER         # compares every file under show/, talk/, native/*.py
    python tools/check_copy.py  --manifest > manifest.txt            # hashes of this kit, to compare on another computer
    python tools/check_copy.py  --verify manifest.txt                # on the presenting computer
"""
import hashlib, os, sys

KIT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PARTS = ("show", "talk", "native", "setup.bat", "setup.sh")
SKIP = (".venv", "models", "__pycache__", "thumbs", "import")


def files(root):
    for part in PARTS:
        p = os.path.join(root, part)
        if os.path.isfile(p): yield part; continue
        for d, dirs, fs in os.walk(p):
            dirs[:] = [x for x in dirs if x not in SKIP]
            for f in fs:
                if f.endswith((".bak", ".part")) or f in ("machine.json", "notes.json"): continue
                yield os.path.relpath(os.path.join(d, f), root).replace("\\", "/")


def h(path):
    m = hashlib.sha256()
    with open(path, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""): m.update(b)
    return m.hexdigest()[:16]


def main():
    a = sys.argv[1:]
    if a[:1] == ["--manifest"]:
        for f in sorted(files(KIT)): print(f"{h(os.path.join(KIT, f))}  {f}")
        return
    if a[:1] == ["--verify"]:
        want = dict(reversed(l.rstrip("\n").split("  ", 1)) for l in open(a[1], encoding="utf-8") if l.strip())
        bad = [f for f, x in want.items() if not os.path.isfile(os.path.join(KIT, f)) or h(os.path.join(KIT, f)) != x]
    elif len(a) == 2:
        src, dst = a; want = {f: h(os.path.join(src, f)) for f in files(src)}
        bad = [f for f, x in want.items() if not os.path.isfile(os.path.join(dst, f)) or h(os.path.join(dst, f)) != x]
    else:
        print(__doc__); return
    for f in bad: print("DIFFERENT or MISSING  " + f)
    print(f"{len(want) - len(bad)} of {len(want)} files match" + ("" if bad else " - all good"))
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
