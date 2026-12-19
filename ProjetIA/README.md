# Système expert : aides étudiantes (version simple)

Un moteur d'inférence d'ordre 0+ qui trouve les aides d'un étudiant
(bourse, aide au logement, transport, restaurant universitaire) et explique pourquoi.
Python 3, aucune librairie à installer.

## Les 3 fichiers

| Fichier | Rôle |
| --- | --- |
| `regles.txt` | La connaissance : 9 règles en 4 paquets, écrites en texte |
| `moteur.py` | Le moteur d'inférence (il ne connaît rien aux aides étudiantes) |
| `main.py` | Le programme : questions, affichage, étudiants de test |

## Lancer

```
python main.py                                 # questions au clavier, chaînage avant
python main.py lea                             # Léa : plusieurs aides
python main.py karim                           # Karim : l'exception (loue à un parent)
python main.py ana --pourquoi-pas profil_ok    # Ana : rien, et pourquoi
python main.py incoherent                      # réponses incohérentes détectées
python main.py lea --paquets --trace           # par paquets, avec la trace
python main.py karim --critere ordre --trace   # autre critère de choix
python main.py karim --arriere droit_apl       # chaînage arrière : 5 questions sur 10
python main.py lea --pourquoi droit_bourse     # arbre de justification
python main.py lea --abregee                   # trace abrégée
```

Après le résultat, dans un terminal, on peut taper :
`pourquoi FAIT`, `pourquoipas FAIT`, `trace`, `abregee`, `fin`.

## Ce que fait le moteur (les 4 parties du sujet)

1. **Stratégies** : chaînage avant (`chainage_avant`), avec ou sans paquets,
   et chaînage arrière (`chainage_arriere` / `demontrer`) qui ne pose que les questions utiles.
2. **Choix dans l'ensemble de conflit** (`choisir`) : la règle la plus spécifique,
   la plus récente, ou l'ordre du fichier.
3. **Cohérence** : `verifier_regles` contrôle les règles au démarrage ;
   pendant le raisonnement, les faits incompatibles sont détectés, et en cas de
   contradiction entre deux règles, la plus spécifique gagne (`resoudre_contradiction`).
4. **Explications** : `pourquoi`, `pourquoi_pas`, trace complète, `trace_abregee`,
   et le texte après `|` dans chaque règle.

Base volontairement simplifiée : les vraies conditions (CROUS, CAF) sont plus complexes.
