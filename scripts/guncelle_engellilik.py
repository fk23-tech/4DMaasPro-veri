"""GİB'in engellilik indirimi belgesinden aylık tutarları okur (Gelir Vergisi Kanunu madde 31)."""
import io
import json
import re
import urllib.request
from pathlib import Path

from pypdf import PdfReader

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "asgari-ucret.json"
URL = ("https://cdn.gib.gov.tr/api/gibportal-file/file/getFileResources?objectKey="
       "arsiv%2Fyardim-kaynaklar%2Fyararli-bilgiler%2Fengellilik-indirimi-tutari.pdf")


def metin():
    istek = urllib.request.Request(URL, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(istek, timeout=30) as yanit:
        return "\n".join(s.extract_text() for s in PdfReader(io.BytesIO(yanit.read())).pages)


def ayristir(ham):
    """{"2026": [1., 2., 3. derece aylık tutar], ...}; belge beklenen yapıda değilse ValueError."""
    t = re.sub(r"\s+", " ", ham)
    yillar = re.findall(r"\b(20\d\d)\s*\(\d+\)", t.split("Derece")[0])
    satirlar = [
        [int(x.replace(".", "")) for x in s.split()]
        for s in re.findall(r"Derece Engelliler \([^)]*\)\s*((?:\d[\d.]*\s+)+)", t)
    ]
    if not yillar or len(satirlar) != 3 or any(len(s) != len(yillar) for s in satirlar):
        raise ValueError(f"Tablo okunamadı: yıllar {yillar}, satırlar {satirlar}")
    sonuc = {y: [s[i] for s in satirlar] for i, y in enumerate(yillar)}
    if any(not a > b > c > 0 for a, b, c in sonuc.values()):
        raise ValueError("Dereceler azalan sırada değil")
    return sonuc


def main():
    data = json.loads(OUTPUT.read_text(encoding="utf-8"))
    tutarlar = data.setdefault("engellilikIndirimi", {})
    for yil, liste in ayristir(metin()).items():
        if int(yil) >= 2026:
            tutarlar[yil] = liste
    print("Engellilik indirimi:", tutarlar)
    OUTPUT.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
