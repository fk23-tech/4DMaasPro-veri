"""GİB'in yıllık tarife PDF'inden ücret gelirleri dilimlerini okuyup JSON'a ekler.

vergiDilimleri          -> GİB'den okunan resmî tarife
vergiDilimleriBeklenen  -> resmî tarife çıkana kadar kullanılan, elle girilmiş beklenen tutarlar
Resmî tarife okununca o yılın beklenen kaydı silinir.
"""
import datetime as dt
import io
import json
import re
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUTPUTS = [ROOT / "asgari-ucret.json"]
URL = ("https://cdn.gib.gov.tr/api/gibportal-file/file/getFileResources?objectKey="
       "arsiv%2Fyardim-kaynaklar%2Fyararli-bilgiler%2Fgelir-vergisi-tarifeleri%2Fgelir-vergisi-tarifesi-{}.pdf")
SAYI = r"(\d{1,3}(?:\.\d{3})+)"


def ayristir(metin):
    """Dört dilim sınırını döndürür; metin beklenen yapıda değilse ValueError."""
    t = re.sub(r"\s+", " ", metin)

    def bul(desen):
        m = re.search(desen, t, re.IGNORECASE)
        if not m:
            raise ValueError(f"Desen bulunamadı: {desen}")
        return int(m.group(1).replace(".", ""))

    def tl(n):
        return re.escape(f"{n:,}".replace(",", "."))

    l1 = bul(SAYI + r"\s*TL\W{0,3}ye kadar")
    l2 = bul(SAYI + r"\s*TL\W{0,3}nin\s+" + tl(l1) + r"\s*TL")
    l3 = bul(r"ücret gelirlerinde\s+" + SAYI + r"\s*TL\W{0,3}nin\s+" + tl(l2) + r"\s*TL")
    l4 = bul(SAYI + r"\s*TL\W{0,3}den fazlas")
    if not l1 < l2 < l3 < l4:
        raise ValueError("Dilimler artan sırada değil")
    # Sağlama: tarifede yazan birikimli vergi, okunan sınırlarla uyuşmalı
    vergi2 = (l1 * 15 + (l2 - l1) * 20) // 100
    if not re.search(tl(vergi2) + r"\s*TL", t):
        raise ValueError("Birikimli vergi tutarı uyuşmuyor")
    return [l1, l2, l3, l4]


def indir(yil):
    from pypdf import PdfReader
    istek = urllib.request.Request(URL.format(yil), headers={"User-Agent": "Mozilla/5.0"})
    try:
        with urllib.request.urlopen(istek, timeout=30) as yanit:
            veri = yanit.read()
    except urllib.error.HTTPError as hata:
        if hata.code in (400, 404):   # GİB, olmayan dosya için 400 döndürüyor
            return None
        raise
    if not veri.startswith(b"%PDF"):
        return None
    return "\n".join(s.extract_text() or "" for s in PdfReader(io.BytesIO(veri)).pages)


def main():
    bugun = dt.datetime.now(dt.timezone(dt.timedelta(hours=3))).date()
    data = json.loads(OUTPUTS[0].read_text(encoding="utf-8"))
    resmi = data.setdefault("vergiDilimleri", {})
    beklenen = data.setdefault("vergiDilimleriBeklenen", {})
    hatalar = []
    for yil in (bugun.year, bugun.year + 1):
        try:
            metin = indir(yil)
            if metin is None:
                print(f"{yil} tarifesi GİB'de henüz yayımlanmamış.")
                continue
            resmi[str(yil)] = ayristir(metin)
            beklenen.pop(str(yil), None)
            print(f"{yil} resmî dilimleri: {resmi[str(yil)]}")
        except Exception as hata:
            hatalar.append(f"{yil} tarifesi okunamadı: {hata}")
    encoded = json.dumps(data, ensure_ascii=False, indent=2) + "\n"
    for output in OUTPUTS:
        output.write_text(encoded, encoding="utf-8")
    # 10 Ocak'tan sonra bu yılın resmî tarifesi hâlâ yoksa haftada bir (pazartesi) iş hata verir; GitHub e-posta atar.
    if str(bugun.year) not in resmi and (bugun.month > 1 or bugun.day >= 10) and bugun.weekday() == 0:
        hatalar.append(f"{bugun.year} resmî tarifesi hâlâ alınamadı; asgari-ucret.json dosyasını kontrol edin.")
    if hatalar:
        raise SystemExit("\n".join(hatalar))


if __name__ == "__main__":
    main()
