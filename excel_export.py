import os
from openpyxl import Workbook
from openpyxl.styles import Font
import db

ENTETES = ["Étage", "Hauteur étage (m)", "Mur n°", "Type de mur", "Épaisseur (cm)", "Couches",
           "Longueur (m)", "Hauteur mur (m)", "Surface (m²)", "Volume (m³)"]


def ligne(etage, i, m):
    surf = m["longueur"] * m["hauteur"]
    ep = db.epaisseur_totale(m["type"])
    return [etage["nom"], etage["hauteur"], i, m["type"], ep, db.description_couches(m["type"]),
            m["longueur"], m["hauteur"], round(surf, 2), round(surf * ep / 100, 3)]


def _ecrire(ws, etages):
    ws.append(ENTETES)
    for c in ws[1]:
        c.font = Font(bold=True)
    for e in etages:
        for i, m in enumerate(e["murs"], 1):
            ws.append(ligne(e, i, m))
    n = ws.max_row
    ws.append(["TOTAL"] + [""] * 7 + [f"=SUM(I2:I{n})", f"=SUM(J2:J{n})"])
    for c in ws[ws.max_row]:
        c.font = Font(bold=True)
    for col in ws.columns:
        ws.column_dimensions[col[0].column_letter].width = max(12, min(60, max(len(str(c.value or "")) for c in col)))


def exporter_etage(etage, dossier):
    wb = Workbook()
    ws = wb.active
    ws.title = "Étage"
    _ecrire(ws, [etage])
    nom = "".join(c if c.isalnum() or c in "-_ " else "_" for c in etage["nom"]).strip() or "etage"
    chemin = os.path.join(dossier, f"releve_{nom}.xlsx")
    wb.save(chemin)
    return chemin


def exporter_global(etages, dossier):
    wb = Workbook()
    ws = wb.active
    ws.title = "Global"
    _ecrire(ws, etages)
    chemin = os.path.join(dossier, "releve_global.xlsx")
    wb.save(chemin)
    return chemin
