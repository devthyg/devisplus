"""Relevé de murs - application Kivy (Windows / Android)."""
import os
from kivy.app import App
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.button import Button
from kivy.uix.label import Label
from kivy.uix.scrollview import ScrollView
from kivy.uix.screenmanager import ScreenManager, Screen
from kivy.uix.spinner import Spinner
from kivy.uix.textinput import TextInput
from kivy.metrics import dp

import db
import excel_export


def nombre(texte):
    try:
        v = float(texte.replace(",", ".").strip())
    except ValueError:
        return None
    return v if v > 0 else None


def champ(**kw):
    return TextInput(multiline=False, size_hint_y=None, height=dp(44), **kw)


class Page(Screen):
    titre = ""

    def __init__(self, app, **kw):
        super().__init__(**kw)
        self.app = app
        self.root_box = BoxLayout(orientation="vertical", padding=dp(12), spacing=dp(8))
        self.root_box.add_widget(Label(text=self.titre, font_size=dp(20), bold=True,
                                       size_hint_y=None, height=dp(40)))
        self.msg = Label(text="", color=(1, 0.4, 0.4, 1), size_hint_y=None, height=dp(30))
        self.add_widget(self.root_box)

    def erreur(self, t):
        self.msg.text = t


class PageEtage(Page):
    titre = "1. Étage"

    def __init__(self, app, **kw):
        super().__init__(app, **kw)
        b = self.root_box
        b.add_widget(Label(text="Nom de l'étage", size_hint_y=None, height=dp(30)))
        self.nom = champ()
        b.add_widget(self.nom)
        b.add_widget(Label(text="Hauteur de l'étage (m)", size_hint_y=None, height=dp(30)))
        self.hauteur = champ(input_filter="float")
        b.add_widget(self.hauteur)
        b.add_widget(self.msg)
        b.add_widget(BoxLayout())
        b.add_widget(Button(text="Gérer les types de murs", size_hint_y=None, height=dp(44),
                            on_release=lambda *_: self.app.ouvrir_types()))
        b.add_widget(Button(text="Suivant : murs", size_hint_y=None, height=dp(52), on_release=self.suivant))

    def reset(self):
        self.nom.text = self.hauteur.text = self.msg.text = ""

    def suivant(self, *_):
        h = nombre(self.hauteur.text)
        if not self.nom.text.strip() or h is None:
            return self.erreur("Entrez un nom et une hauteur valides.")
        self.app.etage = {"nom": self.nom.text.strip(), "hauteur": h, "murs": []}
        self.app.page("murs").demarrer()
        self.app.sm.current = "murs"


class PageMurs(Page):
    titre = "2. Murs"

    def __init__(self, app, **kw):
        super().__init__(app, **kw)
        b = self.root_box
        self.info = Label(size_hint_y=None, height=dp(30))
        b.add_widget(self.info)
        b.add_widget(Label(text="Type de mur", size_hint_y=None, height=dp(30)))
        self.type = Spinner(values=db.noms_types(), text=db.noms_types()[0], size_hint_y=None, height=dp(44))
        self.type.bind(text=lambda *_: self.maj_detail())
        b.add_widget(self.type)
        self.detail = Label(size_hint_y=None, height=dp(70), halign="center", valign="middle")
        self.detail.bind(size=lambda w, s: setattr(w, "text_size", (s[0], None)))
        b.add_widget(self.detail)
        b.add_widget(Label(text="Longueur (m)", size_hint_y=None, height=dp(30)))
        self.longueur = champ(input_filter="float")
        b.add_widget(self.longueur)
        b.add_widget(Label(text="Hauteur du mur (m)", size_hint_y=None, height=dp(30)))
        self.hauteur = champ(input_filter="float")
        b.add_widget(self.hauteur)
        b.add_widget(self.msg)
        b.add_widget(BoxLayout())
        b.add_widget(Button(text="Ajouter ce mur et en définir un autre", size_hint_y=None, height=dp(52),
                            on_release=lambda *_: self.ajouter()))
        b.add_widget(Button(text="Terminer : récapitulatif", size_hint_y=None, height=dp(52),
                            on_release=self.terminer))

    def demarrer(self):
        self.type.values = db.noms_types()
        self.type.text = self.type.values[0] if self.type.values else ""
        self.hauteur.text = f"{self.app.etage['hauteur']:g}"
        self.longueur.text = self.msg.text = ""
        self.maj_detail()
        self.maj_info()

    def maj_detail(self):
        t = self.type.text
        if not t:
            self.detail.text = "Aucun type de mur : créez-en un depuis la première page."
            return
        self.detail.text = f"Épaisseur totale : {db.epaisseur_totale(t):g} cm\n{db.description_couches(t)}"

    def maj_info(self):
        e = self.app.etage
        self.info.text = f"Étage : {e['nom']} - {len(e['murs'])} mur(s) saisi(s)"

    def ajouter(self):
        lg, h = nombre(self.longueur.text), nombre(self.hauteur.text)
        if not self.type.text:
            self.erreur("Aucun type de mur disponible.")
            return False
        if lg is None or h is None:
            self.erreur("Longueur et hauteur valides requises.")
            return False
        self.app.etage["murs"].append({"type": self.type.text, "longueur": lg, "hauteur": h})
        self.longueur.text = self.msg.text = ""
        self.maj_info()
        return True

    def terminer(self, *_):
        # un mur en cours de saisie est pris en compte
        if self.longueur.text.strip() and not self.ajouter():
            return
        if not self.app.etage["murs"]:
            return self.erreur("Ajoutez au moins un mur.")
        self.app.page("recap").afficher()
        self.app.sm.current = "recap"


class PageTypes(Page):
    titre = "Types de murs"

    def __init__(self, app, **kw):
        super().__init__(app, **kw)
        b = self.root_box
        self.liste = BoxLayout(orientation="vertical", size_hint_y=None, spacing=dp(4))
        self.liste.bind(minimum_height=self.liste.setter("height"))
        sv = ScrollView()
        sv.add_widget(self.liste)
        b.add_widget(sv)
        b.add_widget(Button(text="Nouveau type de mur", size_hint_y=None, height=dp(52),
                            on_release=lambda *_: self.editer(None)))
        b.add_widget(Button(text="Retour", size_hint_y=None, height=dp(52),
                            on_release=lambda *_: setattr(self.app.sm, "current", "etage")))

    def afficher(self):
        self.liste.clear_widgets()
        for nom in db.noms_types():
            self.liste.add_widget(Button(
                text=f"{nom}\n{db.epaisseur_totale(nom):g} cm - {db.description_couches(nom)}",
                size_hint_y=None, height=dp(64), halign="center",
                on_release=lambda _b, n=nom: self.editer(n)))

    def editer(self, nom):
        self.app.page("type_edit").charger(nom)
        self.app.sm.current = "type_edit"


class PageTypeEdit(Page):
    titre = "Modifier le type de mur"

    def __init__(self, app, **kw):
        super().__init__(app, **kw)
        b = self.root_box
        b.add_widget(Label(text="Nom du type", size_hint_y=None, height=dp(26)))
        self.nom = champ()
        b.add_widget(self.nom)
        b.add_widget(Label(text="Couches (matériau / épaisseur en cm)", size_hint_y=None, height=dp(26)))
        self.liste = BoxLayout(orientation="vertical", size_hint_y=None, spacing=dp(4))
        self.liste.bind(minimum_height=self.liste.setter("height"))
        sv = ScrollView()
        sv.add_widget(self.liste)
        b.add_widget(sv)
        b.add_widget(self.msg)
        b.add_widget(Button(text="+ Ajouter une couche", size_hint_y=None, height=dp(44),
                            on_release=lambda *_: self.ajouter_couche()))
        self.btn_sup = Button(text="Supprimer ce type", size_hint_y=None, height=dp(44),
                              on_release=self.supprimer)
        b.add_widget(self.btn_sup)
        b.add_widget(Button(text="Enregistrer", size_hint_y=None, height=dp(52), on_release=self.enregistrer))
        b.add_widget(Button(text="Annuler", size_hint_y=None, height=dp(44), on_release=self.retour))
        self.lignes = []
        self.ancien = None

    def charger(self, nom):
        self.ancien = nom
        self.msg.text = ""
        self.nom.text = nom or ""
        self.liste.clear_widgets()
        self.lignes = []
        for m, e in (db.couches(nom) if nom else [("", "")]):
            self.ajouter_couche(m, f"{e:g}" if e != "" else "")
        self.btn_sup.disabled = nom is None
        self.btn_sup.opacity = 0 if nom is None else 1

    def ajouter_couche(self, mat="", ep=""):
        ligne = BoxLayout(size_hint_y=None, height=dp(44), spacing=dp(4))
        m = TextInput(text=mat, hint_text="Matériau", multiline=False)
        e = TextInput(text=ep, hint_text="cm", multiline=False, input_filter="float", size_hint_x=0.3)
        x = Button(text="X", size_hint_x=0.15)
        entree = (ligne, m, e)
        x.bind(on_release=lambda *_: self.retirer(entree))
        for w in (m, e, x):
            ligne.add_widget(w)
        self.lignes.append(entree)
        self.liste.add_widget(ligne)

    def retirer(self, entree):
        self.lignes.remove(entree)
        self.liste.remove_widget(entree[0])

    def enregistrer(self, *_):
        couches = []
        for _l, m, e in self.lignes:
            v = nombre(e.text)
            if v is None:
                return self.erreur("Chaque couche nécessite une épaisseur > 0.")
            couches.append((m.text, v))
        try:
            db.enregistrer_type(self.nom.text, couches, self.ancien)
        except ValueError as ex:
            return self.erreur(str(ex))
        self.retour()

    def supprimer(self, *_):
        db.supprimer_type(self.ancien)
        self.retour()

    def retour(self, *_):
        self.app.ouvrir_types()


class PageRecap(Page):
    titre = "3. Récapitulatif de l'étage"

    def __init__(self, app, **kw):
        super().__init__(app, **kw)
        b = self.root_box
        self.liste = BoxLayout(orientation="vertical", size_hint_y=None, spacing=dp(4))
        self.liste.bind(minimum_height=self.liste.setter("height"))
        sv = ScrollView()
        sv.add_widget(self.liste)
        b.add_widget(sv)
        self.fichier = Label(size_hint_y=None, height=dp(50), halign="center")
        self.fichier.bind(size=lambda w, s: setattr(w, "text_size", (s[0], None)))
        b.add_widget(self.fichier)
        b.add_widget(self.msg)
        if hasattr(os, "startfile"):
            b.add_widget(Button(text="Ouvrir le dossier Excel", size_hint_y=None, height=dp(44),
                                on_release=app.ouvrir_dossier))
        b.add_widget(Button(text="Passer à l'étage suivant", size_hint_y=None, height=dp(52),
                            on_release=self.suivant))
        b.add_widget(Button(text="Terminer tous les étages", size_hint_y=None, height=dp(52),
                            on_release=self.finir))

    def afficher(self):
        e = self.app.etage
        self.liste.clear_widgets()
        self.msg.text = ""
        st = sv = 0
        for i, m in enumerate(e["murs"], 1):
            r = excel_export.ligne(e, i, m)
            st += r[8]
            sv += r[9]
            self.liste.add_widget(self._lbl(
                f"Étage {e['nom']} - Mur {i} : {m['type']}\n"
                f"ép. {r[4]:g} cm | L {m['longueur']:g} m x H {m['hauteur']:g} m | {r[8]:g} m² | {r[9]:g} m³"))
        self.liste.add_widget(self._lbl(f"TOTAL : {st:.2f} m² - {sv:.3f} m³", bold=True))
        try:
            p = excel_export.exporter_etage(e, self.app.dossier)
            self.fichier.text = f"Excel généré :\n{p}"
        except OSError as ex:
            self.fichier.text = ""
            self.erreur(f"Erreur Excel : {ex}")

    @staticmethod
    def _lbl(t, bold=False):
        l = Label(text=t, bold=bold, size_hint_y=None, height=dp(56), halign="left", valign="middle")
        l.bind(size=lambda w, s: setattr(w, "text_size", (s[0], None)))
        return l

    def valider(self):
        if self.app.etage not in self.app.etages:
            self.app.etages.append(self.app.etage)

    def suivant(self, *_):
        self.valider()
        self.app.page("etage").reset()
        self.app.sm.current = "etage"

    def finir(self, *_):
        self.valider()
        self.app.page("global").afficher()
        self.app.sm.current = "global"


class PageGlobal(PageRecap):
    titre = "4. Récapitulatif global"

    def __init__(self, app, **kw):
        Page.__init__(self, app, **kw)
        b = self.root_box
        self.liste = BoxLayout(orientation="vertical", size_hint_y=None, spacing=dp(4))
        self.liste.bind(minimum_height=self.liste.setter("height"))
        sv = ScrollView()
        sv.add_widget(self.liste)
        b.add_widget(sv)
        self.fichier = Label(size_hint_y=None, height=dp(50), halign="center")
        self.fichier.bind(size=lambda w, s: setattr(w, "text_size", (s[0], None)))
        b.add_widget(self.fichier)
        b.add_widget(self.msg)
        if hasattr(os, "startfile"):
            b.add_widget(Button(text="Ouvrir le dossier Excel", size_hint_y=None, height=dp(44),
                                on_release=app.ouvrir_dossier))
        b.add_widget(Button(text="Nouveau relevé", size_hint_y=None, height=dp(52), on_release=self.nouveau))

    def afficher(self):
        self.liste.clear_widgets()
        self.msg.text = ""
        tot_s = tot_v = 0
        for e in self.app.etages:
            s = v = 0
            for i, m in enumerate(e["murs"], 1):
                r = excel_export.ligne(e, i, m)
                s += r[8]
                v += r[9]
            tot_s += s
            tot_v += v
            self.liste.add_widget(self._lbl(
                f"Étage {e['nom']} (h {e['hauteur']:g} m) : {len(e['murs'])} mur(s) - {s:.2f} m² - {v:.3f} m³"))
        self.liste.add_widget(self._lbl(f"TOTAL GÉNÉRAL : {tot_s:.2f} m² - {tot_v:.3f} m³", bold=True))
        try:
            self.fichier.text = f"Excel global :\n{excel_export.exporter_global(self.app.etages, self.app.dossier)}"
        except OSError as ex:
            self.erreur(f"Erreur Excel : {ex}")

    def nouveau(self, *_):
        self.app.etages.clear()
        self.app.page("etage").reset()
        self.app.sm.current = "etage"


class ReleveApp(App):
    title = "Relevé de murs"

    def build(self):
        self.etages, self.etage = [], None
        self.dossier = self.user_data_dir
        try:  # Android : dossier Documents partagé si accessible
            from android.storage import primary_external_storage_path
            d = os.path.join(primary_external_storage_path(), "Documents", "Releve")
            os.makedirs(d, exist_ok=True)
            self.dossier = d
        except Exception:
            self.dossier = os.path.join(os.path.expanduser("~"), "Documents", "Releve")
            os.makedirs(self.dossier, exist_ok=True)
        db.init(os.path.join(self.user_data_dir, "types_murs.db"))
        self.sm = ScreenManager()
        for name, cls in (("etage", PageEtage), ("types", PageTypes), ("type_edit", PageTypeEdit),
                          ("murs", PageMurs), ("recap", PageRecap), ("global", PageGlobal)):
            self.sm.add_widget(cls(self, name=name))
        return self.sm

    def ouvrir_types(self):
        self.page("types").afficher()
        self.sm.current = "types"

    def ouvrir_dossier(self, *_):
        if hasattr(os, "startfile"):
            os.startfile(self.dossier)

    def page(self, name):
        return self.sm.get_screen(name)


if __name__ == "__main__":
    ReleveApp().run()
