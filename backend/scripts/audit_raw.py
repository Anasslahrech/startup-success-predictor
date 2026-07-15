import pandas as pd

df = pd.read_csv("startupma_raw.csv")
print("=== Valeurs uniques Chiffre d affaires ===")
print(df["Chiffre d'affaires"].value_counts())
print()
print("=== Valeurs uniques Effectif ===")
print(df["Effectif"].value_counts())
print()
print("=== Valeurs uniques Valorisation estimee ===")
print(df["Valorisation estimée"].value_counts())
print()
print("Lignes avec CA vide:", df["Chiffre d'affaires"].isna().sum())
print("Lignes avec Effectif vide:", df["Effectif"].isna().sum())
