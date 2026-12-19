"""Uygulama A ve B için uçtan uca test: giriş + TOTP -> SSO -> rol kontrolü -> ortak çıkış.

Ön koşullar:
  - Keycloak çalışıyor (docker compose up -d) ve realm temiz (mehmet henüz TOTP kurmamış)
  - İki uygulama çalışıyor:  .venv/Scripts/python uygulama-a/app.py  ve  .venv/Scripts/python uygulama-b/app.py
Çalıştırma:  .venv/Scripts/python tests/uygulama_testi.py
Not: mehmet'e TOTP kaydeder; tekrar çalıştırmak için önce "docker compose down -v" ile sıfırla.
"""
import hashlib
import hmac
import html
import http.cookiejar
import os
import re
import struct
import sys
import time

import requests

# Bulutta denemek için: A_URL, B_URL, KEYCLOAK_URL ve DEMO_SIFRE ortam değişkenlerini ver.
A = os.environ.get("A_URL", "http://localhost:5001")
B = os.environ.get("B_URL", "http://localhost:5002")
KEYCLOAK = os.environ.get("KEYCLOAK_URL", "http://localhost:8080")
SIFRE = os.environ.get("DEMO_SIFRE", "Test1234!")


sys.stdout.reconfigure(encoding="utf-8")  # Windows konsolunda Türkçe karakterler bozulmasın

# Keycloak çerezleri "Secure" işaretli. Tarayıcılar localhost'ta bunları HTTP üzerinden de gönderir,
# Python ise göndermez. requests her istekte yeni bir çerez kutusu oluşturduğu için kuralı sınıf düzeyinde değiştiriyoruz.
http.cookiejar.DefaultCookiePolicy.return_ok_secure = lambda self, cookie, request: True

tarayici = requests.Session()
tarayici.trust_env = False  # sistem proxy ayarı localhost isteklerini bozmasın
tarayici.verify = os.environ.get("REQUESTS_CA_BUNDLE", True)  # özel sertifika otoritesi (yalnızca yerel HTTPS denemesi)

basarisiz = 0


def kontrol(aciklama, kosul, ayrinti=""):
    global basarisiz
    print(("[TAMAM] " if kosul else "[HATA ] ") + aciklama + ("" if kosul else f"  -> {ayrinti}"))
    if not kosul:
        basarisiz += 1


def totp(ham_sir):
    # Keycloak formundaki gizli totpSecret alanı ham sırdır (base32 değil): doğrudan HMAC anahtarı.
    h = hmac.new(ham_sir.encode(), struct.pack(">Q", int(time.time()) // 30), hashlib.sha1).digest()
    o = h[-1] & 15
    return "%06d" % ((struct.unpack(">I", h[o:o + 4])[0] & 0x7FFFFFFF) % 1000000)


def form_adresi(sayfa):
    return html.unescape(re.search(r'action="([^"]+)"', sayfa).group(1))


# 1) A'ya giriş: Keycloak giriş formu -> şifre -> TOTP kurulumu -> A'nın profil sayfası
r = tarayici.get(f"{A}/giris")
kontrol("A /giris Keycloak giriş sayfasına yönlendiriyor", r.url.startswith(KEYCLOAK + "/") and 'name="password"' in r.text, r.url)
r = tarayici.post(form_adresi(r.text), data={"username": "mehmet", "password": SIFRE})
kontrol("Şifreden sonra TOTP kurulumu isteniyor", 'name="totpSecret"' in r.text, r.text[:200])
sir = re.search(r'name="totpSecret"[^>]*value="([^"]+)"', r.text).group(1)
r = tarayici.post(form_adresi(r.text), data={"totp": totp(sir), "totpSecret": sir, "userLabel": "telefon"})
kontrol("TOTP sonrası A profil sayfası açıldı", r.url == f"{A}/profil" and "mehmet" in r.text, r.url)
kontrol("A profilinde doğrulanmış JWT ve 'kullanici' rolü var", '"azp": "uygulama-a"' in html.unescape(r.text) and "kullanici" in r.text)

# 2) SSO: B'ye giriş şifre/TOTP sormadan olmalı
r = tarayici.get(f"{B}/profil")
kontrol("B'ye şifre sormadan girildi (SSO)", r.url == f"{B}/profil" and "mehmet" in r.text and 'name="password"' not in r.text, r.url)
kontrol("B kendi jetonunu aldı (azp=uygulama-b)", '"azp": "uygulama-b"' in html.unescape(r.text))

# 3) Rol kontrolü: mehmet yonetici değil
r = tarayici.get(f"{B}/yonetim")
kontrol("mehmet B /yonetim sayfasına giremiyor (403)", r.status_code == 403, r.status_code)

# 4) Ortak çıkış: A'dan çık -> Keycloak çıkış sayfası B'nin frontchannel-logout adresini iframe ile açar
r = tarayici.get(f"{A}/cikis")
iframeler = [html.unescape(s) for s in re.findall(r'<iframe[^>]*src="([^"]+)"', r.text)]
kontrol("Keycloak çıkış sayfası B'ye çıkış bildirimi içeriyor", any(s.startswith(f"{B}/frontchannel-logout") for s in iframeler), iframeler or r.text[:300])
for adres in iframeler:  # gerçek tarayıcı bu iframe'leri kendisi açar
    tarayici.get(adres)

r = tarayici.get(f"{A}/", allow_redirects=False)
kontrol("A'da oturum kapandı", "Giriş yapılmadı" in r.text)
r = tarayici.get(f"{B}/profil")
kontrol("B'de de oturum kapandı, Keycloak tekrar şifre istiyor", 'name="password"' in r.text, r.url)

print("\nSONUÇ:", "TÜM KONTROLLER GEÇTİ" if basarisiz == 0 else f"{basarisiz} KONTROL BAŞARISIZ")
sys.exit(1 if basarisiz else 0)
