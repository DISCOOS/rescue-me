"""Check dependency and browser policy for the synthetic HTTPS test site."""
import http.client
import json
from pathlib import Path
import re
import sys

root = Path(__file__).resolve().parents[2] / "src"
lock = json.loads((root / "composer.lock").read_text())
packages = {item["name"]: item["version"] for item in lock["packages"]}
failures = []

def check(label, ok):
    print("PASS" if ok else "HOLD", label)
    if not ok:
        failures.append(label)

for name in ("rescueme.phar", "installer"):
    path = root / name
    check(f"Retired download absent from web root ({name})", not (path.exists() or path.is_symlink()))

check("Reviewed Composer runtime dependency set", packages == {"psr/log": "1.1.4"})
check("No legacy jQuery 1.x files in release source", not any(
    re.search(rb"jQuery (?:JavaScript Library )?v?1[.]\d+[.]\d+", path.read_bytes()[:500])
    for path in root.rglob("jquery*.js")
))
if sys.argv[1:] == ["--test-https"]:
    for path in ("/", "/admin/logon"):
        conn = http.client.HTTPSConnection("test.rescueme.io", timeout=15)
        try:
            conn.request("GET", path)
            response = conn.getresponse()
            check(path + " status", response.status == 200)
            cookies = [v for v in response.headers.get_all("Set-Cookie", [])
                       if v.lower().startswith("phpsessid=")]
            check(path + " fresh session", bool(cookies))
            for value in cookies:
                attrs = {x.strip().lower() for x in value.split(";")[1:]}
                for flag in ("secure", "httponly"):
                    check(path + " " + flag, flag in attrs)
                check(path + " SameSite", bool(attrs & {"samesite=lax", "samesite=strict"}))
            expected = {
                "Strict-Transport-Security": "max-age=300",
                "Referrer-Policy": "strict-origin-when-cross-origin",
                "X-Content-Type-Options": "nosniff",
            }
            for name, value in expected.items():
                check(path + " " + name, response.headers.get_all(name) == [value])
        finally:
            conn.close()
elif sys.argv[1:]:
    sys.exit("Usage: python3 tests/lab/release-policy.py [--test-https]")
sys.exit(2 if failures else 0)
