import json
from pathlib import Path

path = Path("ner_annotations_corrigees.json")
if not path.exists():
    # Si le fichier a été téléchargé ailleurs (ex: Téléchargements), adapte ce chemin
    print("Fichier non trouvé ici -- vérifie le chemin")
else:
    data = json.loads(path.read_text(encoding="utf-8"))
    print("Nombre de pitchs:", len(data))

    par_label = {}
    total_entites = 0
    vides = 0
    for item in data:
        if not item["entities"]:
            vides += 1
        for start, end, label in item["entities"]:
            par_label[label] = par_label.get(label, 0) + 1
            total_entites += 1

    print("Entités totales:", total_entites)
    print("Répartition:", par_label)
    print("Pitchs sans aucune entité:", vides)

    # Vérification d'intégrité : les offsets doivent rester valides
    erreurs = 0
    for item in data:
        text = item["text"]
        for start, end, label in item["entities"]:
            if start < 0 or end > len(text) or start >= end:
                erreurs += 1
    print("Offsets invalides détectés:", erreurs)
