"""Socle commun : identifiants PISTE, jeton OAuth, appels HTTP. Bibliothèque standard seule."""
import gzip
import json
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

CONFIG = os.path.expanduser("~/.config/droit-fr/env")
CACHE_DIR = os.path.expanduser("~/.cache/droit-fr")

HOSTS = {
    False: ("https://oauth.piste.gouv.fr/api/oauth/token", "https://api.piste.gouv.fr"),
    True: ("https://sandbox-oauth.piste.gouv.fr/api/oauth/token", "https://sandbox-api.piste.gouv.fr"),
}


def die(msg, code=1):
    print(f"ERREUR : {msg}", file=sys.stderr)
    sys.exit(code)


def _load_config():
    values = {}
    if os.path.exists(CONFIG):
        with open(CONFIG, encoding="utf-8") as fh:
            for line in fh:
                line = line.strip()
                if line and not line.startswith("#") and "=" in line:
                    key, val = line.split("=", 1)
                    values[key.strip()] = val.strip().strip("'\"")
    return values


def credentials(sandbox=False):
    cfg = _load_config()
    prefix = "PISTE_SANDBOX_" if sandbox else "PISTE_"
    cid = os.environ.get(prefix + "CLIENT_ID") or cfg.get(prefix + "CLIENT_ID")
    secret = os.environ.get(prefix + "CLIENT_SECRET") or cfg.get(prefix + "CLIENT_SECRET")
    if not cid or not secret:
        die(
            f"identifiants PISTE absents ({prefix}CLIENT_ID / {prefix}CLIENT_SECRET).\n"
            f"  1. Créer un compte gratuit sur https://piste.gouv.fr\n"
            f"  2. Créer une application et y souscrire les API Légifrance et JUDILIBRE (accepter les CGU)\n"
            f"  3. Placer les identifiants OAuth dans {CONFIG} (chmod 600) :\n"
            f"       {prefix}CLIENT_ID=...\n       {prefix}CLIENT_SECRET=...",
            code=2,
        )
    return cid, secret


def _read(resp):
    """Lit le corps ; data.economie.gouv.fr répond en gzip même sans Accept-Encoding."""
    data = resp.read()
    if (resp.headers.get("Content-Encoding") or "").lower() == "gzip" and data:
        data = gzip.decompress(data)
    return data.decode("utf-8", "replace")


def http(method, url, headers=None, body=None, form=None, timeout=60):
    data = None
    headers = dict(headers or {})
    headers.setdefault("Accept", "application/json")
    headers.setdefault("User-Agent", "droit-fr/1.1 (skill Claude Code ; python-urllib)")
    if form is not None:
        data = urllib.parse.urlencode(form).encode()
        headers["Content-Type"] = "application/x-www-form-urlencoded"
    elif body is not None:
        data = json.dumps(body).encode()
        headers["Content-Type"] = "application/json"
    req = urllib.request.Request(url, data=data, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return resp.status, _read(resp)
    except urllib.error.HTTPError as exc:
        return exc.code, _read(exc)
    except urllib.error.URLError as exc:
        die(f"réseau injoignable pour {urllib.parse.urlsplit(url).netloc} : {exc.reason}")


def token(sandbox=False):
    cache = os.path.join(CACHE_DIR, "token-sandbox.json" if sandbox else "token.json")
    try:
        with open(cache, encoding="utf-8") as fh:
            cached = json.load(fh)
        if cached["expires_at"] > time.time() + 60:
            return cached["access_token"]
    except (OSError, ValueError, KeyError):
        pass
    cid, secret = credentials(sandbox)
    status, raw = http("POST", HOSTS[sandbox][0], form={
        "grant_type": "client_credentials", "client_id": cid,
        "client_secret": secret, "scope": "openid"})
    if status != 200:
        die(f"jeton OAuth refusé (HTTP {status}). Vérifier les identifiants et l'environnement "
            f"({'bac à sable' if sandbox else 'production'}). Réponse : {raw[:300]}")
    tok = json.loads(raw)
    os.makedirs(CACHE_DIR, mode=0o700, exist_ok=True)
    fd = os.open(cache, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "w", encoding="utf-8") as fh:
        json.dump({"access_token": tok["access_token"],
                   "expires_at": time.time() + int(tok.get("expires_in", 3600))}, fh)
    return tok["access_token"]


HINTS = {
    401: "jeton ou identifiants invalides (production / bac à sable confondus ?)",
    403: "l'application PISTE n'a pas souscrit cette API, ou CGU non validées",
    404: "ressource introuvable (identifiant ou chemin erroné)",
    429: "quota atteint : attendre avant de relancer",
}


def api(method, path, sandbox=False, body=None, params=None):
    """Appel authentifié. `path` commence par /dila/... ou /cassation/..."""
    url = HOSTS[sandbox][1] + path
    if params:
        url += "?" + urllib.parse.urlencode({k: v for k, v in params.items() if v is not None}, doseq=True)
    status, raw = http(method, url, headers={"Authorization": "Bearer " + token(sandbox)}, body=body)
    if status >= 400:
        die(f"HTTP {status} sur {path} — {HINTS.get(status, 'voir la réponse')}. Réponse : {raw[:400]}")
    try:
        return json.loads(raw) if raw.strip() else {}
    except ValueError:
        return {"_texte": raw}


def parse_json(raw, status, url):
    """Décode du JSON ; sinon s'arrête en montrant ce que le serveur a réellement renvoyé."""
    try:
        return json.loads(raw)
    except ValueError:
        apercu = " ".join(raw[:400].split()) or "(corps vide)"
        die(f"réponse non JSON (HTTP {status}, {len(raw)} car.) de {url}\n  Début de la réponse : {apercu}")


def dump(obj):
    print(json.dumps(obj, ensure_ascii=False, indent=2))
