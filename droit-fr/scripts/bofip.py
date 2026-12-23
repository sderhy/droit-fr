#!/usr/bin/env python3
"""BOFiP (doctrine fiscale) en open data sur data.economie.gouv.fr — sans authentification."""
import argparse
import html
import json
import os
import re
import sys
import urllib.parse

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import piste  # noqa: E402  (réutilise http/die/dump ; aucun identifiant requis ici)

API = "https://data.economie.gouv.fr/api/explore/v2.1/catalog/datasets"
DATASETS = ("bofip-vigueur", "bofip-impots")


def get(url):
    status, raw = piste.http("GET", url)
    return status, raw


def clean(value):
    text = re.sub(r"<br\s*/?>|</p>|</h\d>|</li>|</tr>", "\n", str(value), flags=re.I)
    text = html.unescape(re.sub(r"<[^>]+>", "", text))
    return re.sub(r"\n\s*\n+", "\n", text).strip()


def cmd_schema(args):
    url = f"{API}/{args.dataset}"
    status, raw = get(url)
    if status != 200:
        piste.die(f"HTTP {status} sur {url} : {raw[:300]}")
    meta = piste.parse_json(raw, status, url)
    if args.json:
        return piste.dump(meta)
    print(f"Jeu de données {args.dataset} — champs :")
    for field in meta.get("fields") or []:
        print(f"  {field.get('name'):32} {field.get('type', ''):10} {field.get('label', '')}")


def clauses(requete):
    """Clauses ODSQL à essayer dans l'ordre : identifiant BOI exact, expression exacte, tous les mots.

    search("a b") cherche l'expression exacte : sans le repli mot à mot, une requête de
    plusieurs mots renvoie presque toujours 0 résultat.
    """
    requete = requete.replace('"', " ").replace("\\", " ").strip()
    out = []
    if re.fullmatch(r"BOI(-[A-Z0-9]+)+", requete, flags=re.I):
        out.append(("identifiant exact", f'identifiant_juridique = "{requete.upper()}"'))
    out.append(("expression exacte", f'search("{requete}")'))
    mots = [m for m in requete.split() if re.search(r"\w", m)]
    if len(mots) > 1:
        out.append(("tous les mots", " and ".join(f'search("{m}")' for m in mots)))
    return out


def cmd_search(args):
    best = None
    for mode, clause in clauses(args.requete):
        where = f"({clause}) and ({args.where})" if args.where else clause
        params = {"where": where, "limit": min(args.limit, 100), "offset": args.offset}
        if args.select:
            params["select"] = args.select
        if args.order_by:
            params["order_by"] = args.order_by
        url = f"{API}/{args.dataset}/records?" + urllib.parse.urlencode(params)
        status, raw = get(url)
        if best is None or status == 200 or best[1] != 200:
            best = (mode, status, raw, url)
        if status == 200 and piste.parse_json(raw, status, url).get("total_count"):
            break
    mode, status, raw, url = best
    if status != 200:
        piste.die(f"HTTP {status} — requête refusée. Lancer `bofip.py schema` pour vérifier les "
                  f"champs utilisés dans --where/--select. Réponse : {raw[:400]}")
    data = piste.parse_json(raw, status, url)
    if args.json:
        return piste.dump(data)
    print(f"{data.get('total_count', '?')} document(s) — {args.dataset} ({mode})\n")
    for rec in data.get("results") or []:
        for key, value in rec.items():
            if value in (None, "", []):
                continue
            text = clean(value) if isinstance(value, str) else json.dumps(value, ensure_ascii=False)
            if not args.full and len(text) > args.max_chars:
                text = text[:args.max_chars] + f" … [tronqué, {len(text)} car. — relancer avec --full]"
            print(f"{key} : {text}")
        print("-" * 60)


def main():
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("--dataset", default="bofip-vigueur", help=" | ".join(DATASETS))
    common.add_argument("--json", action="store_true", help="réponse brute")
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="cmd", required=True)

    sub.add_parser("schema", parents=[common], help="lister les champs du jeu").set_defaults(fn=cmd_schema)

    p = sub.add_parser("search", parents=[common], help="recherche plein texte (mots ou identifiant BOI)")
    p.add_argument("requete")
    p.add_argument("--where", help="filtre ODSQL supplémentaire, ex. 'serie = \"RFPI\"'")
    p.add_argument("--select", help="champs à renvoyer, séparés par des virgules")
    p.add_argument("--order-by", help="ex. 'debut_de_validite desc' (vérifier le champ avec schema)")
    p.add_argument("--limit", type=int, default=5)
    p.add_argument("--offset", type=int, default=0)
    p.add_argument("--max-chars", type=int, default=600, help="troncature par champ")
    p.add_argument("--full", action="store_true", help="contenu intégral")
    p.set_defaults(fn=cmd_search)

    args = parser.parse_args()
    args.fn(args)


if __name__ == "__main__":
    main()
