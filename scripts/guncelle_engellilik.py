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


if __name__ == "__main__":
    print(metin()[:3000])
