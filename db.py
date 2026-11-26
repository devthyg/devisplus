"""Base de données interne des types de murs (SQLite)."""
import sqlite3

# nom -> liste de couches (matériau, épaisseur en cm), de l'extérieur vers l'intérieur
TYPES_MURS = {
    "Cloison placo 72": [("Plaque de plâtre", 1.3), ("Laine minérale", 4.5), ("Plaque de plâtre", 1.3)],
    "Mur parpaing 20 enduit": [("Enduit extérieur", 2.0), ("Parpaing", 20.0), ("Enduit intérieur", 1.5)],
    "Mur parpaing 20 + isolation": [
        ("Enduit extérieur", 2.0), ("Parpaing", 20.0), ("Laine de verre", 10.0), ("Plaque de plâtre", 1.3)],
    "Mur brique 30": [("Enduit extérieur", 2.0), ("Brique monomur", 30.0), ("Enduit intérieur", 1.5)],
    "Mur béton armé 18": [("Béton armé", 18.0), ("Enduit intérieur", 1.0)],
}


def connexion():
    con = sqlite3.connect(":memory:")
    con.executescript("""
        CREATE TABLE type_mur (id INTEGER PRIMARY KEY, nom TEXT UNIQUE);
        CREATE TABLE couche (id INTEGER PRIMARY KEY, type_id INTEGER REFERENCES type_mur(id),
                             ordre INTEGER, materiau TEXT, epaisseur_cm REAL);
    """)
    for nom, couches in TYPES_MURS.items():
        tid = con.execute("INSERT INTO type_mur(nom) VALUES (?)", (nom,)).lastrowid
        for i, (mat, ep) in enumerate(couches):
            con.execute("INSERT INTO couche(type_id, ordre, materiau, epaisseur_cm) VALUES (?,?,?,?)",
                        (tid, i, mat, ep))
    return con


_con = connexion()


def noms_types():
    return [r[0] for r in _con.execute("SELECT nom FROM type_mur ORDER BY id")]


def couches(nom):
    """Retourne [(matériau, épaisseur_cm), ...] du type de mur."""
    return _con.execute(
        "SELECT materiau, epaisseur_cm FROM couche WHERE type_id=(SELECT id FROM type_mur WHERE nom=?) ORDER BY ordre",
        (nom,)).fetchall()


def epaisseur_totale(nom):
    return round(sum(e for _, e in couches(nom)), 2)


def description_couches(nom):
    return " | ".join(f"{m} {e:g} cm" for m, e in couches(nom))
