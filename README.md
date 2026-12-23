# droit-fr

Skill pour Claude : consulter les sources officielles du droit français par leurs API.

| Source | Contenu | Identifiants | État |
|---|---|---|---|
| BOFiP | Doctrine fiscale en vigueur, rescrits | Aucun | Testé le 23 décembre 2026 |
| Légifrance | Codes, lois, décrets, JORF, jurisprudence | PISTE | **Pas encore testé avec de vrais identifiants** |
| Judilibre | Cour de cassation, cours d'appel | PISTE | **Pas encore testé avec de vrais identifiants** |

Les scripts utilisent Python 3, sans dépendance à installer.

## Installation dans Claude Code

Téléchargez `droit-fr.skill` depuis la page
[Releases](https://github.com/sderhy/droit-fr/releases/latest), puis :

```bash
mkdir -p ~/.claude/skills
unzip -o ~/Downloads/droit-fr.skill -d ~/.claude/skills
```

Relancez Claude Code, puis vérifiez :

```bash
python3 ~/.claude/skills/droit-fr/scripts/bofip.py search "plus-value cession immeuble SCI"
```

## Identifiants PISTE (Légifrance et Judilibre)

1. Créez un compte gratuit sur <https://piste.gouv.fr>.
2. Créez une application et abonnez-la aux API « Légifrance » et « JUDILIBRE ».
3. Placez les identifiants OAuth de production dans `~/.config/droit-fr/env` (`chmod 600`) :

```
PISTE_CLIENT_ID=...
PISTE_CLIENT_SECRET=...
```

Testez avec `python3 ~/.claude/skills/droit-fr/scripts/legifrance.py ping`.
Ne publiez jamais ces identifiants, y compris dans une issue.

## Limites

- Projet non officiel, sans lien avec la DILA, la DGFiP ou la Cour de cassation.
- Les anciennes versions du BOFiP ne sont pas interrogeables.
- Les réponses ne remplacent pas un conseil juridique. Vérifiez les textes sur
  [legifrance.gouv.fr](https://www.legifrance.gouv.fr) et [bofip.impots.gouv.fr](https://bofip.impots.gouv.fr).

## Licence

Code sous licence [MIT](LICENSE). Les textes consultés restent soumis aux conditions de
réutilisation de leurs producteurs.
