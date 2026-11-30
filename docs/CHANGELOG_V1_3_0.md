# V1.3.0 — continuité sectorielle configurable

## Portée

La V1.3.0 conserve les contraintes et les contrats V1.1.1/V1.2.0/couple. Elle ajoute uniquement trois **objectifs souples** CP-SAT :

- préférence pour un premier soin dans `primary_orientation`, qui représente le secteur principal de la vague du séjour ;
- pénalité de chaque changement entre deux secteurs consécutifs ;
- pénalité renforcée lors de l'entrée dans un secteur déjà quitté (cas `A → B → A`).

Aucune nouvelle contrainte métier dure générale n'est ajoutée. Le circuit CP-SAT utilisé pour identifier les soins consécutifs est une représentation de l'ordre chronologique déjà imposé par le non-chevauchement du patient ; il ne retire aucun ordre réalisable.

## Paramètres

Dans `config/solver.json` :

```json
"objective_weights": {
  "primary_sector_start_mismatch": 1000,
  "intersector_move": 100,
  "sector_return": 500
}
```

Chaque poids est indépendant et peut être mis à `0`. Lorsque les trois poids valent `0`, la construction de séquencement sectoriel est désactivée et le comportement objectif V1.2.0 est conservé.

## Diagnostics et exports

`diagnostics.json` contient désormais :

- les trois poids effectivement utilisés ;
- le nombre sélectionné de démarrages hors secteur principal, déplacements inter-secteurs et retours ;
- leur coût cumulé dans l'objectif.

`daily_indicators.csv` ajoute :

- `primary_sector` ;
- `first_sector` ;
- `starts_in_primary_sector` ;
- `intersector_moves` ;
- `sector_returns`.

La recette n°3 continue à produire `comparison.json`, `comparison.csv`, `comparison.md` et les occupations de ressources. Le JSON inclut aussi le diagnostic de l'objectif et le résultat booléen de chaque critère V1.3.0.

## Critères de non-régression

La validation automatique contrôle :

- 72/72 soins cibles positionnés ;
- 0 ajout manuel ;
- 100 % de couverture et de respect du jour ;
- 100 % de respect de l'heure 07h45 ;
- 18/18 jours commençant en RH ;
- 0 retour RH → DER → RH et 0 retour sectoriel ;
- au plus 18 déplacements inter-secteurs ;
- au plus 330 minutes d'attente totale ;
- au plus 60 minutes de durée moyenne de parcours ;
- 0 minute de surcharge physique ;
- conservation de toute la suite V1.1.1/V1.2.0/couple.

## Validation CP-SAT

Sous Windows Git Bash, depuis la branche `feature/v1.3.0-sector-continuity` :

```bash
source .venv/Scripts/activate
python -m pip install -e .
python tools/verify_rh_der_reference_003.py --skip-install --clean-output
```

Résultat attendu :

```text
VALIDATION PASSED: V1.3.0 CP-SAT 192/72 contract, sector continuity, metrics and safety checks succeeded.
```
