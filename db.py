"""Base de données des types de murs (SQLite persistante, modifiable)."""
import os
import sqlite3

# types fournis à la première création de la base
TYPES_PAR_DEFAUT = {
    "Cloison placo 72": [("Plaque de plâtre", 1.3), ("Laine minérale", 4.5), ("Plaque de plâtre", 1.3)],
    "Mur parpaing 20 enduit": [("Enduit extérieur", 2.0), ("Parpaing", 20.0), ("Enduit intérieur", 1.5)],
    "Mur parpaing 20 + isolation": [
        ("Enduit extérieur", 2.0), ("Parpaing", 20.0), ("Laine de verre", 10.0), ("Plaque de plâtre", 1.3)],
    "Mur brique 30": [("Enduit extérieur", 2.0), ("Brique monomur", 30.0), ("Enduit intérieur", 1.5)],
    "Mur béton armé 18": [("Béton armé", 18.0), ("Enduit intérieur", 1.0)],
}

_con = None


def init(chemin=":memory:"):
    """Ouvre (ou crée) la base ; la remplit avec les types par défaut si elle est neuve."""
    global _con
    if chemin != ":memory:":
        os.makedirs(os.path.dirname(chemin) or ".", exist_ok=True)
    _con = sqlite3.connect(chemin)
    _con.execute("PRAGMA foreign_keys = ON")
    _con.executescript("""
        CREATE TABLE IF NOT EXISTS type_mur (id INTEGER PRIMARY KEY, nom TEXT UNIQUE NOT NULL);
        CREATE TABLE IF NOT EXISTS couche (
            id INTEGER PRIMARY KEY,
            type_id INTEGER NOT NULL REFERENCES type_mur(id) ON DELETE CASCADE,
            ordre INTEGER, materiau TEXT NOT NULL, epaisseur_cm REAL NOT NULL);
    """)
    if not _con.execute("SELECT 1 FROM type_mur LIMIT 1").fetchone():
        for nom, cs in TYPES_PAR_DEFAUT.items():
            enregistrer_type(nom, cs)


def noms_types():
    return [r[0] for r in _con.execute("SELECT nom FROM type_mur ORDER BY nom COLLATE NOCASE")]


def couches(nom):
    """Retourne [(matériau, épaisseur_cm), ...] du type de mur."""
    return _con.execute(
        "SELECT materiau, epaisseur_cm FROM couche WHERE type_id=(SELECT id FROM type_mur WHERE nom=?) ORDER BY ordre",
        (nom,)).fetchall()


def epaisseur_totale(nom):
    return round(sum(e for _, e in couches(nom)), 2)


def description_couches(nom):
    return " | ".join(f"{m} {e:g} cm" for m, e in couches(nom))


def enregistrer_type(nom, liste_couches, ancien_nom=None):
    """Crée un type, ou le remplace (renommage possible via ancien_nom).

    Lève ValueError si les données sont invalides ou si le nom existe déjà.
    """
    nom = nom.strip()
    if not nom:
        raise ValueError("Le nom du type est obligatoire.")
    if not liste_couches:
        raise ValueError("Ajoutez au moins une couche.")
    for m, e in liste_couches:
        if not m.strip() or e <= 0:
            raise ValueError("Chaque couche nécessite un matériau et une épaisseur > 0.")
    with _con:
        row = _con.execute("SELECT id FROM type_mur WHERE nom=?", (ancien_nom,)).fetchone() if ancien_nom else None
        if nom != ancien_nom or row is None:
            if _con.execute("SELECT 1 FROM type_mur WHERE nom=?", (nom,)).fetchone():
                raise ValueError(f"Le type « {nom} » existe déjà.")
        if row is None:
            tid = _con.execute("INSERT INTO type_mur(nom) VALUES (?)", (nom,)).lastrowid
        else:
            tid = row[0]
            _con.execute("UPDATE type_mur SET nom=? WHERE id=?", (nom, tid))
            _con.execute("DELETE FROM couche WHERE type_id=?", (tid,))
        for i, (m, e) in enumerate(liste_couches):
            _con.execute("INSERT INTO couche(type_id, ordre, materiau, epaisseur_cm) VALUES (?,?,?,?)",
                         (tid, i, m.strip(), e))


def supprimer_type(nom):
    with _con:
        _con.execute("DELETE FROM type_mur WHERE nom=?", (nom,))
