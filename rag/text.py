"""Tokenizasyon — Türkçe metinler için ayarlanmış.

İki Türkçe'ye özel detay var:

1. `str.lower()` Türkçe'de bozuk çalışır: "İSTANBUL".lower() -> "i̇stanbul"
   (araya birleşik nokta giriyor). Bunu manuel eşliyoruz.
2. Türkçe eklemeli bir dil: "modelin", "modeli", "modelden" hepsi "model".
   Tam bir stemmer yerine kaba bir kesme (truncation) kullanıyoruz — token
   5 harften uzunsa ilk 5 harfi de ayrı bir terim olarak indeksliyoruz.
   BM25 için bu ucuz numara Türkçe'de recall'u belirgin şekilde artırıyor.
"""

import re

_UPPER_TO_LOWER = str.maketrans("IİĞÜŞÖÇ", "ıiğüşöç")

# Unicode harf/rakam dışındaki her şey ayraç.
_SPLIT = re.compile(r"[^0-9a-zçğıöşü]+")

STEM_PREFIX = 5

# Aramaya katkısı olmayan, her belgede geçen kelimeler.
STOPWORDS = frozenset(
    """
    ve veya ile ama fakat ancak çünkü ki de da mi mı mu mü
    bir bu şu o bunu şunu onu bunun şunun onun
    için gibi kadar daha çok az en
    olan olarak olur oldu olmak var yok
    ne nasıl neden hangi kim
    ben sen biz siz onlar
    the a an and or of to in is are for on with
    """.split()
)


def normalize(text: str) -> str:
    """Türkçe-güvenli küçük harfe çevirme."""
    return text.translate(_UPPER_TO_LOWER).lower()


def tokenize(text: str) -> list[str]:
    """Metni BM25 terimlerine ayırır (kaba gövdeler dahil)."""
    terms: list[str] = []
    for raw in _SPLIT.split(normalize(text)):
        if len(raw) < 2 or raw in STOPWORDS:
            continue
        terms.append(raw)
        if len(raw) > STEM_PREFIX:
            terms.append(raw[:STEM_PREFIX])
    return terms
