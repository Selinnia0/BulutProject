"""Bulut kurulumu için iki dosya üretir:
  deploy/.env                     rastgele şifreler ve sırlar (git'e girmez, yalnızca ilk çalıştırmada oluşur)
  deploy/import/proje-realm.json  yerel realm dosyasının buluta uyarlanmış hâli (git'e girmez)

Kullanım (sunucuda, proje kökünden):  python3 deploy/hazirla.py ornek.westeurope.cloudapp.azure.com
Sonra:                              cd deploy && docker compose up -d --build
"""
import json
import secrets
import string
import sys
from pathlib import Path

KLASOR = Path(__file__).resolve().parent
KOK = KLASOR.parent
ENV = KLASOR / ".env"


def rastgele(uzunluk=24):
    return secrets.token_urlsafe(uzunluk)


def demo_sifresi():
    # Keycloak şifre kurallarına takılmasın diye büyük/küçük harf, rakam ve özel karakter içerir.
    harfler = string.ascii_letters + string.digits
    return "Demo-" + "".join(secrets.choice(harfler) for _ in range(10)) + "7!"


def env_oku():
    degerler = {}
    for satir in ENV.read_text(encoding="utf-8").splitlines():
        if "=" in satir and not satir.lstrip().startswith("#"):
            anahtar, deger = satir.split("=", 1)
            degerler[anahtar.strip()] = deger.strip()
    return degerler


def main():
    if not ENV.exists():
        if len(sys.argv) != 2:
            sys.exit("Kullanım: python3 deploy/hazirla.py ALAN_ADI   (örn. proje.westeurope.cloudapp.azure.com)")
        satirlar = {
            "ALAN_ADI": sys.argv[1].strip().removeprefix("https://").rstrip("/"),
            "KC_ADMIN_USER": "admin",
            "KC_ADMIN_PASSWORD": rastgele(),
            "DB_PASSWORD": rastgele(),
            "A_SIRRI": rastgele(32),
            "B_SIRRI": rastgele(32),
            "A_FLASK_ANAHTARI": rastgele(32),
            "B_FLASK_ANAHTARI": rastgele(32),
            "DEMO_SIFRE": demo_sifresi(),
        }
        ENV.write_text("".join(f"{k}={v}\n" for k, v in satirlar.items()), encoding="utf-8")
        ENV.chmod(0o600)  # yalnızca sahibi okuyabilsin
        print(f"{ENV} oluşturuldu (rastgele şifrelerle).")
    else:
        print(f"{ENV} zaten var, şifreler korunuyor.")

    env = env_oku()
    alan = env["ALAN_ADI"]
    metin = (KOK / "keycloak" / "proje-realm.json").read_text(encoding="utf-8")
    degisimler = {
        "http://localhost:5001": f"https://{alan}:5001",
        "http://localhost:5002": f"https://{alan}:5002",
        "uygulama-a-gelistirme-sirri": env["A_SIRRI"],
        "uygulama-b-gelistirme-sirri": env["B_SIRRI"],
        "Test1234!": env["DEMO_SIFRE"],
    }
    for eski, yeni in degisimler.items():
        if eski not in metin:
            sys.exit(f"HATA: realm dosyasında '{eski}' bulunamadı; hazirla.py güncellenmeli.")
        metin = metin.replace(eski, yeni)
    for kalan in ("http://localhost", "gelistirme-sirri", "Test1234!"):
        if kalan in metin:
            sys.exit(f"HATA: üretilen realm dosyasında hâlâ '{kalan}' var.")
    json.loads(metin)  # bozuk JSON üretmediğimizden emin ol

    hedef = KLASOR / "import" / "proje-realm.json"
    hedef.parent.mkdir(exist_ok=True)
    hedef.write_text(metin, encoding="utf-8")
    print(f"{hedef} üretildi.")
    print(f"\nKeycloak:   https://{alan}\nUygulama A: https://{alan}:5001\nUygulama B: https://{alan}:5002")
    print("Demo kullanıcı şifresi ve admin şifresi deploy/.env dosyasında (DEMO_SIFRE, KC_ADMIN_PASSWORD).")


if __name__ == "__main__":
    main()
