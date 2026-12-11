"""
Moduł widoku (View) dla panelu kosmogramu w aplikacji astrologicznej.
Odpowiada za prezentację wyliczonych danych w tabelach (Treeview) oraz
generowanie graficznej reprezentacji horoskopu (koło astrologiczne na Canvas)
wraz z możliwością eksportu obrazu do formatu PNG.
"""

import tkinter as tk
from tkinter import ttk
import math
import time


class PanelKosmogramu(tk.Frame):
    """
    Klasa interfejsu graficznego wyświetlająca wyniki obliczeń astrologicznych.
    Zawiera trzy główne tabele (Planety, Domy, Aspekty) oraz moduł renderowania
    wektorowego wykresu kołowego.
    """

    def __init__(self, parent, on_back_callback):
        super().__init__(parent)
        self.on_back_callback = on_back_callback

        self.planety_dane = []
        self.domy_dane = []
        self.aspekty_dane = []

        self.setup_ui()

    def setup_ui(self):
        """
        Buduje układ (layout) okna, inicjalizuje tabele na dane oraz podpina
        przyciski nawigacyjne i generujące wykres.
        """
        lbl_tytul = tk.Label(self, text="Dane Kosmogramu", font=("Helvetica", 16, "bold"))
        lbl_tytul.pack(pady=10)

        ramka_gorna = tk.Frame(self)
        ramka_gorna.pack(fill=tk.BOTH, expand=True, padx=10, pady=5)

        ramka_planety = tk.LabelFrame(ramka_gorna, text="Pozycje Planet")
        ramka_planety.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=5, pady=5)
        self.tree_planety = self.stworz_tabele(ramka_planety, ["Ciało niebieskie", "Znak Zodiaku", "Długość [°]"])

        ramka_domy = tk.LabelFrame(ramka_gorna, text="Domy Astrologiczne i Osie")
        ramka_domy.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True, padx=5, pady=5)
        self.tree_domy = self.stworz_tabele(ramka_domy, ["Dom / Oś", "Znak Zodiaku", "Długość [°]"])

        ramka_dolna = tk.LabelFrame(self, text="Główne Aspekty")
        ramka_dolna.pack(fill=tk.BOTH, expand=True, padx=15, pady=5)
        self.tree_aspekty = self.stworz_tabele(ramka_dolna, ["Obiekt 1", "Aspekt", "Obiekt 2", "Orb (Odchylenie)"])

        panel_btn = tk.Frame(self)
        panel_btn.pack(side=tk.BOTTOM, fill=tk.X, padx=10, pady=10)

        btn_wroc = tk.Button(panel_btn, text="< Wróć do ustawień", command=self.on_back_callback,
                             font=("Helvetica", 10))
        btn_wroc.pack(side=tk.LEFT)

        btn_rysuj = tk.Button(panel_btn, text="Generuj Wykres (Wizualizacja)", command=self.pokaz_wykres, bg="#9C27B0",
                              fg="white", font=("Helvetica", 10, "bold"))
        btn_rysuj.pack(side=tk.RIGHT, padx=10)

    def sortuj_kolumne(self, tree, col, reverse):
        """
        Uniwersalna metoda sortująca dane w tabeli (Treeview) po kliknięciu w nagłówek.
        Automatycznie oczyszcza ciągi znaków z symboli stopni (° i ') przed
        konwersją na typ zmiennoprzecinkowy (float), zapewniając prawidłowe
        sortowanie matematyczne, a nie alfabetyczne.
        """
        # Pobranie danych z kolumny do posortowania
        dane = [(tree.set(k, col), k) for k in tree.get_children('')]

        def konwertuj_do_sortowania(wartosc):
            # Czyszczenie ze stopni i minut, aby móc sortować liczbowo
            czysta_wartosc = wartosc.replace('°', '').replace("'", '').strip()
            try:
                return float(czysta_wartosc.split()[0])
            except (ValueError, IndexError):
                return wartosc

        # Sortowanie (liczbowo lub alfabetycznie w zależności od zawartości)
        dane.sort(key=lambda t: konwertuj_do_sortowania(t[0]), reverse=reverse)

        # Przestawienie wierszy w Treeview
        for index, (val, k) in enumerate(dane):
            tree.move(k, '', index)

        # Zmiana kierunku sortowania przy następnym kliknięciu
        tree.heading(col, command=lambda _col=col: self.sortuj_kolumne(tree, _col, not reverse))

    def stworz_tabele(self, parent, naglowki):
        """Metoda pomocnicza generująca widget Treeview z paskiem przewijania."""
        scroll_y = ttk.Scrollbar(parent, orient=tk.VERTICAL)
        tree = ttk.Treeview(parent, yscrollcommand=scroll_y.set, show="headings")

        scroll_y.config(command=tree.yview)
        scroll_y.pack(side=tk.RIGHT, fill=tk.Y)
        tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        tree["columns"] = naglowki
        for naglowek in naglowki:
            # Podpięcie metody sortującej pod kliknięcie w nagłówek
            tree.heading(naglowek, text=naglowek, command=lambda _col=naglowek: self.sortuj_kolumne(tree, _col, False))
            tree.column(naglowek, anchor=tk.CENTER)

        return tree

    def zaladuj_dane(self, planety, domy, aspekty):
        """Czyści poprzednie widoki i ładuje nowe zestawy krotek wygenerowane przez silnik."""
        self.planety_dane = planety
        self.domy_dane = domy
        self.aspekty_dane = aspekty

        self.tree_planety.delete(*self.tree_planety.get_children())
        self.tree_domy.delete(*self.tree_domy.get_children())
        self.tree_aspekty.delete(*self.tree_aspekty.get_children())

        for p in planety: self.tree_planety.insert("", tk.END, values=p)
        for d in domy: self.tree_domy.insert("", tk.END, values=d)
        for a in aspekty: self.tree_aspekty.insert("", tk.END, values=a)

    def _wygeneruj_obraz_pil(self):
        """Renderuje kosmogram bezpośrednio do obiektu PIL.Image w pamięci (bez zrzutu ekranu)."""
        from PIL import Image, ImageDraw, ImageFont

        img = Image.new("RGB", (800, 800), "white")
        draw = ImageDraw.Draw(img)

        # Ładowanie czcionek systemowych Windows (obsługa polskich znaków i symboli zodiaku)
        def zaladuj_czcionke(nazwy, rozmiar):
            for nazwa in nazwy:
                try:
                    return ImageFont.truetype(nazwa, rozmiar)
                except Exception:
                    continue
            return ImageFont.load_default()

        font_znaki = zaladuj_czcionke(["seguisym.ttf", "arial.ttf"], 24)
        font_domy = zaladuj_czcionke(["arialbd.ttf", "arial.ttf"], 18)
        font_osie = zaladuj_czcionke(["arialbd.ttf", "arial.ttf"], 13)
        font_planety = zaladuj_czcionke(["arialbd.ttf", "arial.ttf"], 12)
        font_leg_tytul = zaladuj_czcionke(["arialbd.ttf", "arial.ttf"], 13)
        font_leg = zaladuj_czcionke(["arial.ttf"], 12)

        def rysuj_przerywana(x1, y1, x2, y2, fill="gray", width=1, dash=6):
            dlugosc = math.hypot(x2 - x1, y2 - y1)
            if dlugosc == 0:
                return
            kroki = int(dlugosc // dash)
            for k in range(0, kroki, 2):
                t1 = k / kroki
                t2 = min((k + 1) / kroki, 1.0)
                draw.line(
                    (x1 + (x2 - x1) * t1, y1 + (y2 - y1) * t1,
                     x1 + (x2 - x1) * t2, y1 + (y2 - y1) * t2),
                    fill=fill, width=width
                )

        cx, cy = 400, 400
        r_zew, r_wew, r_planety = 320, 240, 200

        asc_lon = 0.0
        for d in self.domy_dane:
            if "ASC" in d[0]:
                asc_lon = float(d[2].replace('°', ''))
                break

        def lon_na_xy(lon, promien):
            kat_rad = math.radians(asc_lon - lon + 180)
            return cx + promien * math.cos(kat_rad), cy + promien * math.sin(kat_rad)

        # Pierścień Znaków Zodiaku
        ZNAKI = ["♈", "♉", "♊", "♋", "♌", "♍", "♎", "♏", "♐", "♑", "♒", "♓"]
        for i in range(12):
            stopien = i * 30
            x_zew, y_zew = lon_na_xy(stopien, r_zew)
            x_wew, y_wew = lon_na_xy(stopien, r_wew)
            draw.line((x_wew, y_wew, x_zew, y_zew), fill="#e0e0e0", width=1)

            x_txt, y_txt = lon_na_xy(stopien + 15, r_zew - 40)
            draw.text((x_txt, y_txt), ZNAKI[i], fill="gray", font=font_znaki, anchor="mm")

        draw.ellipse((cx - r_zew, cy - r_zew, cx + r_zew, cy + r_zew), outline="black", width=2)
        draw.ellipse((cx - r_wew, cy - r_wew, cx + r_wew, cy + r_wew), outline="black", width=2)

        kordy, domy_kordy = {}, {}
        for p in self.planety_dane:
            kordy[p[0]] = float(p[2].replace('°', ''))

        for d in self.domy_dane:
            if not d[0]:
                continue
            wartosc = float(d[2].replace('°', ''))
            if "ASC" in d[0]: kordy["Ascendent"] = wartosc
            if "MC" in d[0]: kordy["Medium Coeli"] = wartosc
            if "DC" in d[0]: kordy["Descendant"] = wartosc
            if "IC" in d[0]: kordy["Imum Coeli"] = wartosc
            if d[0].startswith("Dom "):
                domy_kordy[int(d[0].replace("Dom ", ""))] = wartosc

        # Granice i numery domów
        for i in range(1, 13):
            if i in domy_kordy:
                lon = domy_kordy[i]
                if i not in [1, 4, 7, 10]:
                    x1, y1 = lon_na_xy(lon, 40)
                    x2, y2 = lon_na_xy(lon, r_wew)
                    rysuj_przerywana(x1, y1, x2, y2, fill="gray", width=1)

                nast_i = i + 1 if i < 12 else 1
                lon1, lon2 = domy_kordy[i], domy_kordy[nast_i]
                roznica = (lon2 - lon1) % 360
                mid_lon = (lon1 + roznica / 2) % 360
                txt_x, txt_y = lon_na_xy(mid_lon, 70)
                draw.text((txt_x, txt_y), str(i), fill="gray", font=font_domy, anchor="mm")

        # Osie ASC-DC i MC-IC
        if "Ascendent" in kordy and "Descendant" in kordy:
            x1, y1 = lon_na_xy(kordy["Ascendent"], r_wew)
            x2, y2 = lon_na_xy(kordy["Descendant"], r_wew)
            draw.line((x1, y1, x2, y2), fill="red", width=2)
            draw.text((x1 - 25, y1), "ASC", fill="red", font=font_osie, anchor="mm")
            draw.text((x2 + 25, y2), "DC", fill="red", font=font_osie, anchor="mm")

        if "Medium Coeli" in kordy and "Imum Coeli" in kordy:
            x1, y1 = lon_na_xy(kordy["Medium Coeli"], r_wew)
            x2, y2 = lon_na_xy(kordy["Imum Coeli"], r_wew)
            draw.line((x1, y1, x2, y2), fill="blue", width=2)
            draw.text((x1, y1 - 20), "MC", fill="blue", font=font_osie, anchor="mm")
            draw.text((x2, y2 + 20), "IC", fill="blue", font=font_osie, anchor="mm")

        # Aspekty
        kolory_aspektow = {
            "Koniunkcja": "black", "Trygon": "green", "Sekstyl": "cyan",
            "Kwadratura": "red", "Opozycja": "purple"
        }
        for nazwa1, aspekt, nazwa2, _ in self.aspekty_dane:
            if nazwa1 in kordy and nazwa2 in kordy:
                x1, y1 = lon_na_xy(kordy[nazwa1], r_planety - 15)
                x2, y2 = lon_na_xy(kordy[nazwa2], r_planety - 15)
                draw.line((x1, y1, x2, y2), fill=kolory_aspektow.get(aspekt, "gray"), width=1)

        # Planety
        for nazwa, dlugosc in kordy.items():
            if nazwa in ["Ascendent", "Descendant", "Medium Coeli", "Imum Coeli"]:
                continue
            x, y = lon_na_xy(dlugosc, r_planety)
            draw.ellipse((x - 4, y - 4, x + 4, y + 4), fill="black")

            txt_x, txt_y = lon_na_xy(dlugosc, r_planety + 20)
            skrot = nazwa[:3].upper() if "Węzeł" not in nazwa else ("WĘZ_N" if "Półn" in nazwa else "WĘZ_S")
            draw.text((txt_x, txt_y), skrot, fill="black", font=font_planety, anchor="mm")

        # Legenda
        legenda_x, legenda_y = 20, 20
        draw.text((legenda_x, legenda_y), "LEGENDA KOSMOGRAMU:", fill="black", font=font_leg_tytul, anchor="lm")
        legenda_y += 25

        elementy_legendy = [
            ("Koniunkcja (0°)", "black", 1, False),
            ("Sekstyl (60°)", "cyan", 1, False),
            ("Kwadratura (90°)", "red", 1, False),
            ("Trygon (120°)", "green", 1, False),
            ("Opozycja (180°)", "purple", 1, False),
            ("Oś ASC - DC", "red", 2, False),
            ("Oś MC - IC", "blue", 2, False),
            ("Granice domów", "gray", 1, True)
        ]
        for tekst, kolor, grubosc, przerywana in elementy_legendy:
            if przerywana:
                rysuj_przerywana(legenda_x, legenda_y, legenda_x + 30, legenda_y, fill=kolor, width=grubosc)
            else:
                draw.line((legenda_x, legenda_y, legenda_x + 30, legenda_y), fill=kolor, width=grubosc)
            draw.text((legenda_x + 40, legenda_y), tekst, fill="black", font=font_leg, anchor="lm")
            legenda_y += 20

        return img

    def pokaz_wykres(self):
        """Wyświetla wygenerowany w pamięci kosmogram i umożliwia jego zapis do PNG."""
        from tkinter import filedialog, messagebox
        from PIL import ImageTk

        okno = tk.Toplevel(self)
        okno.title("Wizualizacja Kosmogramu")
        okno.geometry("820x750")
        okno.configure(bg="#f0f0f0")

        # Generujemy obrazek RAZ w pamięci
        img_pil = self._wygeneruj_obraz_pil()
        img_tk = ImageTk.PhotoImage(img_pil)

        panel_zapisu = tk.Frame(okno, bg="#e0e0e0", pady=10)
        panel_zapisu.pack(side=tk.BOTTOM, fill=tk.X)

        def zapisz_obraz():
            plik = filedialog.asksaveasfilename(
                title="Zapisz kosmogram jako",
                defaultextension=".png",
                filetypes=[("Pliki PNG", "*.png")],
                initialfile="Kosmogram.png"
            )
            if not plik:
                return
            try:
                img_pil.save(plik, format="PNG")
                messagebox.showinfo("Sukces", "Kosmogram został pomyślnie zapisany!")
            except Exception as e:
                messagebox.showerror("Błąd zapisu", f"Nie udało się zapisać pliku:\n{e}")

        tk.Button(panel_zapisu, text="Zapisz kosmogram (PNG)", command=zapisz_obraz,
                  bg="#2196F3", fg="white", font=("Helvetica", 10, "bold"), padx=20).pack()

        ramka_wykresu = tk.Frame(okno, bg="white")
        ramka_wykresu.pack(side=tk.TOP, fill=tk.BOTH, expand=True)

        suwak_y = ttk.Scrollbar(ramka_wykresu, orient=tk.VERTICAL)
        suwak_y.pack(side=tk.RIGHT, fill=tk.Y)

        suwak_x = ttk.Scrollbar(ramka_wykresu, orient=tk.HORIZONTAL)
        suwak_x.pack(side=tk.BOTTOM, fill=tk.X)

        canvas = tk.Canvas(ramka_wykresu, bg="white", width=800, height=800, highlightthickness=0,
                           scrollregion=(0, 0, 800, 800),
                           yscrollcommand=suwak_y.set, xscrollcommand=suwak_x.set)
        canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        suwak_y.config(command=canvas.yview)
        suwak_x.config(command=canvas.xview)

        # Wklejamy gotowy obrazek na Canvas i trzymamy referencję, żeby garbage collector go nie usunął
        canvas.create_image(0, 0, anchor=tk.NW, image=img_tk)
        canvas.image = img_tk