"""
Convertit ner_annotations_corrigees.json en fichiers .spacy (binaire spaCy)
pour l'entraînement, avec un split train/test stratifié au hasard.

Usage :
    python prepare_ner_data.py
    -> écrit ner_train.spacy et ner_test.spacy dans le dossier courant
"""
import json
import random
from pathlib import Path

import spacy
from spacy.tokens import DocBin

random.seed(42)

INPUT_JSON = Path("ner_annotations_corrigees.json")
TRAIN_RATIO = 0.85

nlp = spacy.blank("fr")


def convertir(data: list[dict]) -> DocBin:
    db = DocBin()
    skipped = 0
    for item in data:
        text = item["text"]
        doc = nlp.make_doc(text)
        ents = []
        for start, end, label in item["entities"]:
            span = doc.char_span(start, end, label=label, alignment_mode="contract")
            if span is None:
                # L'offset ne correspond pas à une frontière de token propre
                # (peut arriver si la tokenisation spaCy diffère légèrement
                # de la sélection manuelle dans l'outil de correction) --
                # on l'ignore plutôt que de planter tout l'exemple.
                skipped += 1
                continue
            ents.append(span)
        doc.ents = ents
        db.add(doc)
    if skipped:
        print(f"  ({skipped} entités ignorées -- offset ne correspondant pas "
              f"à une frontière de token, généralement bornure imprécise)")
    return db


def main():
    data = json.loads(INPUT_JSON.read_text(encoding="utf-8"))
    random.shuffle(data)

    split_idx = int(len(data) * TRAIN_RATIO)
    train_data = data[:split_idx]
    test_data = data[split_idx:]

    print(f"Total: {len(data)} | Train: {len(train_data)} | Test: {len(test_data)}")

    print("Conversion train...")
    train_db = convertir(train_data)
    train_db.to_disk("ner_train.spacy")

    print("Conversion test...")
    test_db = convertir(test_data)
    test_db.to_disk("ner_test.spacy")

    print("\nFichiers écrits : ner_train.spacy, ner_test.spacy")


if __name__ == "__main__":
    main()