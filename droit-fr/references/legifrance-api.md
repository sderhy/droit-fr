# API Légifrance (PISTE) — aide-mémoire

À lire quand une commande de `legifrance.py` échoue ou ne couvre pas le besoin ; utiliser
ensuite `legifrance.py raw <chemin> '<corps JSON>'`. La référence qui fait foi est le Swagger
de l'API « Légifrance » sur https://piste.gouv.fr (onglet API de l'application). Cet
aide-mémoire peut être en retard sur elle : en cas d'écart, se fier au Swagger et au message
d'erreur de l'API.

## Accès

- Jeton : `POST https://oauth.piste.gouv.fr/api/oauth/token`
  (`grant_type=client_credentials`, `client_id`, `client_secret`, `scope=openid`)
- Base production : `https://api.piste.gouv.fr/dila/legifrance/lf-engine-app`
- Bac à sable : hôtes `sandbox-oauth.piste.gouv.fr` et `sandbox-api.piste.gouv.fr`
  (identifiants distincts : `PISTE_SANDBOX_CLIENT_ID` / `PISTE_SANDBOX_CLIENT_SECRET`)
- Toutes les méthodes sont en POST avec un corps JSON, sauf les `ping` (GET).

## Fonds (`fond`)

| Fonds | Contenu |
|---|---|
| `CODE_DATE` / `CODE_ETAT` | Codes, par date de version / par état juridique |
| `LODA_DATE` / `LODA_ETAT` | Lois, ordonnances, décrets, arrêtés consolidés |
| `JORF` | Journal officiel |
| `JURI` | Jurisprudence judiciaire |
| `CETAT` | Jurisprudence administrative |
| `CONSTIT` | Conseil constitutionnel |
| `JUFI` | Juridictions financières |
| `KALI` | Conventions collectives |
| `CNIL`, `CIRC`, `ACCO` | Délibérations CNIL, circulaires, accords d'entreprise |
| `ALL` | Tous les fonds |

## Recherche : `POST /search`

```json
{
  "fond": "CODE_DATE",
  "recherche": {
    "champs": [{
      "typeChamp": "NUM_ARTICLE",
      "operateur": "ET",
      "criteres": [{"typeRecherche": "EXACTE", "valeur": "L145-46-1", "operateur": "ET"}]
    }],
    "filtres": [
      {"facette": "NOM_CODE", "valeurs": ["Code de commerce"]},
      {"facette": "DATE_VERSION", "singleDate": 1766448000000}
    ],
    "pageNumber": 1, "pageSize": 10,
    "operateur": "ET", "sort": "PERTINENCE", "typePagination": "ARTICLE"
  }
}
```

- `typeChamp` : `ALL`, `TITLE`, `TABLE`, `NUM_ARTICLE`, `ARTICLE`, `NOR`, `NUM`,
  `NUM_AFFAIRE`, `ABSTRATS`, `RESUMES`, `TEXTE`, `ECLI`, `IDCC`…
- `typeRecherche` : `EXACTE`, `UN_DES_MOTS`, `TOUS_LES_MOTS_DANS_UN_CHAMP`,
  `AUCUN_DES_MOTS`, `AUCUNE_CORRESPONDANCE_A_CETTE_EXPRESSION`
- `sort` : `PERTINENCE`, ou selon le fonds `SIGNATURE_DATE_DESC`, `DATE_DESC`, `DATE_ASC`…
- `typePagination` : `DEFAUT` ou `ARTICLE`
- Facettes fréquentes : `NOM_CODE`, `DATE_VERSION` (`singleDate`, millisecondes epoch),
  `TEXT_LEGAL_STATUS` et `ARTICLE_LEGAL_STATUS` (`["VIGUEUR"]`), `NATURE`
  (`["LOI","ORDONNANCE","DECRET","ARRETE"]`), `DATE_SIGNATURE` / `DATE_DECISION`
  (`{"dates": {"start": "2020-01-01", "end": "2025-12-31"}}`),
  `JURIDICTION_JUDICIAIRE` (`["Cour de cassation"]`), `CASSATION_FORMATION`.
- Réponse : `totalResultNumber`, `results[]` avec `titles[]` (`id`, `cid`, `title`) et
  `sections[].extracts[]` (`id` = LEGIARTI…, `num`, `legalStatus`, `values[]`).

## Consultation

| Besoin | Chemin | Corps |
|---|---|---|
| Article par identifiant | `/consult/getArticle` | `{"id": "LEGIARTI…"}` |
| Versions d'un article | `/consult/getArticleByCid` | `{"cid": "LEGIARTI…"}` |
| Article par numéro dans un texte | `/consult/getArticleWithIdAndNum` | `{"id": "LEGITEXT…", "num": "L145-46-1"}` |
| Code entier ou partie (sommaire + articles) | `/consult/code` | `{"textId": "LEGITEXT…", "date": "2026-01-01"}` |
| Section d'un code | `/consult/legi/tableMatieres` | `{"textId": "LEGITEXT…", "date": "2026-01-01", "nature": "CODE"}` |
| Loi / décret consolidé | `/consult/lawDecree` | `{"textId": "LEGITEXT… ou JORFTEXT…", "date": "2026-01-01"}` |
| Texte du JORF | `/consult/jorf` | `{"textCid": "JORFTEXT…"}` |
| Décision (judiciaire, administrative, constitutionnelle) | `/consult/juri` | `{"textId": "JURITEXT… / CETATEXT… / CONSTEXT…"}` |
| Convention collective | `/consult/kaliText` | `{"id": "KALITEXT…"}` |
| Liens d'un article (cité par / cite) | `/consult/concordanceLinksArticle` | `{"articleId": "LEGIARTI…"}` |
| Liste des codes | `/list/code` | `{"pageNumber": 1, "pageSize": 100, "states": ["VIGUEUR"]}` |
| Derniers JO | `/consult/lastNJo` | `{"nbElement": 5}` |

Selon le point d'accès, `date` est attendue en `AAAA-MM-JJ` ou en millisecondes epoch : si
l'API répond 400, essayer l'autre forme.

## Identifiants de quelques codes

| Code | `textId` |
|---|---|
| Code civil | `LEGITEXT000006070721` |
| Code de commerce | `LEGITEXT000005634379` |
| Code général des impôts | `LEGITEXT000006069577` |
| Livre des procédures fiscales | `LEGITEXT000006069583` |
| Code du travail | `LEGITEXT000006072050` |
| Code de la santé publique | `LEGITEXT000006072665` |
| Code de la construction et de l'habitation | `LEGITEXT000006074096` |
| Code monétaire et financier | `LEGITEXT000006072026` |

Pour tout autre code, appeler `/list/code` plutôt que de deviner un identifiant.

## Liens publics

- Article de code : `https://www.legifrance.gouv.fr/codes/article_lc/LEGIARTI…`
- Texte consolidé : `https://www.legifrance.gouv.fr/loda/id/LEGITEXT…`
- JORF : `https://www.legifrance.gouv.fr/jorf/id/JORFTEXT…`
- Décision : `https://www.legifrance.gouv.fr/juri/id/JURITEXT…` (`ceta/id/CETATEXT…`, `cons/id/CONSTEXT…`)

## Judilibre

- Base : `https://api.piste.gouv.fr/cassation/judilibre/v1.0`, méthodes GET, même jeton OAuth
  (API « JUDILIBRE » à souscrire séparément dans l'application PISTE).
- `/search` : `query`, `operator` (`or`/`and`/`exact`), `chamber`, `publication`, `solution`,
  `jurisdiction`, `date_start`, `date_end`, `sort` (`score`/`scorepub`/`date`), `order`,
  `page_size`, `page`, `resolve_references`.
- `/decision` : `id`, `resolve_references`, `query` (surlignage).
- `/taxonomy` : valeurs admises pour chaque filtre (`?id=chamber`, `?id=publication`…).
