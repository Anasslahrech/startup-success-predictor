import pandas as pd

df = pd.read_csv("startupma_raw.csv")

# Vérifier la corrélation valorisation / succès
VALEUR_MAP = {
    "Moins de 1 MDH": 500_000,
    "1 MDH - 10 MDH": 5_000_000,
    "10 MDH - 25 MDH": 17_500_000,
    "25 MDH - 50 MDH": 37_500_000,
    "50 MDH - 100 MDH": 75_000_000,
    "100 MDH - 200 MDH": 150_000_000,
}

# Simuler le label succes comme dans build_dataset.py
import re
CURRENT_YEAR = 2026

def map_succes(etat, creation):
    if not isinstance(etat, str): return None
    if etat.strip().lower() != "en activité": return 0
    try:
        age = CURRENT_YEAR - int(float(creation))
        return 1 if age >= 2 else 0
    except: return None

df["succes"] = df.apply(lambda r: map_succes(r["État de la Start-up"], r["Création"]), axis=1)
df["valorisation_num"] = df["Valorisation estimée"].map(VALEUR_MAP)

df_clean = df.dropna(subset=["succes", "valorisation_num"])
df_clean["succes"] = df_clean["succes"].astype(int)

print("Corrélation valorisation / succès:")
print(df_clean.groupby("Valorisation estimée")["succes"].agg(["mean", "count"]).sort_values("mean", ascending=False))
print()
print(f"Lignes avec valorisation mappable: {len(df_clean)} / {len(df)}")
