# Relevé de murs

Application Python avec interface graphique (Windows et Android) pour saisir le relevé des murs d'un bâtiment, étage par étage, et générer des feuilles Excel.

## Fonctionnement

L'application se compose de quatre écrans successifs :

1. **Étage** : saisie du nom de l'étage et de sa hauteur (m).
2. **Murs** : pour chaque mur, choix d'un type de mur dans la base interne (l'épaisseur totale et la composition en couches s'affichent), puis saisie de la longueur et de la hauteur (m). Le bouton « Ajouter ce mur » permet d'en définir autant que nécessaire.
3. **Récapitulatif de l'étage** : liste des murs de l'étage avec type, épaisseur, dimensions, surface (m²) et volume (m³). Un fichier Excel `releve_<étage>.xlsx` est généré. On peut alors passer à l'étage suivant (retour à l'écran 1) ou terminer.
4. **Récapitulatif global** : synthèse par étage et total général, avec génération de `releve_global.xlsx`.

### Calculs

- Surface = longueur × hauteur du mur
- Volume = surface × épaisseur totale du mur (somme des couches)

### Base de données des murs (modifiable)

`db.py` gère une base SQLite persistante (`types_murs.db`, dans le dossier de données de l'application). Elle est créée au premier lancement avec cinq types d'exemple (`TYPES_PAR_DEFAUT`). Chaque type est une liste de couches `(matériau, épaisseur en cm)` ; l'épaisseur du mur est la somme des couches.

Depuis la première page, le bouton **Gérer les types de murs** permet de :
- créer un type de mur ;
- modifier un type (nom, ajout, suppression ou changement de couches) ;
- supprimer un type.

Les modifications sont conservées d'un lancement à l'autre.

### Fichiers Excel

Colonnes : étage, hauteur d'étage, n° de mur, type, épaisseur, couches, longueur, hauteur, surface, volume, avec une ligne de total (formules `SUM`).

- Windows : `Documents\Releve`
- Android : `Documents/Releve` (stockage interne) si accessible, sinon le dossier de l'application

## Outils utilisés

- [Python 3](https://www.python.org/)
- [Kivy](https://kivy.org/) : interface graphique multiplateforme (Windows, Android)
- [openpyxl](https://openpyxl.readthedocs.io/) : création des fichiers Excel
- SQLite (module `sqlite3` de la bibliothèque standard) : base persistante des types de murs
- [Buildozer](https://buildozer.readthedocs.io/) : construction de l'APK Android

## Structure

| Fichier | Rôle |
|---|---|
| `main.py` | Interface Kivy et enchaînement des écrans |
| `db.py` | Base des types de murs et de leurs couches |
| `excel_export.py` | Génération des fichiers Excel |
| `buildozer.spec` | Configuration de build Android |
| `requirements.txt` | Dépendances Python |

## Installation et lancement

### Windows

```
pip install -r requirements.txt
python main.py
```

### Android

Sous Linux ou WSL :

```
pip install buildozer
buildozer android debug
```

L'APK est généré dans `bin/`.
