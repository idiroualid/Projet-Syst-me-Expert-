"""Système expert « aides étudiantes » : programme principal.

Exemples :
    python main.py                          questions au clavier, chaînage avant
    python main.py lea                      on utilise les réponses de Léa
    python main.py lea --paquets --trace    par paquets, avec la trace complète
    python main.py karim --critere ordre    autre critère de choix
    python main.py karim --arriere droit_apl   chaînage arrière sur un but
    python main.py karim --arriere             affiche la liste des buts et on choisit
    python main.py ana --pourquoi-pas droit_bourse
"""

import argparse
import os
import sys

from moteur import Base, Moteur, ecrire, verifier_regles

# Étudiants fictifs pour les démonstrations (True = oui, False = non, absent = ne sait pas)
PROFILS = {
    "lea": dict(etudiant=True, moins_de_28_ans=True, nationalite_ue=True, revenus_faibles=True,
                revenus_eleves=False, assidu=True, locataire=True, loue_a_parent=False,
                prend_transport=True),
    "karim": dict(etudiant=True, moins_de_28_ans=True, nationalite_ue=True, revenus_faibles=False,
                  revenus_eleves=False, assidu=True, locataire=True, loue_a_parent=True,
                  prend_transport=True),
    "ana": dict(etudiant=True, moins_de_28_ans=True, nationalite_ue=False, titre_sejour=False,
                revenus_faibles=True, revenus_eleves=False, assidu=True, locataire=True,
                loue_a_parent=False, prend_transport=True),
    "incoherent": dict(etudiant=True, moins_de_28_ans=True, nationalite_ue=True,
                       revenus_faibles=True, revenus_eleves=True, assidu=True),
}


def question_clavier(fait):
    while True:
        try:
            rep = input(f"  {fait.replace('_', ' ')} ? (o/n/?) ").strip().lower()
        except EOFError:          # plus rien à lire : « je ne sais pas »
            return None
        if rep in ("o", "oui"):
            return True
        if rep in ("n", "non"):
            return False
        if rep in ("?", ""):
            return None


def afficher_resultats(m):
    print("\n=== Résultats ===")
    trouve = False
    for but in m.base.buts:
        if but in m.faits:
            trouve = True
            r = m.origine[but]
            print(f"  {ecrire(but, m.faits[but])}   ({r.nom} : {r.texte})")
    if not trouve:
        print("  Aucune aide trouvée avec ces informations.")
    for e in m.exceptions:
        print(f"  Conflit résolu : {e}")
    for p in m.problemes:
        print(f"  ! {p}")


def choisir_but(base):
    """Affiche les buts possibles et demande lequel démontrer."""
    print("\nQuel droit voulez-vous vérifier ?")
    for i, but in enumerate(base.buts, 1):
        print(f"  {i}. {but}")
    while True:
        try:
            choix = input("Votre choix (numéro) : ").strip()
        except EOFError:
            sys.exit("Aucun but choisi.")
        if choix.isdigit() and 1 <= int(choix) <= len(base.buts):
            return base.buts[int(choix) - 1]
        if choix in base.buts:
            return choix
        print(f"  Tapez un numéro entre 1 et {len(base.buts)}.")


def boucle_explications(m):
    print("\nCommandes : pourquoi FAIT | pourquoipas FAIT | trace | abregee | fin")
    while True:
        try:
            mots = input("explication> ").split()
        except EOFError:
            break
        if not mots or mots[0] == "fin":
            break
        if mots[0] == "trace":
            print("\n".join(m.trace))
        elif mots[0] == "abregee":
            print("\n".join(m.trace_abregee()))
        elif mots[0] == "pourquoi" and len(mots) == 2:
            print("\n".join(m.pourquoi(mots[1])))
        elif mots[0] == "pourquoipas" and len(mots) == 2:
            print("\n".join(m.pourquoi_pas(mots[1])))


def main():
    p = argparse.ArgumentParser(description="Système expert : aides étudiantes")
    p.add_argument("profil", nargs="?", choices=sorted(PROFILS), help="étudiant de test (sinon questions au clavier)")
    p.add_argument("--arriere", metavar="BUT", nargs="?", const="",
                   help="chaînage arrière sur ce but (sans BUT : choix dans la liste)")
    p.add_argument("--critere", choices=["specifique", "recent", "ordre"], default="specifique")
    p.add_argument("--paquets", action="store_true", help="chaînage avant paquet par paquet")
    p.add_argument("--trace", action="store_true", help="afficher la trace complète")
    p.add_argument("--abregee", action="store_true", help="afficher la trace abrégée")
    p.add_argument("--pourquoi", metavar="FAIT")
    p.add_argument("--pourquoi-pas", metavar="FAIT")
    args = p.parse_args()

    base = Base(os.path.join(os.path.dirname(os.path.abspath(__file__)), "regles.txt"))

    # 1. Cohérence de la base de règles
    print("Contrôle de la base de règles :")
    messages = verifier_regles(base)
    for niveau, texte in messages:
        print(f"  {niveau} : {texte}")
    if any(niveau == "ERREUR" for niveau, _ in messages):
        sys.exit("La base de règles est incohérente : arrêt.")

    # 2. D'où viennent les réponses ?
    if args.profil:
        profil = PROFILS[args.profil]
        demander = profil.get                       # None si le profil ne sait pas
        print(f"\nProfil : {args.profil}")
    else:
        demander = question_clavier
        print("\nRépondez aux questions :")

    # 3. Raisonnement
    m = Moteur(base, demander)
    if args.arriere is not None:
        if args.arriere == "":
            args.arriere = choisir_but(base)
        resultat = m.chainage_arriere(args.arriere)
        texte = {True: "OUI", False: "NON", None: "non établi"}[resultat]
        print(f"\n{args.arriere} ? -> {texte}   ({m.nb_questions} questions posées sur {len(base.demandables)})")
        for e in m.exceptions:
            print(f"  Conflit résolu : {e}")
        for pb in m.problemes:
            print(f"  ! {pb}")
    else:
        m.poser_toutes_les_questions()
        if m.problemes:                             # réponses incohérentes : on s'arrête
            print("\nRéponses incohérentes, raisonnement arrêté :")
            for pb in m.problemes:
                print(f"  ! {pb}")
            sys.exit(1)
        m.chainage_avant(args.critere, args.paquets)
        afficher_resultats(m)

    # 4. Explications
    if args.trace:
        print("\n=== Trace complète ===\n" + "\n".join(m.trace))
    if args.abregee:
        print("\n=== Trace abrégée ===\n" + "\n".join(m.trace_abregee()))
    if args.pourquoi:
        print(f"\n=== Pourquoi {args.pourquoi} ? ===\n" + "\n".join(m.pourquoi(args.pourquoi)))
    if args.pourquoi_pas:
        print(f"\n=== Pourquoi pas {args.pourquoi_pas} ? ===\n" + "\n".join(m.pourquoi_pas(args.pourquoi_pas)))
    if sys.stdin.isatty():
        boucle_explications(m)


if __name__ == "__main__":
    main()
