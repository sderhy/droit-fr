#!/usr/bin/env python3
"""Judilibre (Cour de cassation, cours d'appel) via l'API PISTE."""
import argparse
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import piste  # noqa: E402

BASE = "/cassation/judilibre/v1.0"


def strip(text):
    return re.sub(r"</?em>", "", text or "")


def cmd_search(args):
    res = piste.api("GET", BASE + "/search", sandbox=args.sandbox, params={
        "query": args.requete, "operator": "and" if args.tous else None,
        "chamber": args.chamber, "publication": args.publication,
        "jurisdiction": args.jurisdiction, "date_start": args.date_start,
        "date_end": args.date_end, "page_size": args.limit, "resolve_references": "true",
        "sort": "date" if args.recent else None, "order": "desc" if args.recent else None,
    })
    if args.json:
        return piste.dump(res)
    print(f"{res.get('total', '?')} décision(s)\n")
    for d in res.get("results") or []:
        print(f"• {d.get('jurisdiction', '')} {d.get('chamber', '')} — {d.get('decision_date', '')} "
              f"— n° {d.get('number', '')} — {d.get('solution', '')} — publication : {d.get('publication', '')}")
        print(f"  id : {d.get('id')}")
        if d.get("summary"):
            print("  Sommaire :", strip(d["summary"])[:500])
        for hl in list((d.get("highlights") or {}).values())[:1]:
            for frag in hl[:2]:
                print("  …", strip(frag)[:300])
        print()
    print("Lire la décision entière : judilibre.py decision <id>")


def cmd_decision(args):
    d = piste.api("GET", BASE + "/decision", sandbox=args.sandbox,
                  params={"id": args.id, "resolve_references": "true"})
    if args.json:
        return piste.dump(d)
    print(f"{d.get('jurisdiction', '')} {d.get('chamber', '')} — {d.get('decision_date', '')} — n° {d.get('number', '')}")
    print(f"ECLI : {d.get('ecli', '—')} — solution : {d.get('solution', '—')} — publication : {d.get('publication', '—')}")
    print(f"Lien : https://www.courdecassation.fr/decision/{d.get('id', args.id)}\n")
    if d.get("summary"):
        print("SOMMAIRE\n" + d["summary"] + "\n")
    for v in d.get("visa") or []:
        print("Visa :", strip(v.get("title", "")))
    print("\nTEXTE\n" + (d.get("text") or "(texte absent — relancer avec --json)"))


def main():
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("--sandbox", action="store_true")
    common.add_argument("--json", action="store_true", help="réponse brute")
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="cmd", required=True)

    p = sub.add_parser("search", parents=[common], help="recherche plein texte")
    p.add_argument("requete")
    p.add_argument("--tous", action="store_true", help="exiger tous les mots")
    p.add_argument("--chamber", help="civ1, civ2, civ3, comm, soc, cr, pl, mi")
    p.add_argument("--publication", help="b (Bulletin), r (Rapport), l, c")
    p.add_argument("--jurisdiction", help="cc (défaut), ca, tj")
    p.add_argument("--date-start", help="AAAA-MM-JJ")
    p.add_argument("--date-end", help="AAAA-MM-JJ")
    p.add_argument("--recent", action="store_true", help="trier par date décroissante")
    p.add_argument("--limit", type=int, default=10)
    p.set_defaults(fn=cmd_search)

    p = sub.add_parser("decision", parents=[common], help="texte intégral d'une décision")
    p.add_argument("id")
    p.set_defaults(fn=cmd_decision)

    args = parser.parse_args()
    args.fn(args)


if __name__ == "__main__":
    main()
