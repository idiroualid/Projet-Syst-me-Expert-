


# ---------------------------------------------------------------------------
# 1. Représentation des connaissances
# ---------------------------------------------------------------------------

class Regle:
    def __init__(self, nom, paquet, premisses, conclusions, texte):
        self.nom = nom
        self.paquet = paquet
        self.premisses = premisses      # liste de (fait, True/False)
        self.conclusions = conclusions  # liste de (fait, True/False)
        self.texte = texte              # explication pour l'utilisateur

    def __str__(self):
        si = " ET ".join(ecrire(f, v) for f, v in self.premisses)
        alors = " ET ".join(ecrire(f, v) for f, v in self.conclusions)
        return f"{self.nom} : {si} -> {alors}"


def ecrire(fait, valeur):
    """("droit_apl", False) -> "NON droit_apl"."""
    return fait if valeur else "NON " + fait


def lire(texte):
    """"NON droit_apl" -> ("droit_apl", False)."""
    texte = texte.strip()
    if texte.startswith("NON "):
        return (texte[4:].strip(), False)
    return (texte, True)


class Base:
    """La base de connaissances : règles, buts, incompatibilités."""

    def __init__(self, chemin):
        self.regles, self.buts, self.incompatibles = [], [], []
        paquet = "general"
        for ligne in open(chemin, encoding="utf-8"):
            ligne = ligne.strip()
            if not ligne or ligne.startswith("#"):
                continue
            if ligne.startswith("["):                      # [logement]
                paquet = ligne.strip("[]")
            elif ligne.startswith("BUTS:"):
                self.buts = [b.strip() for b in ligne[5:].split(",")]
            elif ligne.startswith("INCOMPATIBLES:"):
                a, b = [x.strip() for x in ligne[14:].split(",")]
                self.incompatibles.append((a, b))
            else:                                          # R1: a ET b -> c | texte
                nom, reste = ligne.split(":", 1)
                reste, _, texte = reste.partition("|")
                gauche, droite = reste.split("->")
                premisses = [lire(x) for x in gauche.split(" ET ")]
                conclusions = [lire(x) for x in droite.split(" ET ")]
                self.regles.append(Regle(nom.strip(), paquet, premisses, conclusions, texte.strip()))

        # Les faits qu'aucune règle ne conclut sont demandés à l'utilisateur
        conclus = {f for r in self.regles for f, _ in r.conclusions}
        self.demandables = []
        for r in self.regles:
            for f, _ in r.premisses:
                if f not in conclus and f not in self.demandables:
                    self.demandables.append(f)
        for a, b in self.incompatibles:
            for f in (a, b):
                if f not in self.demandables:
                    self.demandables.append(f)

    def paquets(self):
        """Les paquets, dans l'ordre du fichier."""
        ordre = []
        for r in self.regles:
            if r.paquet not in ordre:
                ordre.append(r.paquet)
        return ordre

    def regles_qui_concluent(self, fait):
        return [r for r in self.regles if any(f == fait for f, _ in r.conclusions)]


def verifier_regles(base):
   
    messages = []
    for i, r1 in enumerate(base.regles):
        for f, v in r1.premisses:
            if (f, not v) in r1.premisses:
                messages.append(("ATTENTION", f"{r1.nom} ne peut jamais s'appliquer ({f} et NON {f})"))
        for r2 in base.regles[i + 1:]:
            for f, v in r1.conclusions:
                if (f, not v) in r2.conclusions:
                    p1, p2 = set(r1.premisses), set(r2.premisses)
                    if p1 == p2:
                        messages.append(("ERREUR", f"{r1.nom} et {r2.nom} : mêmes conditions, conclusions contraires sur {f}"))
                    elif p1 < p2:
                        messages.append(("INFO", f"{r2.nom} est une exception de {r1.nom} sur {f}"))
                    elif p2 < p1:
                        messages.append(("INFO", f"{r1.nom} est une exception de {r2.nom} sur {f}"))
                    else:
                        messages.append(("ATTENTION", f"{r1.nom} et {r2.nom} peuvent se contredire sur {f}"))
    return messages


# ---------------------------------------------------------------------------
# 2. Le moteur
# ---------------------------------------------------------------------------

class Moteur:
    def __init__(self, base, demander):
        self.base = base
        self.demander = demander   # fonction : fait -> True / False / None (ne sait pas)
        self.faits = {}            # fait -> True/False   (absent = inconnu)
        self.origine = {}          # fait -> "utilisateur" ou la Regle qui l'a produit
        self.date = {}             # fait -> numéro d'ordre d'ajout (critère « récent »)
        self.compteur = 0
        self.deja = set()          # règles déjà déclenchées (une seule fois chacune)
        self.inconnus = set()      # questions sans réponse
        self.nb_questions = 0
        self.trace = []            # journal du raisonnement
        self.problemes = []        # incohérences détectées
        self.exceptions = []       # conflits résolus par la règle la plus spécifique

    # --- base de faits ------------------------------------------------------

    def ajouter(self, fait, valeur, origine):
        """Ajoute un fait, sauf s'il est incompatible avec un fait déjà vrai."""
        if valeur:
            for a, b in self.base.incompatibles:
                autre = b if fait == a else a if fait == b else None
                if autre and self.faits.get(autre) is True:
                    self.problemes.append(f"Incohérence : « {fait} » et « {autre} » ne peuvent pas être vrais ensemble.")
                    return
        self.faits[fait] = valeur
        self.origine[fait] = origine
        self.compteur += 1
        self.date[fait] = self.compteur

    def poser_question(self, fait):
        self.nb_questions += 1
        reponse = self.demander(fait)
        if reponse is None:
            self.inconnus.add(fait)
        else:
            self.ajouter(fait, reponse, "utilisateur")

    def poser_toutes_les_questions(self):
        for fait in self.base.demandables:
            if fait not in self.faits:
                self.poser_question(fait)

    # --- déclenchement d'une règle -----------------------------------------

    def applicable(self, r):
        return all(self.faits.get(f) == v for f, v in r.premisses)

    def declencher(self, r):
        self.deja.add(r.nom)
        self.trace.append(f"  déclenche {r}")
        for fait, valeur in r.conclusions:
            if fait not in self.faits:
                self.ajouter(fait, valeur, r)
            elif self.faits[fait] != valeur:
                self.resoudre_contradiction(r, fait, valeur)

    def resoudre_contradiction(self, r, fait, valeur):
       
        ancienne = self.origine[fait]
        if ancienne == "utilisateur":
            self.problemes.append(f"Incohérence : {r.nom} conclut {ecrire(fait, valeur)} "
                                  f"mais l'utilisateur a répondu le contraire.")
        elif len(r.premisses) > len(ancienne.premisses):      # r est l'exception : elle gagne
            self.ajouter(fait, valeur, r)
            self.exceptions.append(f"{r.nom} l'emporte sur {ancienne.nom} (plus spécifique)")
            self.trace.append(f"  -> {r.nom} remplace {ancienne.nom} sur {fait}")
        elif len(r.premisses) < len(ancienne.premisses):      # l'exception était déjà là
            self.exceptions.append(f"{ancienne.nom} l'emporte sur {r.nom} (plus spécifique)")
            self.trace.append(f"  -> {r.nom} ignorée sur {fait} : {ancienne.nom} est plus spécifique")
        else:
            self.problemes.append(f"Conflit : {r.nom} et {ancienne.nom} se contredisent sur {fait}.")

    # --- chaînage avant -----------------------------------------------------

    def ensemble_conflit(self, paquet=None):
        """Les règles déclenchables : pas encore utilisées, toutes leurs conditions vraies."""
        return [r for r in self.base.regles
                if r.nom not in self.deja
                and (paquet is None or r.paquet == paquet)
                and self.applicable(r)]

    def choisir(self, conflit, critere):
        """Résolution de conflit (à égalité, max garde la première règle du fichier)."""
        if critere == "specifique":   
            return max(conflit, key=lambda r: len(r.premisses))
        if critere == "recent":      
            return max(conflit, key=lambda r: max(self.date[f] for f, _ in r.premisses))
        return conflit[0]             

    def chainage_avant(self, critere="specifique", paquets=False):
        groupes = self.base.paquets() if paquets else [None]
        for paquet in groupes:
            if paquet:
                self.trace.append(f"[paquet {paquet}]")
            while True:
                conflit = self.ensemble_conflit(paquet)
                if not conflit:
                    break                                   
                r = self.choisir(conflit, critere)
                noms = ", ".join(x.nom for x in conflit)
                self.trace.append(f"conflit {{{noms}}} -> {r.nom} choisie ({critere})")
                self.declencher(r)

    # --- chaînage arrière ---------------------------------------------------

    def chainage_arriere(self, but):
        self.en_cours = set()
        self.demontrer(but, True, 0)
        return self.faits.get(but)        

    def demontrer(self, fait, valeur, niveau):
        """Essaie d'établir fait = valeur. Trois cas, comme DEMO du moteur zéro."""
        self.trace.append("  " * niveau + ecrire(fait, valeur) + " ?")
        # 1) déjà connu
        if fait in self.faits:
            return self.faits[fait] == valeur
        if fait in self.en_cours:                      
            return False
        self.en_cours.add(fait)
        # 2) une règle peut le conclure (les plus spécifiques d'abord)
        regles = sorted(self.base.regles_qui_concluent(fait), key=lambda r: -len(r.premisses))
        for r in regles:
            if r.nom not in self.deja and all(self.demontrer(f, v, niveau + 1) for f, v in r.premisses):
                self.declencher(r)
                if fait in self.faits:
                    break
        # 3) sinon on le demande à l'utilisateur
        if fait not in self.faits and fait in self.base.demandables and fait not in self.inconnus:
            self.poser_question(fait)
            reponse = {True: "oui", False: "non"}.get(self.faits.get(fait), "je ne sais pas")
            self.trace.append("  " * niveau + f"  réponse : {reponse}")
        self.en_cours.discard(fait)
        return self.faits.get(fait) == valeur

    # --- explications -------------------------------------------------------

    def pourquoi(self, fait, niveau=0):
      
        marge = "  " * niveau
        if fait not in self.faits:
            return [f"{marge}{fait} : inconnu"]
        texte = ecrire(fait, self.faits[fait])
        origine = self.origine[fait]
        if origine == "utilisateur":
            return [f"{marge}{texte}  (réponse de l'utilisateur)"]
        lignes = [f"{marge}{texte}  (par {origine.nom} : {origine.texte})"]
        for f, _ in origine.premisses:
            lignes += self.pourquoi(f, niveau + 1)
        return lignes

    def pourquoi_pas(self, fait):
        
        if self.faits.get(fait) is True:
            return [f"{fait} est établi."] + self.pourquoi(fait)
        lignes = []
        if self.faits.get(fait) is False:
            lignes.append(f"Le contraire est établi :")
            lignes += self.pourquoi(fait, 1)
        for r in self.base.regles:
            if (fait, True) in r.conclusions:
                manque = [ecrire(f, v) + (" (non établi)" if f not in self.faits else " (faux)")
                          for f, v in r.premisses if self.faits.get(f) != v]
                if manque:
                    lignes.append(f"{r.nom} ne s'applique pas, il manque : " + ", ".join(manque))
        if fait in self.base.demandables:
            lignes.append(f"{fait} est une question : réponse " +
                          ("« je ne sais pas »." if fait in self.inconnus else "non donnée."))
        return lignes or [f"Aucune règle ne conclut {fait}."]

    def trace_abregee(self):
        
        utiles, a_voir = set(), [b for b in self.base.buts if b in self.faits]
        while a_voir:
            origine = self.origine.get(a_voir.pop())
            if isinstance(origine, Regle) and origine.nom not in utiles:
                utiles.add(origine.nom)
                a_voir += [f for f, _ in origine.premisses]
        return [str(r) for r in self.base.regles if r.nom in utiles]
