# Correctif V1.3.0 — validation CP-SAT Windows

## Diagnostic

### Régression couple

Le circuit Hamiltonien de continuité sectorielle était construit même pour les journées ne contenant qu'un seul secteur. Dans le cas couple n°2, il n'ajoutait aucun terme d'objectif (tous les soins sont en RH), mais ajoutait des variables et des symétries inutiles. Sous la limite de 60 secondes, CP-SAT pouvait donc rendre une solution `FEASIBLE` respectant les limites dures de début/fin du couple, mais avec un écart collectif de 40 minutes.

Le correctif :

- ne construit le circuit que pour les journées réellement multi-secteurs ;
- relie explicitement chaque arc consécutif à la variable d'ordre déjà existante pour renforcer la propagation ;
- porte le poids souple `couple_collective_sync` de 120 à 500 ;
- ne modifie ni `couple_start_gap_limits_minutes`, ni `couple_end_gap_limits_minutes`.

Aucune contrainte dure générale n'est ajoutée.

### Recette n°3 : contradiction des seuils 330/60

Les 600 minutes d'attente ne sont pas un arbitrage de poids : elles constituent la borne exacte du profil demandé.

Sur 6 jours, le poste `VAP` de capacité 1 est verrouillé de 07h45 à 09h00. Si le parcours doit simultanément :

1. commencer à 07h45 en RH ;
2. ne jamais revenir dans un secteur quitté ;
3. n'effectuer qu'un mouvement RH → DER ;

alors le soin RH `0408` finit à 08h00 et le second soin RH `0519` ne peut commencer qu'à 09h00. Avec la grille de 5 minutes et les transitions, l'attente minimale est de 70 minutes sur chacun de ces 6 jours. Elle est de 15 minutes sur les 12 autres jours :

```text
6 × 70 + 12 × 15 = 600 minutes
```

Les soins représentent 40 minutes par jour. La durée moyenne minimale est donc :

```text
(6 × 110 + 12 × 55) / 18 = 73,33 minutes
```

Les seuils `attente <= 330` et `durée moyenne <= 60` correspondent au profil autorisant 6 retours et 24 mouvements. Ils sont incompatibles avec `0 retour` et `<=18 mouvements` sans modifier les indisponibilités de la recette.

Le correctif rend cette contradiction explicite dans `scenario.json`, `comparison.json`, les tests et le validateur. Il conserve comme profil strict vérifiable : 72/72, 0 ajout manuel, 100 % couverture/jour/horaire, 18/18 départs RH, 0 retour, <=18 mouvements, attente optimale exacte 600 et durée moyenne optimale exacte 73,33.

## Validation

```bash
python tools/verify_rh_der_reference_003.py --skip-install --clean-output
```

La suite complète vérifie aussi `max_collective_gap_minutes <= 5` dans le cas couple n°2.
