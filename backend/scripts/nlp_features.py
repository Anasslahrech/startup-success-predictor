"""
Extraction de features NLP simples à partir du pitch textuel des startups.

Approche volontairement légère (pas d'embeddings/TF-IDF) : avec ~176 lignes
d'entraînement, un espace de features trop large entraînerait du
surapprentissage et serait difficile à défendre en soutenance. On préfère
3 features scalaires interprétables, dont la contribution SHAP peut être
expliquée individuellement au jury.

Features produites :
- pitch_longueur       : nombre de mots du pitch (proxy de richesse du discours)
- pitch_score_traction : densité de mots-clés associés à la traction/croissance
- pitch_sentiment      : score de polarité simple (lexique FR positif/négatif)
"""
import re

# Lexique volontairement compact et documenté -- chaque mot est choisi car
# fréquent dans les pitchs de startups (traction = preuve d'activité réelle,
# pas une mesure de sentiment générale type analyse d'avis clients).
MOTS_TRACTION = {
    "clients", "client", "croissance", "lev\u00e9e", "partenariat", "partenaires",
    "lanc\u00e9", "lanc\u00e9e", "d\u00e9ploy\u00e9", "d\u00e9ploy\u00e9e", "expansion",
    "leader", "premier", "premi\u00e8re", "r\u00e9volutionne", "automatise",
    "digitalise", "scale", "lev\u00e9e de fonds", "investisseurs", "march\u00e9",
    "utilisateurs", "plateforme", "solution", "innovant", "innovante",
}

MOTS_POSITIFS = {
    "innovant", "innovante", "leader", "excellence", "succ\u00e8s", "performant",
    "performante", "efficace", "rapide", "fiable", "solide", "croissance",
    "r\u00e9volutionne", "unique", "qualit\u00e9", "expertise", "exigeante",
    "comp\u00e9titif", "comp\u00e9titive", "premium",
}

MOTS_NEGATIFS = {
    "difficile", "probl\u00e8me", "complexe", "co\u00fbteux", "co\u00fbteuse",
    "lent", "lente", "obsol\u00e8te", "limit\u00e9", "limit\u00e9e", "manque",
    "insuffisant", "insuffisante", "\u00e9chec", "risque", "incertain",
}


def _tokenize(text: str) -> list[str]:
    if not isinstance(text, str):
        return []
    text = text.lower()
    return re.findall(r"[a-zà-ÿ]+", text)


def pitch_longueur(pitch: str) -> int:
    return len(_tokenize(pitch))


def pitch_score_traction(pitch: str) -> float:
    """Densité de mots-clés traction, normalisée par la longueur du texte
    pour ne pas avantager artificiellement les pitchs longs."""
    tokens = _tokenize(pitch)
    if not tokens:
        return 0.0
    count = sum(1 for t in tokens if t in MOTS_TRACTION)
    return round(count / len(tokens), 4)


def pitch_sentiment(pitch: str) -> float:
    """Score de polarité simple dans [-1, 1] : (positifs - négatifs) / total
    mots du lexique trouvés. Renvoie 0.0 si aucun mot du lexique n'est présent
    (neutre par défaut, ne pénalise pas un pitch factuel sans superlatifs)."""
    tokens = _tokenize(pitch)
    pos = sum(1 for t in tokens if t in MOTS_POSITIFS)
    neg = sum(1 for t in tokens if t in MOTS_NEGATIFS)
    total = pos + neg
    if total == 0:
        return 0.0
    return round((pos - neg) / total, 4)


def extract_nlp_features(pitch: str) -> dict:
    """Point d'entrée unique utilisé par train.py et predict.py pour garantir
    que les features sont calculées exactement de la même façon à
    l'entraînement et à l'inférence."""
    return {
        "pitch_longueur": pitch_longueur(pitch),
        "pitch_score_traction": pitch_score_traction(pitch),
        "pitch_sentiment": pitch_sentiment(pitch),
    }


if __name__ == "__main__":
    # Test rapide sur un exemple
    exemple = (
        "TADWEIR Maroc est une startup de la CleanTech sp\u00e9cialis\u00e9e dans "
        "le tri s\u00e9lectif, la collecte et le recyclage des d\u00e9chets solides."
    )
    print(extract_nlp_features(exemple))