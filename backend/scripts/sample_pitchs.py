import pandas as pd
df = pd.read_csv("../data/startups.csv")
sample = df.sample(n=15, random_state=7)[["nom", "secteur", "ville", "pitch"]]
for _, r in sample.iterrows():
    print("---", r["nom"], "|", r["secteur"], "|", r["ville"], "---")
    print(r["pitch"])
    print()
