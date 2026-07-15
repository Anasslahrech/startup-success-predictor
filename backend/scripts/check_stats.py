import pandas as pd
import json

df = pd.read_csv('../data/startups.csv')

combos = sorted(set(df['secteur'] + '|' + df['ville']))

stats = {
    'budget_min': int(df['budget'].min()),
    'budget_max': int(df['budget'].max()),
    'budget_valeurs_connues': sorted(df['budget'].unique().tolist()),
    'taille_equipe_min': int(df['taille_equipe'].min()),
    'taille_equipe_max': int(df['taille_equipe'].max()),
    'taille_equipe_p95': int(df['taille_equipe'].quantile(0.95)),
    'combinaisons_secteur_ville': combos,
}

with open('distribution_stats.json', 'w', encoding='utf-8') as f:
    json.dump(stats, f, ensure_ascii=False, indent=2)

print('Ecrit dans distribution_stats.json')
print('Nb combinaisons secteur x ville distinctes:', len(combos))
print('p95 taille_equipe:', stats['taille_equipe_p95'])
