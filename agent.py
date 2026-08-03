"""Claude'a bağlı, araç (tool) kullanabilen basit bir AI agent.

Çalıştırmadan önce API anahtarını ortam değişkeni olarak ayarla:

    export ANTHROPIC_API_KEY="sk-ant-..."

Sonra:

    pip install -r requirements.txt
    python agent.py
"""

import ast
import datetime
import operator
from pathlib import Path

import anthropic
from anthropic import beta_tool

MODEL = "claude-opus-5"

# Dosya araçları yalnızca bu klasör içinde çalışabilir.
CALISMA_ALANI = Path(__file__).resolve().parent / "calisma_alani"

SISTEM_PROMPTU = (
    "Sen Barış'ın kişisel AI agent'ısın ve Türkçe konuşursun. "
    "Görev için gerektiğinde elindeki araçları kullanır, sonucu kısa ve net raporlarsın. "
    "Dosya araçların yalnızca calisma_alani/ klasörü içinde çalışır."
)


def _guvenli_yol(yol: str) -> Path:
    # Modelden gelen yol güvenilmez girdidir; çalışma alanının dışına
    # çıkmasına (.. veya mutlak yol ile) izin verme.
    CALISMA_ALANI.mkdir(exist_ok=True)
    tam_yol = (CALISMA_ALANI / yol).resolve()
    if not tam_yol.is_relative_to(CALISMA_ALANI):
        raise ValueError(f"calisma_alani/ dışına erişim engellendi: {yol}")
    return tam_yol


_OPERATORLER = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.FloorDiv: operator.floordiv,
    ast.Mod: operator.mod,
    ast.Pow: operator.pow,
    ast.USub: operator.neg,
    ast.UAdd: operator.pos,
}


def _hesapla(dugum: ast.AST) -> float:
    # eval() güvenli değil; yalnızca sayı ve aritmetik operatörlere izin veren
    # kısıtlı bir AST yorumlayıcısı kullanıyoruz.
    if isinstance(dugum, ast.Expression):
        return _hesapla(dugum.body)
    if isinstance(dugum, ast.Constant) and isinstance(dugum.value, (int, float)):
        return dugum.value
    if isinstance(dugum, ast.BinOp) and type(dugum.op) in _OPERATORLER:
        return _OPERATORLER[type(dugum.op)](_hesapla(dugum.left), _hesapla(dugum.right))
    if isinstance(dugum, ast.UnaryOp) and type(dugum.op) in _OPERATORLER:
        return _OPERATORLER[type(dugum.op)](_hesapla(dugum.operand))
    raise ValueError("Yalnızca sayılar ve aritmetik işlemler destekleniyor.")


@beta_tool
def hesap_makinesi(ifade: str) -> str:
    """Bir matematik ifadesini hesaplar (dört işlem, mod, üs alma).

    Args:
        ifade: Hesaplanacak ifade, örn. "(3 + 5) * 2 ** 4".
    """
    return str(_hesapla(ast.parse(ifade, mode="eval")))


@beta_tool
def dosya_yaz(yol: str, icerik: str) -> str:
    """calisma_alani/ klasörü içine bir metin dosyası yazar.

    Args:
        yol: calisma_alani/ içindeki göreli dosya yolu, örn. "notlar/plan.md".
        icerik: Dosyaya yazılacak metin.
    """
    tam_yol = _guvenli_yol(yol)
    tam_yol.parent.mkdir(parents=True, exist_ok=True)
    tam_yol.write_text(icerik, encoding="utf-8")
    return f"{tam_yol.relative_to(CALISMA_ALANI)} yazıldı ({len(icerik)} karakter)."


@beta_tool
def dosya_oku(yol: str) -> str:
    """calisma_alani/ klasörü içindeki bir metin dosyasını okur.

    Args:
        yol: calisma_alani/ içindeki göreli dosya yolu.
    """
    return _guvenli_yol(yol).read_text(encoding="utf-8")


@beta_tool
def dosya_listele() -> str:
    """calisma_alani/ klasöründeki tüm dosyaları listeler."""
    CALISMA_ALANI.mkdir(exist_ok=True)
    dosyalar = sorted(
        str(p.relative_to(CALISMA_ALANI)) for p in CALISMA_ALANI.rglob("*") if p.is_file()
    )
    return "\n".join(dosyalar) if dosyalar else "(klasör boş)"


@beta_tool
def simdiki_zaman() -> str:
    """Şu anki tarih ve saati döndürür."""
    return datetime.datetime.now().isoformat(sep=" ", timespec="seconds")


def main() -> None:
    client = anthropic.Anthropic()  # ANTHROPIC_API_KEY ortam değişkenini okur
    araclar = [hesap_makinesi, dosya_yaz, dosya_oku, dosya_listele, simdiki_zaman]
    gecmis = []

    print("AI agent hazır. Çıkmak için 'q' yaz.")
    while True:
        try:
            girdi = input("\nSen: ").strip()
        except (EOFError, KeyboardInterrupt):
            break
        if girdi.lower() in {"q", "quit", "exit", "çık", "cik"}:
            break
        if not girdi:
            continue

        gecmis.append({"role": "user", "content": girdi})

        # tool_runner agent döngüsünü yönetir: Claude araç çağırdıkça çalıştırır,
        # sonucu geri besler ve Claude bitirene kadar devam eder.
        runner = client.beta.messages.tool_runner(
            model=MODEL,
            max_tokens=16000,
            system=SISTEM_PROMPTU,
            tools=araclar,
            messages=gecmis,
        )
        for mesaj in runner:
            if mesaj.stop_reason == "refusal":
                print("\nAgent: (Bu isteği güvenlik nedeniyle yanıtlayamıyorum.)")
                break

            # Sohbet geçmişini kendimiz de tutuyoruz ki bir sonraki turda
            # runner'a tam geçmişi verebilelim.
            gecmis.append({"role": "assistant", "content": mesaj.content})
            arac_yaniti = runner.generate_tool_call_response()
            if arac_yaniti is not None:
                gecmis.append(arac_yaniti)

            for blok in mesaj.content:
                if blok.type == "tool_use":
                    print(f"  [araç çağrısı: {blok.name}]")
                elif blok.type == "text" and blok.text:
                    print(f"\nAgent: {blok.text}")


if __name__ == "__main__":
    main()
