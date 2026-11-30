"""Create (or reset) the public read-only demo user for /fleet/. Run locally once; never ship the secret key.
Secret key: env SUPABASE_SERVICE_ROLE_KEY (or SUPABASE_SECRET_KEY), else the same var in proofs/secrets/supabase.env.
Usage: python Website_esw/tools/create_demo_user.py"""
import json, os, sys, urllib.request, urllib.error
EMAIL, PASSWORD = "demo@smartcity-demo.dev", "smartcity-demo-2026"   # must match fleet-viewer/dist/app.js DEMO
ENV = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "proofs", "secrets", "supabase.env")
env = {}
for l in open(ENV, encoding="utf-8"):
    l = l.strip()
    if l and not l.startswith("#") and "=" in l: k, v = l.split("=", 1); env[k] = v
url = env["SUPABASE_URL"].rstrip("/")
key = os.environ.get("SUPABASE_SERVICE_ROLE_KEY") or os.environ.get("SUPABASE_SECRET_KEY") or env.get("SUPABASE_SERVICE_ROLE_KEY") or env.get("SUPABASE_SECRET_KEY")
if not key: sys.exit("no secret key: set SUPABASE_SERVICE_ROLE_KEY (sb_secret_... or service_role JWT) in the environment")
H = {"apikey": key, "Authorization": "Bearer " + key, "Content-Type": "application/json"}
def call(m, p, body=None):
    r = urllib.request.Request(url + p, method=m, headers=H, data=json.dumps(body).encode() if body is not None else None)
    try: x = urllib.request.urlopen(r); return x.status, json.loads(x.read() or b"null")
    except urllib.error.HTTPError as e: return e.code, e.read().decode()[:300]
body = {"email": EMAIL, "password": PASSWORD, "email_confirm": True, "app_metadata": {"demo": True, "read_only": True}, "user_metadata": {"demo": True}}
s, r = call("POST", "/auth/v1/admin/users", body)
if s in (200, 201): print("created", r["id"]); sys.exit()
print("create:", s, r)
s, lst = call("GET", "/auth/v1/admin/users?per_page=1000")
u = [x for x in (lst or {}).get("users", []) if x.get("email") == EMAIL] if s == 200 else []
if not u: sys.exit("could not create or find the demo user")
s, r = call("PUT", "/auth/v1/admin/users/" + u[0]["id"], {k: body[k] for k in ("password", "email_confirm", "app_metadata", "user_metadata")})
print("reset" if s == 200 else "update failed", s, u[0]["id"])
