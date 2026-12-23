#!/usr/bin/env python3
"""Légifrance via l'API PISTE : articles de code, recherche, consultation par identifiant."""
import argparse
import datetime as dt
import html
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import piste  # noqa: E402

BASE = "/dila/legifrance/lf-engine-app"
SITE = "https://www.legifrance.gouv.fr"


def ms(date_str):
    d = dt.date.fromisoformat(date_str) if date_str else dt.date.today()
    return int(dt.datetime(d.year, d.month, d.day, tzinfo=dt.timezone.utc).timestamp() * 1000)


def fmt_date(value):
    if isinstance(value, (int, float)):
        if value > 32000000000000:  # date « sans fin » de Légifrance
            return "—"
        return dt.datetime.fromtimestamp(value / 1000, dt.timezone.utc).date().isoformat()
    return str(value) if value else "—"


def clean(text):
    text = re.sub(r"<br\s*/?>|</p>|</div>|</li>", "\n", text or "", flags=re.I)
    text = html.unescape(re.sub(r"<[^>]+>", "", text))
    return re.sub(r"\n{3,}", "\n\n", text).strip()


def call(args, path, body=None, method="POST"):
    return piste.api(method, BASE + path, sandbox=args.sandbox, body=body)


def search_body(fond, champ, valeur, exact, filtres, page_size, pagination="DEFAUT"):
    return {
        "fond": fond,
        "recherche": {
            "champs": [{
                "typeChamp": champ, "operateur": "ET",
                "criteres": [{"typeRecherche": "EXACTE" if exact else "UN_DES_MOTS" if exact is None else "TOUS_LES_MOTS_DANS_UN_CHAMP",
                              "valeur": valeur, "operateur": "ET"}],
            }],
            "filtres": filtres, "pageNumber": 1, "pageSize": page_size,
            "operateur": "ET", "sort": "PERTINENCE", "typePagination": pagination,
        },
    }


def walk_ids(node, prefix, found):
    """Collecte (id, objet) pour tout dict dont l'id commence par `prefix`."""
    if isinstance(node, dict):
        ident = node.get("id")
        if isinstance(ident, str) and ident.startswith(prefix):
            found.append(node)
        for value in node.values():
            walk_ids(value, prefix, found)
    elif isinstance(node, list):
        for value in node:
            walk_ids(value, prefix, found)


def show_article(data):
    art = data.get("article") or data
    ident = art.get("id", "?")
    print(f"Article {art.get('num', '?')} — état : {art.get('etat', '?')}")
    print(f"Version du {fmt_date(art.get('dateDebut'))} au {fmt_date(art.get('dateFin'))}")
    titre = (art.get("context") or {}).get("titreTxt") or art.get("textTitles")
    if isinstance(titre, list) and titre:
        print("Texte :", titre[0].get("titre", ""))
    print(f"Lien : {SITE}/codes/article_lc/{ident}\n")
    print(art.get("texte") or clean(art.get("texteHtml", "")) or "(texte vide — relancer avec --json)")
    if art.get("nota"):
        print("\nNOTA :", clean(art["nota"]))


def cmd_ping(args):
    out = piste.api("GET", BASE + "/search/ping", sandbox=args.sandbox)
    print("Accès Légifrance opérationnel :", out.get("_texte", out))


def cmd_article(args):
    num = re.sub(r"^([A-Za-z*]+)\.?\s+(?=\d)", r"\1", args.numero.strip())
    filtres = [{"facette": "NOM_CODE", "valeurs": [args.code]},
               {"facette": "DATE_VERSION", "singleDate": ms(args.date)}]
    res = call(args, "/search", search_body("CODE_DATE", "NUM_ARTICLE", num, True, filtres, 10, "ARTICLE"))
    found = []
    walk_ids(res, "LEGIARTI", found)
    if not found:
        piste.die(f"aucun article « {num} » dans « {args.code} » à la date demandée. "
                  "Vérifier l'intitulé exact du code, ou essayer `search`.", code=3)
    norm = lambda s: re.sub(r"[\s.]", "", str(s or "")).lower()
    found.sort(key=lambda e: (norm(e.get("num")) != norm(num), e.get("legalStatus") != "VIGUEUR"))
    data = call(args, "/consult/getArticle", {"id": found[0]["id"]})
    piste.dump(data) if args.json else show_article(data)


def cmd_search(args):
    filtres = []
    if args.code:
        filtres.append({"facette": "NOM_CODE", "valeurs": [args.code]})
    if args.fond in ("CODE_DATE", "LODA_DATE"):
        filtres.append({"facette": "DATE_VERSION", "singleDate": ms(args.date)})
    exact = True if args.exact else False
    res = call(args, "/search", search_body(args.fond, args.champ, args.requete, exact, filtres, args.limit))
    if args.json:
        return piste.dump(res)
    results = res.get("results") or []
    print(f"{res.get('totalResultNumber', len(results))} résultat(s) — fonds {args.fond}\n")
    for item in results:
        for title in item.get("titles") or []:
            print(f"• {clean(title.get('title', ''))}  [{title.get('id') or title.get('cid') or ''}]")
        for section in item.get("sections") or []:
            for ext in section.get("extracts") or []:
                extrait = clean(" … ".join(ext.get("values") or []))[:300]
                print(f"    - art. {ext.get('num', '?')} [{ext.get('id', '')}] {ext.get('legalStatus', '')} : {extrait}")
        if item.get("text"):
            print("   ", clean(item["text"])[:300])
        print()
    print("Lire ensuite le texte complet : legifrance.py get <identifiant>")


CONSULT = [  # préfixe d'identifiant → (chemin, clé du corps, segment d'URL publique)
    ("LEGIARTI", "/consult/getArticle", "id", "codes/article_lc"),
    ("JURITEXT", "/consult/juri", "textId", "juri/id"),
    ("CETATEXT", "/consult/juri", "textId", "ceta/id"),
    ("CONSTEXT", "/consult/juri", "textId", "cons/id"),
    ("JORFTEXT", "/consult/jorf", "textCid", "jorf/id"),
    ("KALITEXT", "/consult/kaliText", "id", "conv_coll/id"),
    ("CNILTEXT", "/consult/cnil", "textId", "cnil/id"),
]


def cmd_get(args):
    ident = args.identifiant.strip()
    if ident.startswith("LEGITEXT"):
        data = call(args, "/consult/legiPart", {"textId": ident, "date": ms(args.date)})
        return piste.dump(data)
    for prefix, path, key, segment in CONSULT:
        if ident.startswith(prefix):
            data = call(args, path, {key: ident})
            if args.json:
                return piste.dump(data)
            if prefix == "LEGIARTI":
                return show_article(data)
            text = data.get("text") or data
            print(text.get("titre") or text.get("title") or ident)
            for label, field in (("Juridiction", "juridiction"), ("Formation", "formation"),
                                 ("Numéro", "num"), ("Solution", "solution"), ("ECLI", "ecli")):
                if text.get(field):
                    print(f"{label} : {text[field]}")
            print(f"Lien : {SITE}/{segment}/{ident}\n")
            body = text.get("texte") or clean(text.get("texteHtml", ""))
            print(body or json.dumps(text, ensure_ascii=False, indent=2)[:6000])
            return
    piste.die("préfixe d'identifiant non géré ; utiliser `raw` (voir references/legifrance-api.md).")


def cmd_raw(args):
    body = json.loads(args.corps) if args.corps else None
    path = args.chemin if args.chemin.startswith("/") else "/" + args.chemin
    piste.dump(call(args, path, body, method="POST" if body is not None else "GET"))


def main():
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("--sandbox", action="store_true", help="bac à sable PISTE")
    common.add_argument("--json", action="store_true", help="réponse brute de l'API")
    common.add_argument("--date", help="date de version AAAA-MM-JJ (défaut : aujourd'hui)")
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="cmd", required=True)

    sub.add_parser("ping", parents=[common], help="tester l'accès").set_defaults(fn=cmd_ping)

    p = sub.add_parser("article", parents=[common], help="article d'un code par son numéro")
    p.add_argument("code", help='intitulé exact, ex. "Code de commerce"')
    p.add_argument("numero", help="ex. L145-46-1")
    p.set_defaults(fn=cmd_article)

    p = sub.add_parser("search", parents=[common], help="recherche plein texte")
    p.add_argument("requete")
    p.add_argument("--fond", default="CODE_DATE",
                   help="CODE_DATE, LODA_DATE, JORF, JURI, CETAT, CONSTIT, KALI, CNIL, CIRC, ALL…")
    p.add_argument("--code", help="restreindre à un code (intitulé exact)")
    p.add_argument("--champ", default="ALL", help="ALL, TITLE, NUM_ARTICLE, ARTICLE, NUM_AFFAIRE…")
    p.add_argument("--exact", action="store_true", help="expression exacte")
    p.add_argument("--limit", type=int, default=10)
    p.set_defaults(fn=cmd_search)

    p = sub.add_parser("get", parents=[common], help="consulter par identifiant")
    p.add_argument("identifiant", help="LEGIARTI…, JURITEXT…, CETATEXT…, JORFTEXT…, LEGITEXT…")
    p.set_defaults(fn=cmd_get)

    p = sub.add_parser("raw", parents=[common], help="appel direct d'un point d'accès")
    p.add_argument("chemin", help="ex. /consult/code")
    p.add_argument("corps", nargs="?", help="corps JSON (POST) ; absent = GET")
    p.set_defaults(fn=cmd_raw)

    args = parser.parse_args()
    args.fn(args)


if __name__ == "__main__":
    main()
