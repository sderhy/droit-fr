---
name: droit-fr
description: "Consulter les sources officielles du droit français — Légifrance (codes, lois, décrets, JORF, jurisprudence) via l'API PISTE, Judilibre (Cour de cassation) et la doctrine fiscale BOFiP en open data. Utiliser ce skill dès qu'une question porte sur un article de code (« L. 145-46-1 du Code de commerce », « article 1240 du Code civil », « CGI 151 septies »), un texte de loi ou un décret, une décision de justice (pourvoi n°, Cass., CE), un BOI ou un rescrit fiscal, ou dès qu'il faut vérifier ou citer un texte français en vigueur — même si l'utilisateur ne nomme ni Légifrance ni le BOFiP. Ne jamais tenter de lire legifrance.gouv.fr par fetch ou curl (le site bloque les robots) : passer par ce skill."
---

# droit-fr

Accès aux textes officiels français par leurs API, parce que le site legifrance.gouv.fr
refuse les lectures automatisées. Trois sources, trois scripts Python sans dépendance
(bibliothèque standard uniquement) :

| Source | Script | Authentification |
|---|---|---|
| Légifrance (codes, lois, décrets, JORF, jurisprudence) | `scripts/legifrance.py` | PISTE (OAuth) |
| Judilibre (Cour de cassation, cours d'appel) | `scripts/judilibre.py` | PISTE (OAuth) |
| BOFiP (doctrine fiscale, rescrits) | `scripts/bofip.py` | aucune |

Lancer les scripts avec `python3 <chemin-du-skill>/scripts/<script>.py`. Chaque script a un `--help`.

## Identifiants PISTE

Légifrance et Judilibre exigent `PISTE_CLIENT_ID` et `PISTE_CLIENT_SECRET`, lus dans
l'environnement ou dans `~/.config/droit-fr/env` (lignes `CLE=valeur`, fichier en mode 600).

S'ils manquent, le script s'arrête avec un message explicite. Dans ce cas, ne pas chercher
de contournement (scraping, miroir) : expliquer à l'utilisateur la marche à suivre —
compte gratuit sur https://piste.gouv.fr, créer une application, y souscrire les API
« Légifrance » et « JUDILIBRE » en acceptant leurs CGU, puis copier les identifiants OAuth
de production dans `~/.config/droit-fr/env`. Le BOFiP reste utilisable sans rien.

Ne jamais afficher, journaliser ni recopier ces identifiants ou le jeton.
`python3 scripts/legifrance.py ping` vérifie que l'accès fonctionne.

## Méthode

1. **Identifier la source.** Texte législatif ou réglementaire → Légifrance. Jurisprudence
   judiciaire → Judilibre (plus riche), administrative ou constitutionnelle → Légifrance
   (fonds `CETAT`, `CONSTIT`). Interprétation de l'administration fiscale → BOFiP.
2. **Lire le texte lui-même**, pas seulement le résultat de recherche : la recherche renvoie
   des extraits, la consultation renvoie la version complète et datée.
3. **Vérifier la version.** Un article a plusieurs versions ; par défaut les scripts
   demandent celle en vigueur aujourd'hui. Si les faits sont anciens, passer `--date AAAA-MM-JJ`.
4. **Citer précisément** : numéro d'article, code, état (VIGUEUR, ABROGE…), date de début
   de version, et le lien Légifrance ou BOFiP fourni par le script. Pour une décision :
   juridiction, date, numéro de pourvoi.
5. **Rester fidèle au texte.** Distinguer ce que dit le texte de ce qui est de
   l'interprétation, signaler les renvois non vérifiés, et rappeler si besoin que seule
   la publication sur legifrance.gouv.fr fait foi et que l'analyse ne remplace pas un conseil.

## Légifrance

```bash
# Un article par son numéro (le plus courant)
python3 scripts/legifrance.py article "Code de commerce" L145-46-1
python3 scripts/legifrance.py article "Code général des impôts" "151 septies" --date 2020-01-01

# Recherche plein texte dans un fonds
python3 scripts/legifrance.py search "droit de préférence locataire" --fond CODE_DATE --code "Code de commerce"
python3 scripts/legifrance.py search "bail commercial droit de préférence" --fond JURI

# Consultation par identifiant (LEGIARTI…, JURITEXT…, CETATEXT…, LEGITEXT…, JORFTEXT…)
python3 scripts/legifrance.py get LEGIARTI000029108709
python3 scripts/legifrance.py get JURITEXT000037196673

# Tout autre point d'accès de l'API
python3 scripts/legifrance.py raw /consult/code '{"textId":"LEGITEXT000005634379","date":"2026-01-01"}'
```

Le nom du code doit être l'intitulé exact de Légifrance (« Code de commerce », « Code civil »,
« Code général des impôts », « Livre des procédures fiscales », « Code du travail »…).
Écrire le numéro sans point ni espace après la lettre : `L145-46-1`, `R123-4`.

Ajouter `--json` pour la réponse brute quand la sortie résumée ne suffit pas. Si une requête
échoue ou si un résultat paraît incomplet, lire `references/legifrance-api.md` (fonds,
forme des requêtes, facettes, points d'accès de consultation) puis utiliser `raw`.

## Judilibre

```bash
python3 scripts/judilibre.py search "droit de préférence bail commercial L. 145-46-1" --chamber civ3
python3 scripts/judilibre.py decision <id renvoyé par search>
```

Filtres utiles : `--chamber` (civ1, civ2, civ3, comm, soc, cr, pl, mi), `--publication b`
(publiés au Bulletin), `--date-start` / `--date-end`. Lire la décision entière avant de la
citer : un sommaire ne dit pas toujours ce que l'arrêt tranche réellement.

## BOFiP

```bash
python3 scripts/bofip.py search "plus-value cession immeuble SCI"
python3 scripts/bofip.py search "BOI-RFPI-PVI-10-20"          # par identifiant juridique
python3 scripts/bofip.py search "location meublée" --where 'serie = "RES"'   # rescrits
python3 scripts/bofip.py schema                               # champs réels du jeu de données
python3 scripts/bofip.py search "..." --where 'serie = "RFPI"' --full
```

Jeu de données : `bofip-vigueur` (défaut), doctrine en vigueur, rescrits compris (série `RES`,
identifiants `BOI-RES-…`). Le jeu `bofip-impots` n'est qu'une liste d'archives .tgz à
télécharger : la recherche n'y trouve aucun texte. Pour un fait ancien, dire que la version
de l'époque n'a pas été vérifiée et renvoyer à l'historique sur bofip.impots.gouv.fr.
Une recherche de plusieurs mots essaie l'expression exacte, puis tous les mots ; le mode
retenu est affiché. Les noms de champs peuvent évoluer :
en cas d'erreur sur `--where` ou `--select`, lancer `schema` d'abord. La doctrine du BOFiP
est opposable à l'administration (LPF, art. L. 80 A), mais elle ne prime pas sur la loi :
citer l'article du CGI à côté du BOI.

## Pannes courantes

- **401 / invalid_client** : identifiants erronés, ou identifiants bac à sable utilisés en
  production (ajouter `--sandbox` pour tester avec ceux du bac à sable).
- **403** : l'application PISTE n'a pas souscrit l'API concernée ou les CGU ne sont pas validées.
- **PISTE en panne (503, délai dépassé), ou inscription impossible** : si des identifiants
  existent, essayer quand même `ping`, car l'API peut fonctionner quand le site
  piste.gouv.fr est hors ligne. Sinon, ne pas citer le texte de mémoire comme s'il avait été
  vérifié : demander à l'utilisateur d'ouvrir l'article ou la décision dans son navigateur
  (legifrance.gouv.fr, ou courdecassation.fr pour la jurisprudence judiciaire) et d'en coller
  le texte avec sa date de version. Le BOFiP ne dépend pas de PISTE et reste disponible.
  Si la panne dure, proposer (sans le lancer d'office) une base locale à partir des archives
  officielles de la DILA, sans compte : https://echanges.dila.gouv.fr/OPENDATA/
- **429** : quota atteint ; attendre, ne pas relancer en boucle.
- **Aucun résultat pour un article** : vérifier l'intitulé exact du code et la date ;
  essayer `search` en plein texte, ou `--date` plus ancienne si l'article est abrogé.
