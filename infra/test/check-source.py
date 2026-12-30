import hashlib, pathlib, re, sys
root = pathlib.Path.cwd().resolve()
count = errors = 0
for line in sys.stdin:
    digest, name = line.rstrip("\n").split("  ", 1)
    p = root / name
    if not re.fullmatch("[a-f0-9]{64}", digest) or not p.is_relative_to(root) or p.resolve() != p:
        sys.exit("unsafe manifest")
    if not p.is_file():
        print("missing", name)
    elif hashlib.sha256(p.read_bytes()).hexdigest() != digest:
        print("changed", name)
    else:
        count += 1
        continue
    errors += 1
print("matched", count, "differences", errors)
sys.exit(1 if errors or not count else 0)

