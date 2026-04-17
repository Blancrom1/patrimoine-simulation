# Simulation Patrimoniale

Comparaison de 3 stratégies d'investissement sur 45 ans (25→70 ans), via une app Streamlit interactive.

## Scénarios modélisés

| Scénario | Stratégie |
|----------|-----------|
| **A** | Achat d'un bien locatif + épargne bourse en parallèle |
| **B** | Achat résidence principale dès le départ |
| **C** | Bourse pure, puis achat résidence principale à un âge cible |

## Installation

```bash
# Cloner le repo
git clone https://github.com/TON_USERNAME/patrimoine-simulation.git
cd patrimoine-simulation

# Installer les dépendances
pip install -r requirements.txt

# Lancer l'app
streamlit run app.py
```

## Déploiement sur Streamlit Cloud

1. Pusher ce repo sur GitHub
2. Aller sur [share.streamlit.io](https://share.streamlit.io)
3. Connecter ton compte GitHub
4. Sélectionner ce repo → `app.py` → Deploy

## Hypothèses du modèle

- Crédit immobilier : 3,5%/an sur 20 ans, apport 20%
- Appréciation immo : appliquée dès la 1ère année de détention
- Portefeuille bourse (scén. C) : non utilisé comme apport
- Hors scope : fiscalité, frais de notaire, vacance locative, IFI
