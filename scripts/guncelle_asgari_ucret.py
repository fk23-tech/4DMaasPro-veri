"""Bakanlığın asgari ücret sayfasından bu yılın ve (yayımlandıysa) gelecek yılın brüt/net tutarını JSON'a yazar.

JSON yapısı:
  asgariUcretler: {"2026": {"brut": .., "net": ..}, "2027": {..}}   -> uygulama seçili yıla göre kullanır
  yil / asgariBrut / asgariNet                                      -> içinde bulunulan yıl (eski sürümler için)
"""
import datetime as dt
import html.parser
import json
import re
import urllib.request
from pathlib import Path

SOURCE_URL = "https://www.csgb.gov.tr/tr/poco-pages/asgari-ucret/"
ROOT = Path(__file__).resolve().parents[1]
OUTPUTS = (
    ROOT / "asgari-ucret.json",
)
SAYI = r"([0-9][0-9.]*,[0-9]{2})"


class PageText(html.parser.HTMLParser):
    def __init__(self):
        super().__init__()
        self.parts = []

    def handle_starttag(self, tag, attrs):
        if tag.lower() in {"br", "p", "div", "tr", "td", "th", "h1", "h2", "h3", "h4", "li"}:
            self.parts.append(" ")

    def handle_data(self, data):
        self.parts.append(data)


def tutar(metin, desen):
    m = re.search(desen, metin, flags=re.IGNORECASE)
    if not m:
        raise ValueError("Resmî sayfada ücret değeri bulunamadı.")
    return float(m.group(1).replace(".", "").replace(",", "."))


def ayristir(metin, yil):
    """Yılın tam yıllık döneminden (brüt, net) döndürür; tutarı sayfada yoksa None.

    Bakanlık sayfada yalnızca en yeni yılın tablosunu tutar; eski yıllar için sadece dosya bağlantısı kalır.
    """
    metin = re.sub(r"\s+", " ", metin)
    donemler = list(re.finditer(rf"01[/.]01[/.]{yil}\s*[-–]\s*31[/.]12[/.]{yil}", metin))
    if not donemler:
        return None
    # Dönem başlığı sayfada birden çok kez geçebilir (menü, bağlantı, tablo); tutarların okunabildiği ilk yer alınır
    for donem in donemler:
        bolum = metin[donem.end():donem.end() + 5000]
        # Başka bir dönemin başlığında dur: bir yılın başlığından başka yılın tutarı okunmasın
        sonraki = re.search(r"\d{2}[/.]\d{2}[/.]\d{4}\s*[-–]\s*\d{2}[/.]\d{2}[/.]\d{4}", bolum)
        if sonraki:
            bolum = bolum[:sonraki.start()]
        try:
            brut = tutar(bolum, rf"ASGAR[İI]\s+ÜCRET\s+(?:\|\s*)?{SAYI}")
            net = tutar(bolum, rf"NET\s+ASGAR[İI]\s+ÜCRET\s+(?:\|\s*)?{SAYI}")
        except ValueError:
            continue
        # Sağlama: net, brütün %85'i olmalı (SGK %14 + işsizlik %1). Tutmazsa hiçbir şey yazılmaz.
        if brut <= 0 or abs(net - brut * 0.85) > 1:
            raise ValueError(f"{yil}: brüt {brut} ile net {net} uyuşmuyor; veri yazılmadı.")
        return brut, net
    return None


def uygula(data, bulunan, bu_yil):
    """Bulunan yılları ekler; üst düzey alanları içinde bulunulan yıla getirir."""
    ucretler = data.setdefault("asgariUcretler", {})
    if "yil" in data and str(data["yil"]) not in ucretler:
        ucretler[str(data["yil"])] = {"brut": data["asgariBrut"], "net": data["asgariNet"]}
    for yil, (brut, net) in bulunan.items():
        ucretler[str(yil)] = {"brut": brut, "net": net}
    data["asgariUcretler"] = dict(sorted(ucretler.items()))
    simdiki = ucretler.get(str(bu_yil))
    if simdiki:
        data.update(yil=bu_yil, gecerlilikBaslangic=f"{bu_yil}-01-01",
                    asgariBrut=simdiki["brut"], asgariNet=simdiki["net"], kaynak=SOURCE_URL)
    return data


def main():
    # Türkiye saati (UTC+3)
    bu_yil = dt.datetime.now(dt.timezone(dt.timedelta(hours=3))).year
    istek = urllib.request.Request(SOURCE_URL, headers={"User-Agent": "MaasPro-MinimumWageUpdater/1.0"})
    with urllib.request.urlopen(istek, timeout=30) as yanit:
        sayfa = yanit.read().decode("utf-8", errors="replace")
    parser = PageText()
    parser.feed(sayfa)
    metin = " ".join(parser.parts)

    bulunan = {}
    for yil in (bu_yil, bu_yil + 1):
        sonuc = ayristir(metin, yil)
        if sonuc is None:
            print(f"{yil} tutarı Bakanlık sayfasında yok.")
        else:
            bulunan[yil] = sonuc
            print(f"{yil}: brüt {sonuc[0]:.2f}, net {sonuc[1]:.2f}")

    data = json.loads(OUTPUTS[0].read_text(encoding="utf-8")) if OUTPUTS[0].exists() else {}
    encoded = json.dumps(uygula(data, bulunan, bu_yil), ensure_ascii=False, indent=2) + "\n"
    for output in OUTPUTS:
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text(encoded, encoding="utf-8")
    if str(bu_yil) not in data["asgariUcretler"]:
        raise SystemExit(f"{bu_yil} asgari ücreti bulunamadı; sayfayı kontrol edin.")


if __name__ == "__main__":
    main()
