"""
Test rapide du modèle NER fine-tuné (ner_model/model-best) sur des pitchs
nouveaux, hors corpus d'entraînement, pour une vérification qualitative
avant intégration à l'API.
"""
import spacy

MODEL_PATH = "ner_model/model-best"

EXEMPLES_TEST = [
    "Decouvrez Mounta, la startup marocaine basee a Fes qui digitalise "
    "la gestion des cooperatives agricoles grace a l'intelligence "
    "artificielle et au cloud.",
    "Zentry est une fintech tunisienne qui propose des solutions de "
    "paiement mobile pour les PME en Afrique du Nord.",
    "Nexora, plateforme SaaS marocaine basee a Marrakech, utilise le "
    "machine learning pour optimiser la logistique des entreprises de "
    "e-commerce.",
]


def main():
    print(f"Chargement du modele depuis {MODEL_PATH}...")
    nlp = spacy.load(MODEL_PATH)
    print("Modele charge.\n")

    for i, text in enumerate(EXEMPLES_TEST, 1):
        doc = nlp(text)
        print(f"--- Exemple {i} ---")
        print(text)
        if not doc.ents:
            print("  (aucune entite detectee)")
        for ent in doc.ents:
            print(f"  [{ent.label_}] {ent.text!r}")
        print()


if __name__ == "__main__":
    main()