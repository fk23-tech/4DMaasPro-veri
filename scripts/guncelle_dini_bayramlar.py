"""Diyanet'in dinî günler listelerinden bayramların ilk günlerini okuyup JSON'a ekler.

diniBayramlar -> {"ramazan": ["2026-03-20", ...], "kurban": ["2026-05-27", ...]}
Tarihi sabit resmî tatiller (2429 sayılı Kanun) uygulamanın içindedir.
"""
import datetime as dt
import html
import json
import re
import time
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUTPUTS = [ROOT / "asgari-ucret.json"]
SITE = "https://vakithesaplama.diyanet.gov.tr/"
# Diyanet 2027 ve sonrasının listelerini ayrı numaralı sayfalarda tutuyor
SAYFA = {2027: 154, 2028: 185, 2029: 186, 2030: 187, 2031: 188, 2032: 189, 2033: 190, 2034: 191, 2035: 192}
AYLAR = ["ocak", "şubat", "mart", "nisan", "mayıs", "haziran", "temmuz", "ağustos", "eylül", "ekim", "kasım", "aralık"]


def kucuk(t):
    return t.replace("İ", "i").replace("I", "ı").lower()


def duz_metin(sayfa):
    t = re.sub(r"(?is)<(script|style).*?</\1>", " ", sayfa)
    t = html.unescape(re.sub(r"<[^>]+>", " ", t))
    return re.sub(r"[\s\-–./]+", " ", kucuk(t))


def ayristir(metin, yil, onceki=()):
    """O yılın (ramazan, kurban) bayramı ilk günlerini döndürür; tutarsızlıkta ValueError.

    onceki: önceki yılın Ramazan bayramları; Ramazan bayramı aralıkta olunca Kurban ertesi yıla düşer.
    """
    t = duz_metin(metin)

    def bul(gun, ay):
        desen = rf"(?<!\d)0?{gun}\s+{ay}\s+1[45]\d\d\s+(\d{{1,2}})\s+({'|'.join(AYLAR)})\s+{yil}(?!\d)"
        return [dt.date(yil, AYLAR.index(a) + 1, int(g)) for g, a in re.findall(desen, t)]

    def bayram(ilk, son, ay):
        gunler = sorted(set(bul(ilk, ay)))
        # Sağlama: bayramın son günü de listede ve doğru uzaklıkta olmalı (yıl sonuna taşan bayram hariç)
        for g in gunler:
            bitis = g + dt.timedelta(days=son - ilk)
            if bitis.year == yil and bitis not in bul(son, ay):
                raise ValueError(f"{g} bayramının son günü listeyle uyuşmuyor")
        return gunler

    ramazan = bayram(1, 3, "şevval")
    kurban = bayram(10, 13, "zilhicce")
    if not ramazan or not kurban:
        raise ValueError("Bayram satırları bulunamadı")
    if not any(66 <= (k - r).days <= 71 for r in [*onceki, *ramazan] for k in kurban):
        raise ValueError("Ramazan ve Kurban bayramı arası beklenen aralıkta değil")
    return ramazan, kurban


def indir(yil):
    adres = SITE + (f"icerik.php?icerik={SAYFA[yil]}" if yil in SAYFA else f"dinigunler.php?yil={yil}")
    istek = urllib.request.Request(adres, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(istek, timeout=30) as yanit:
        veri = yanit.read()
    try:
        return veri.decode("utf-8")
    except UnicodeDecodeError:
        return veri.decode("cp1254", "replace")


def main():
    bugun = dt.datetime.now(dt.timezone(dt.timedelta(hours=3))).date()
    data = json.loads(OUTPUTS[0].read_text(encoding="utf-8"))
    kayit = data.setdefault("diniBayramlar", {"ramazan": [], "kurban": []})
    hatalar = []
    for yil in range(bugun.year - 1, max(max(SAYFA), bugun.year + 1) + 1):
        var = all(any(g.startswith(str(yil)) for g in kayit[ad]) for ad in kayit)
        # Uzak yıllar bir kez okunur; bu yıl ve gelecek yıl her gün yeniden denetlenir
        if var and yil not in (bugun.year, bugun.year + 1):
            continue
        try:
            onceki = [dt.date.fromisoformat(g) for g in kayit["ramazan"] if g.startswith(str(yil - 1))]
            for ad, gunler in zip(("ramazan", "kurban"), ayristir(indir(yil), yil, onceki)):
                kalan = [g for g in kayit[ad] if not g.startswith(str(yil))]
                kayit[ad] = sorted(kalan + [g.isoformat() for g in gunler])
            print(yil, [g for ad in kayit for g in kayit[ad] if g.startswith(str(yil))])
        except Exception as hata:
            mesaj = f"{yil} dinî bayramları okunamadı: {hata}"
            print(mesaj)
            # Veri zaten varsa siteye bir gün ulaşılamaması sorun değildir
            if not var and yil <= bugun.year + 1:
                hatalar.append(mesaj)
        time.sleep(1)
    encoded = json.dumps(data, ensure_ascii=False, indent=2) + "\n"
    for output in OUTPUTS:
        output.write_text(encoded, encoding="utf-8")
    if hatalar:
        raise SystemExit("\n".join(hatalar))


if __name__ == "__main__":
    main()
