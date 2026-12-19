# Merkezi Kimlik Doğrulama Servisi

OAuth2 / OpenID Connect ve JWT tabanlı, iki faktörlü doğrulama (TOTP) destekli merkezi giriş sistemi. Keycloak kimlik sağlayıcı olarak kullanılır; iki ayrı örnek uygulama tek oturumla (SSO) giriş yapar. Sistem Microsoft Azure üzerinde HTTPS ile çalışır.

> Bu README aynı zamanda **Bulut Bilişim dersi proje raporudur**.
>
> Hazırlayan: Esma Selin Sağlam-231118010 · Teslim: 16 Aralık 2026

**İçindekiler:** [1. Amaç](#1-amaç) · [2. Mimari](#2-mimari) · [3. Kurulum](#3-kurulum) · [4. Güvenlik](#4-güvenlik-ayarları) · [5. Testler](#5-testler) · [6. Sonuçlar](#6-sonuçlar) · [7. Demo videosu](#7-demo-videosu) · [8. Bulut kaynaklarının silinmesi](#8-bulut-kaynaklarının-silinmesi) · [9. Kaynakça](#9-kaynakça)

## 1. Amaç

### 1.1 Problem
Bir kurumda birden fazla web uygulaması olduğunda, her uygulamanın kendi kullanıcı tablosunu, şifre saklama kodunu ve giriş ekranını yazması yaygın bir durumdur. Bu yaklaşımın sorunları:

- Kullanıcı her uygulama için ayrı şifre hatırlamak zorunda kalır. Bu da aynı şifrenin her yerde kullanılmasına yol açar.
- Şifre saklama, kaba kuvvet koruması ve iki faktörlü doğrulama gibi güvenlik özellikleri her uygulamada yeniden ve çoğu zaman eksik yazılır.
- Bir kullanıcının erişimini kaldırmak, şifre politikasını değiştirmek veya 2FA'yı zorunlu kılmak her uygulamada ayrı ayrı yapılmalıdır.
- Uygulamalar kullanıcı şifrelerini görür. Bir uygulamadaki güvenlik açığı tüm şifreleri tehlikeye atabilir.

### 1.2 Çözüm: merkezi kimlik doğrulama
Kimlik doğrulama tek bir servise, **kimlik sağlayıcıya** (identity provider) taşınır. Uygulamalar kullanıcı şifresini hiç görmez. Kullanıcıyı kimlik sağlayıcıya yönlendirir, oradan imzalı bir jeton (JWT) alır ve yalnızca bu jetonun imzasını doğrular. Kullanıcı bir kez giriş yaptıktan sonra diğer uygulamalara şifre girmeden geçer (**SSO**, tek oturum). Bir uygulamadan çıkınca diğerlerinden de çıkar (**ortak çıkış**).

### 1.3 Hedefler
Ders dokümanındaki şartlara göre belirlenen hedefler:

1. Keycloak ile OAuth2 / OpenID Connect tabanlı merkezi bir kimlik doğrulama servisi kurmak.
2. Tüm kullanıcılar için Google Authenticator uyumlu **TOTP** ile iki faktörlü doğrulamayı zorunlu kılmak.
3. Keycloak'a bağlanan, **JWT doğrulayan** iki örnek web uygulaması yazmak.
4. **Tek oturumla iki farklı uygulamaya giriş (SSO)** ve ortak çıkışı göstermek.
5. Sistemi bir bulut sağlayıcısında (Azure for Students) **HTTPS** ile çalıştırmak. Bütçe uyarısı tanımlamak ve proje bitince kaynakları silmek.
6. Sistemin çalıştığını otomatik uçtan uca testlerle kanıtlamak.

### 1.4 Kapsam
- **Kapsam içi:** Tek realm, iki rol (`kullanici`, `yonetici`), iki demo kullanıcı, iki istemci uygulama, rol tabanlı bir sayfa, tek sanal makinede bulut kurulumu.
- **Kapsam dışı:** Yüksek erişilebilirlik (birden fazla sunucu), kurumsal dizin (LDAP/Active Directory) bağlantısı, sosyal giriş (Google/GitHub ile giriş), e-posta doğrulama ve şifre sıfırlama e-postaları.

### 1.5 Temel kavramlar

| Kavram | Kısaca |
|---|---|
| **OAuth 2.0** | Bir uygulamanın, kullanıcının şifresini görmeden onun adına yetki almasını sağlayan standart. |
| **OpenID Connect (OIDC)** | OAuth 2.0'ın üzerine "kullanıcı kim?" sorusunu cevaplayan kimlik katmanı. ID token ve kullanıcı bilgisi uç noktaları ekler. |
| **JWT (JSON Web Token)** | Kimlik sağlayıcının dijital olarak imzaladığı, içinde kullanıcı adı, roller ve geçerlilik süresi gibi bilgiler taşıyan metin. Uygulama imzayı kimlik sağlayıcının açık anahtarıyla (JWKS) doğrular. |
| **Authorization Code akışı** | Kullanıcı kimlik sağlayıcıda giriş yapar, uygulamaya yalnızca tek kullanımlık bir "kod" döner. Uygulama bu kodu arka kanaldan jetona çevirir. Jetonlar tarayıcı adres çubuğundan geçmez. |
| **PKCE** | Authorization Code akışında, çalınan bir kodun başkası tarafından jetona çevrilmesini engelleyen ek doğrulama. |
| **SSO (Single Sign-On)** | Bir kez giriş yapan kullanıcının diğer uygulamalara tekrar şifre girmeden geçmesi. |
| **TOTP** | Telefondaki uygulamanın, paylaşılan bir sır ve saat bilgisinden 30 saniyede bir ürettiği 6 haneli tek kullanımlık kod (RFC 6238). |
| **Realm** | Keycloak'ta kendi kullanıcıları, rolleri ve uygulamaları olan ayrı bir giriş alanı. |

### 1.6 Teknoloji seçimleri
- **Keycloak** (AWS Cognito yerine): Açık kaynaklıdır ve bir bulut sağlayıcısına bağlı değildir. Docker ile bilgisayarda ve buluttaki sanal makinede aynı şekilde çalışır. TOTP, SSO, roller ve ortak çıkış hazır gelir. Realm ayarları bir JSON dosyasında tutulduğu için kurulum tekrarlanabilir.
- **Azure for Students:** Kredi kartı istemez, öğrenci kredisi sunar, bütçe uyarısı tanımlanabilir.
- **Python + Flask + Authlib:** Kısa ve okunabilir kod, olgun bir OIDC istemci kütüphanesi. JWT doğrulaması için Authlib'in kullandığı `joserfc` kütüphanesi kullanıldı.
- **Caddy:** Let's Encrypt sertifikasını ek ayar yapmadan otomatik alır ve yeniler.
- **Docker Compose:** Tüm bileşenleri tek komutla, yerelde ve bulutta aynı şekilde başlatır.

## 2. Mimari
![Sistem mimarisi](docs/mimari.png)

_Şekil 1: Sistem mimarisi. Diyagram `docs/mimari_ciz.py` betiğiyle üretilir (`.venv/Scripts/python docs/mimari_ciz.py`, matplotlib gerekir)._

Bileşenler:
- **Keycloak 26.8**: kimlik sağlayıcı (OAuth2 / OIDC, JWT, TOTP, SSO)
- **PostgreSQL 17**: Keycloak veritabanı
- **Caddy** (yalnızca bulutta): ters vekil sunucu (reverse proxy). İnternetten gelen HTTPS isteklerini karşılar, Let's Encrypt sertifikasını otomatik alır ve isteği ilgili konteynere iletir. Dışarıya açık tek bileşen budur.
- **Uygulama A** (port 5001) ve **Uygulama B** (port 5002): Keycloak'a bağlanan örnek istemciler (Python + Flask + Authlib)

Uygulamaların çalışma şekli:
- Giriş, OpenID Connect **Authorization Code + PKCE** akışıyla yapılır. Kullanıcı şifresini ve TOTP kodunu uygulamaya değil, yalnızca Keycloak'a girer.
- Uygulama, Keycloak'tan aldığı **access token**'ı (JWT) Keycloak'un açık anahtarlarıyla (JWKS) doğrular: imza, `iss` (kim üretti), `azp` (hangi uygulama için) ve `exp` (süre). Doğrulama her korumalı sayfada tekrarlanır.
- Jetonlar tarayıcı çerezinde değil, uygulama sunucusunun belleğinde tutulur. Çerezde yalnızca rastgele bir oturum numarası bulunur.
- Access token'ın süresi (5 dk) dolunca uygulama kullanıcıyı Keycloak'a yönlendirir. Keycloak oturumu açıksa kullanıcı şifre girmeden anında geri döner (SSO).
- **Rol tabanlı yetkilendirme:** Uygulama B'deki `/yonetim` sayfasına yalnızca JWT'sinde `yonetici` rolü olan kullanıcı girebilir, diğerleri 403 alır.
- **Ortak çıkış (single logout):** Bir uygulamadan çıkınca kullanıcı Keycloak'un `end_session_endpoint` adresine yönlendirilir. Keycloak SSO oturumunu kapatır ve çıkış sayfasında diğer uygulamanın `/frontchannel-logout` adresini gizli bir iframe ile açar (*front-channel logout*). O uygulama da aynı Keycloak oturumuna (`sid`) ait yerel oturumu siler.

Depo yapısı:

```
docker-compose.yml          Yerel geliştirme: Keycloak (start-dev) + PostgreSQL
keycloak/proje-realm.json   Realm tanımı (roller, kullanıcılar, istemciler, TOTP politikası)
uygulama-a/, uygulama-b/    Flask uygulamaları
deploy/                     Bulut kurulumu: compose (Keycloak start + Caddy + gunicorn), Caddyfile, Dockerfile, hazirla.py
tests/                      Uçtan uca testler
docs/                       Mimari diyagram ve ekran görüntüleri
```

## 3. Kurulum

### 3.1 Yerel geliştirme ortamı

Gereksinim: Docker Desktop (veya Docker Engine + Compose), Python 3.

```bash
cp .env.example .env        # şifreleri düzenle
docker compose up -d
```

- Yönetim paneli: http://localhost:8080 (kullanıcı adı/şifre `.env` içinde)
- Realm: `proje` (ilk açılışta `keycloak/proje-realm.json` dosyasından otomatik yüklenir)
- Test kullanıcıları: `ayse` / `Test1234!` ve `mehmet` / `Test1234!`
- Kullanıcı hesap sayfası: http://localhost:8080/realms/proje/account

İlk girişte her kullanıcıdan Google Authenticator ile TOTP kurması istenir.

Örnek uygulamalar (iki ayrı terminalde, proje kökünden):

```bash
python -m venv .venv
.venv/Scripts/pip install -r requirements.txt     # Linux/macOS: .venv/bin/pip
.venv/Scripts/python uygulama-a/app.py            # http://localhost:5001
.venv/Scripts/python uygulama-b/app.py            # http://localhost:5002
```

Adresler `127.0.0.1` ile değil, `localhost` ile açılmalıdır, çünkü Keycloak'ta izin verilen yönlendirme adresleri `localhost` ile tanımlıdır.

Sıfırlamak için: `docker compose down -v`

### 3.2 Bulut kurulumu (Azure)

Sistem Azure for Students aboneliğinde tek bir Linux sanal makinede çalışır:

| Öğe | Değer |
|---|---|
| Sanal makine | `kimlik-vm`, Standard_B2ls_v2 (2 vCPU, 4 GB RAM), Ubuntu 24.04 LTS |
| Disk | Premium SSD (Premium_LRS) |
| Bölge | Denmark East (West Europe öğrenci hesabına kapalıydı) |
| Kaynak grubu | `kimlik-proje-rg` (proje bitince grup silinerek tüm kaynaklar kaldırılır) |
| Alan adı | `kimlik-proje-selin.denmarkeast.cloudapp.azure.com` (Azure genel IP'sine verilen ücretsiz DNS adı) |
| Açık portlar | 22 (SSH), 80 (sertifika doğrulama + HTTPS'e yönlendirme), 443 (Keycloak), 5001 (Uygulama A), 5002 (Uygulama B) |
| Maliyet önlemleri | `proje-butce` bütçe uyarısı (aylık 10 $). Sanal makine kullanılmadığında portaldan elle durduruluyor (otomatik kapatma bölge kısıtı nedeniyle kurulamadı). |

Adresler:
- Keycloak: https://kimlik-proje-selin.denmarkeast.cloudapp.azure.com
- Uygulama A: https://kimlik-proje-selin.denmarkeast.cloudapp.azure.com:5001
- Uygulama B: https://kimlik-proje-selin.denmarkeast.cloudapp.azure.com:5002

Yereldeki kurulumdan farkları (`deploy/` klasörü):
- **Caddy** ters vekil sunucusu (reverse proxy) olarak önde durur. Let's Encrypt'ten otomatik HTTPS sertifikası alır, sertifikayı kendisi yeniler ve aynı sertifikayı 443, 5001 ve 5002 portlarında kullanır. Diğer konteynerler dışarıya açık değildir.
- Keycloak üretim modunda çalışır (`start`; `KC_HOSTNAME`, `KC_PROXY_HEADERS=xforwarded`).
- Uygulamalar konteyner içinde **gunicorn** ile çalışır. Oturumlar bellekte tutulduğu için tek işçi süreci kullanılır.
- Uygulamalar Keycloak'a da aynı genel adresle (aynı issuer) ulaşır. Caddy'nin Docker ağındaki takma adı sayesinde bu istekler internete çıkmadan Caddy'ye gider.
- `deploy/hazirla.py`, yerel realm dosyasını buluta uyarlar: adresleri `https://` yapar, istemci sırlarını ve demo kullanıcı şifresini rastgele değerlerle değiştirir. Bu değerler yalnızca sunucudaki `deploy/.env` dosyasında durur ve depoya girmez.

Kurulum adımları (sunucuda):

```bash
sudo apt-get install -y docker.io docker-compose-v2
# proje dosyaları ~/BulutProje altına kopyalanır
python3 deploy/hazirla.py kimlik-proje-selin.denmarkeast.cloudapp.azure.com
cd deploy && sudo docker compose up -d --build
```

Demo kullanıcı şifresi ve Keycloak admin şifresi: sunucuda `cat ~/BulutProje/deploy/.env` (`DEMO_SIFRE`, `KC_ADMIN_PASSWORD`).

Sanal makine portaldan yeniden başlatıldığında konteynerler kendiliğinden açılır (`restart: unless-stopped`). Keycloak yaklaşık 1 dakika içinde hazır olur.

Test sonrası realm'i sıfırlamak için yalnızca veritabanı birimi silinir; sertifikaların durduğu `caddy_data` birimi korunur (Let's Encrypt aynı ad için haftada sınırlı sertifika verir):

```bash
sudo docker compose stop keycloak postgres && sudo docker compose rm -f keycloak postgres
sudo docker volume rm deploy_pgdata && sudo docker compose up -d
```

## 4. Güvenlik ayarları
- TOTP (6 hane, 30 sn, HmacSHA1) tüm yeni kullanıcılar için zorunlu
- İstemcilerde Authorization Code akışı + PKCE (S256) zorunlu, şifre ile doğrudan token alma kapalı
- Kaba kuvvet (brute force) koruması açık
- Access token ömrü 5 dakika, SSO oturumu 30 dakika boşta kalınca biter
- Bulutta tüm trafik HTTPS'tir (Let's Encrypt sertifikası, HTTP istekleri HTTPS'e yönlendirilir). Oturum çerezleri `Secure` işaretlidir. Bulutta istemci sırları, demo şifresi ve admin şifresi rastgele üretilir.
- Uygulamalar access token imzasını ve `iss`/`azp`/`exp` alanlarını doğrular. Ortak çıkış front-channel logout ile yapılır.
- `.env` ve gerçek şifreler depoya eklenmez. Realm dosyasındaki istemci sırları yalnızca yerel geliştirme içindir.

## 5. Testler

### 5.1 Yaklaşım
Sistem, bir tarayıcının yaptıklarını taklit eden iki uçtan uca test betiğiyle doğrulandı. Betikler Keycloak'un gerçek giriş formlarını doldurur ve TOTP kodunu Google Authenticator'ın kullandığı algoritmayla (RFC 6238) kendisi hesaplar. Böylece şifre, 2FA, jeton alma, SSO ve çıkış adımları insan müdahalesi olmadan, her değişiklikten sonra tekrar çalıştırılabilir.

| Betik | Kullanıcı | Ne test eder |
|---|---|---|
| `tests/sso_testi.py` | `ayse` | Doğrudan Keycloak üzerinden: şifre → zorunlu TOTP kurulumu → kodun jetona çevrilmesi (PKCE) → JWT içindeki roller → Uygulama B için şifresiz kod alma (SSO) |
| `tests/uygulama_testi.py` | `mehmet` | Çalışan uygulamalar üzerinden, gerçek kullanıcı yolculuğu (aşağıdaki 10 kontrol) |

### 5.2 `uygulama_testi.py` kontrolleri

| # | Kontrol | Neyi kanıtlar |
|---|---|---|
| 1 | A'nın `/giris` adresi Keycloak giriş sayfasına yönlendiriyor | Uygulama şifre sormuyor, kimlik doğrulama Keycloak'ta |
| 2 | Şifreden sonra TOTP kurulumu isteniyor | 2FA zorunlu |
| 3 | TOTP kodundan sonra A'nın profil sayfası açılıyor | Kod → jeton değişimi (PKCE ile) çalışıyor |
| 4 | Profilde doğrulanmış JWT ve `kullanici` rolü görünüyor | JWT imza ve içerik doğrulaması, roller |
| 5 | B'ye şifre ve TOTP sorulmadan giriliyor | **SSO** |
| 6 | B kendi jetonunu alıyor (`azp=uygulama-b`) | Her uygulama yalnızca kendisi için verilen jetonu kabul ediyor |
| 7 | `mehmet`, B'nin `/yonetim` sayfasında 403 alıyor | Rol tabanlı yetkilendirme |
| 8 | Keycloak çıkış sayfası B'ye çıkış bildirimi içeriyor | Front-channel logout yapılandırması |
| 9 | A'da oturum kapanıyor | Çıkış |
| 10 | B'de de oturum kapanıyor, Keycloak tekrar şifre istiyor | **Ortak çıkış** ve Keycloak SSO oturumunun kapanması |

### 5.3 Test ortamları
Aynı test üç ortamda çalıştırıldı:

1. **Yerel (HTTP):** Docker Desktop'ta Keycloak `start-dev`, uygulamalar Flask geliştirme sunucusunda.
2. **Yerel (HTTPS, buluta hazırlık):** `deploy/` kurulumu bilgisayarda çalıştırıldı (Keycloak `start` modu, gunicorn, Caddy'nin yerel sertifikası). Amaç, Azure'a geçmeden önce üretim ayarlarını denemekti.
3. **Azure (HTTPS):** Gerçek alan adı ve Let's Encrypt sertifikasıyla, internet üzerinden.

### 5.4 Testlerin çalıştırılması

```bash
# Yerel (Keycloak ve iki uygulama çalışırken, temiz realm üzerinde)
python tests/sso_testi.py
.venv/Scripts/python tests/uygulama_testi.py

# Azure'a karşı
DEMO_SIFRE=... A_URL=https://ALAN_ADI:5001 B_URL=https://ALAN_ADI:5002 KEYCLOAK_URL=https://ALAN_ADI \
  .venv/Scripts/python tests/uygulama_testi.py
```

Testler kullanıcıya bir TOTP sırrı kaydettiği için her çalıştırmadan önce realm'in temiz olması gerekir. Bunun için yerelde `docker compose down -v` kullanılır, bulutta ise [3.2](#32-bulut-kurulumu-azure)'deki veritabanı sıfırlama komutları.

## 6. Sonuçlar

### 6.1 Hedeflere ulaşma

| Hedef | Durum | Kanıt |
|---|---|---|
| Keycloak ile OAuth2 / OIDC kimlik doğrulama | Tamamlandı | `keycloak/proje-realm.json`, Şekil 1 |
| Zorunlu TOTP (Google Authenticator) | Tamamlandı | Test kontrolü 2, Şekil 3 |
| JWT doğrulayan iki örnek uygulama | Tamamlandı | `uygulama-a/app.py`, `uygulama-b/app.py`, kontrol 4 ve 6 |
| Tek oturumla iki uygulamaya giriş (SSO) | Tamamlandı | Kontrol 5, Şekil 5 |
| Ortak çıkış | Tamamlandı | Kontrol 8–10 |
| Rol tabanlı yetkilendirme (ek) | Tamamlandı | Kontrol 7, Şekil 6 |
| Bulutta HTTPS ile çalışma | Tamamlandı | Azure'da 10/10 test, Let's Encrypt sertifikası |
| Bütçe uyarısı | Tamamlandı | `proje-butce` (aylık 10 $), Şekil 7 |
| Kaynakların silinmesi | _Demo videosundan sonra yapılacak_ | [Bölüm 8](#8-bulut-kaynaklarının-silinmesi) |

### 6.2 Test sonuçları

| Test | Ortam | Sonuç |
|---|---|---|
| `tests/sso_testi.py` | Yerel (HTTP) | Geçti |
| `tests/uygulama_testi.py` | Yerel (HTTP) | 10/10 kontrol geçti |
| `tests/uygulama_testi.py` | Yerel (HTTPS, `deploy/` kurulumu) | 10/10 kontrol geçti |
| `tests/uygulama_testi.py` | Azure (HTTPS, internet üzerinden) | 10/10 kontrol geçti |

Ek olarak buluttaki kurulumda şunlar dışarıdan doğrulandı: sertifikanın Let's Encrypt tarafından verildiği (3 ay geçerli, Caddy tarafından otomatik yenilenir), issuer'ın `https://kimlik-proje-selin.denmarkeast.cloudapp.azure.com/realms/proje` olduğu, `http://` isteklerinin `https://`'e yönlendirildiği.

### 6.3 Kaynak kullanımı ve maliyet
Azure'daki sanal makinede ölçülen bellek kullanımı:

| Konteyner | Bellek |
|---|---|
| Keycloak | ~1,1 GB |
| PostgreSQL | ~54 MB |
| Uygulama A / B | ~47 MB (her biri) |
| Caddy | ~14 MB |
| **Sanal makine toplamı (işletim sistemi dahil)** | **~1,9 GB / 3,8 GB** |

Azure'un ücretsiz sunduğu sanal makine boyutlarında 1 GB RAM bulunur. Yerel ölçümde sistemin yaklaşık 1,45 GB kullandığı görüldüğü için 4 GB RAM'li **Standard_B2ls_v2** seçildi. Harcama öğrenci kredisinden düşer, kredi kartı kullanılmaz.

- Gerçekleşen toplam maliyet: _(Azure portalı → Cost Management → Cost analysis'ten, kaynaklar silinmeden önce eklenecek)_
- Bütçe uyarısı: `proje-butce`, aylık 10 $

### 6.4 Karşılaşılan sorunlar ve çözümler

| Sorun | Çözüm |
|---|---|
| Keycloak, PKCE parametresi olmadan gelen istekleri reddetti (`Missing parameter: code_challenge_method`). | Authlib'de `code_challenge_method=S256` ayarlandı. |
| İki uygulama aynı tarayıcıda `localhost` üzerinde çalışınca oturum çerezleri birbirini eziyordu. | Her uygulamaya ayrı çerez adı verildi (`oturum_a`, `oturum_b`). |
| Jetonları çerezde tutmak çerezin 4 KB sınırını aşma riski taşıyordu ve jetonları tarayıcıya açıyordu. | Jetonlar uygulama sunucusunun belleğinde tutuldu, çerezde yalnızca rastgele bir oturum numarası kaldı. |
| A'dan çıkınca Keycloak oturumu kapanıyor ama B'nin kendi oturumu açık kalıyordu. | Keycloak'ta **front-channel logout** açıldı. B, `/frontchannel-logout` adresine gelen bildirimle aynı Keycloak oturumuna (`sid`) ait oturumu siliyor. |
| Realm dosyasındaki değişiklikler Keycloak yeniden başlatılınca yüklenmedi. | `--import-realm` realm zaten varsa yükleme yapmaz. Veritabanı birimi silinerek (`docker compose down -v`) temiz içe aktarma yapıldı. |
| Python test istemcisi, Keycloak'un `Secure` işaretli çerezlerini HTTP üzerinden göndermedi ("Çerezler bulunamadı"). | Test betiğinde çerez politikası yalnızca yerel test için değiştirildi. Tarayıcılar `localhost`'ta bu sorunu yaşamaz. |
| Bulutta uygulamaların Keycloak'a genel adresle ulaşması gerekiyordu (SSO için issuer aynı olmalı). | Caddy'ye Docker ağında alan adıyla bir takma ad verildi. İstekler internete çıkmadan Caddy'ye gidiyor. |
| Ücretsiz sanal makine boyutlarındaki 1 GB RAM yetersizdi. | Bellek ölçüldü (~1,45 GB) ve 4 GB'lık Standard_B2ls_v2 seçildi. |
| West Europe bölgesi öğrenci hesabına kapalıydı. | Denmark East bölgesi kullanıldı. |
| Otomatik kapatma (auto-shutdown) bölge kısıtı nedeniyle kurulamadı. | Sanal makine kullanılmadığında portaldan elle durduruluyor. |
| Let's Encrypt aynı alan adı için haftada sınırlı sayıda sertifika veriyor. | Testten sonra sadece veritabanı birimi sıfırlanıyor, sertifikaların durduğu birim korunuyor. |

### 6.5 Sınırlamalar ve geliştirme önerileri
- **Tek sunucu:** Sanal makine kapanırsa tüm sistem durur. Üretimde Keycloak birden fazla örnekle (cluster) ve yönetilen bir veritabanıyla (ör. Azure Database for PostgreSQL) çalıştırılmalıdır.
- **Bellekte oturum:** Uygulama oturumları bellekte tutulduğu için her uygulama tek işçi süreciyle çalışıyor ve uygulama yeniden başlayınca oturumlar siliniyor. SSO sayesinde kullanıcı şifre girmeden yeniden giriş yapar, ama ölçeklemek için Redis gibi ortak bir oturum deposu gerekir.
- **Front-channel logout tarayıcıya bağlıdır:** Çıkış bildirimi tarayıcıdaki gizli iframe ile iletilir, tarayıcı engellerse diğer uygulama haberdar olmaz. Daha güvenilir yöntem, Keycloak'un uygulamaya doğrudan haber verdiği **back-channel logout**'tur.
- **Yönetim paneli internete açık:** Keycloak yönetim konsolu güçlü ve rastgele bir şifreyle korunuyor, ama üretimde yalnızca belirli IP adreslerinden veya VPN ile erişilebilir olmalıdır.
- **Demo kullanıcıları:** Kullanıcılar realm dosyasıyla oluşturuluyor. Gerçek kullanımda kullanıcılar kurumsal dizinden (LDAP/Active Directory) alınabilir.

### 6.6 Ekran görüntüleri
_(Ekran görüntüleri `docs/ekran/` klasörüne eklenecek ve aşağıdaki satırlar resim bağlantısıyla değiştirilecek.)_

- _Şekil 2: Keycloak giriş sayfası (Türkçe arayüz). `docs/ekran/01-giris.png`_
- _Şekil 3: İlk girişte zorunlu TOTP kurulumu (QR kod). `docs/ekran/02-totp-kurulum.png`_
- _Şekil 4: Uygulama A profil sayfası: kullanıcı, roller ve doğrulanmış JWT içeriği. `docs/ekran/03-uygulama-a-profil.png`_
- _Şekil 5: Uygulama B'ye şifresiz giriş (SSO), `azp: uygulama-b`. `docs/ekran/04-uygulama-b-sso.png`_
- _Şekil 6: `mehmet` için `/yonetim` sayfasında 403. `docs/ekran/05-yonetim-403.png`_
- _Şekil 7: Azure bütçe uyarısı `proje-butce`. `docs/ekran/06-butce.png`_
- _Şekil 8: Azure'da çalışan sanal makine ve tarayıcıda HTTPS kilit simgesi. `docs/ekran/07-azure-vm.png`_

### 6.7 Değerlendirme
Proje kapsamında Keycloak tabanlı merkezi bir kimlik doğrulama servisi kuruldu. Bu servis iki faktörlü doğrulamayı zorunlu kılıyor, iki ayrı uygulamaya tek oturumla giriş ve ortak çıkış sağlıyor ve Azure'da HTTPS ile çalışıyor. Uygulamalar kullanıcı şifresini hiç görmüyor, yalnızca imzası doğrulanmış JWT'lere güveniyor. Bütün akış otomatik testlerle üç ayrı ortamda doğrulandı. Böylece kimlik doğrulamanın uygulamalardan ayrılmasının güvenlik ve yönetim açısından sağladığı fayda, çalışan bir sistem üzerinde gösterilmiş oldu.

## 7. Demo videosu
_(Video linki eklenecek.)_

Videoda izlenecek sıra (8–10 dakika):

1. Projenin amacı ve mimari diyagram (Şekil 1)
2. Azure portalı: sanal makine, kaynak grubu, bütçe uyarısı
3. Uygulama A'ya giriş: Keycloak sayfası, şifre, TOTP kurulumu (telefonda Google Authenticator)
4. A'nın profil sayfasında JWT içeriği ve roller
5. Uygulama B'ye şifresiz geçiş (SSO)
6. `ayse` ile `/yonetim` sayfasına giriş, `mehmet` ile 403
7. A'dan çıkış ve B'nin de oturumunun kapanması (ortak çıkış)
8. Otomatik testin Azure'a karşı çalıştırılması (10/10)
9. Kaynakların silinmesi (veya silineceğinin gösterilmesi)

## 8. Bulut kaynaklarının silinmesi
_(Demo videosundan sonra yapılacak ve buraya tarih ile ekran görüntüsü eklenecek.)_

Azure portalında **Resource groups** → `kimlik-proje-rg` → **Delete resource group**. Silinecek kaynaklar: sanal makine, disk, ağ arabirimi, genel IP adresi, ağ güvenlik grubu ve sanal ağ. Bütçe uyarısı abonelik düzeyinde tanımlı olduğu için ayrıca silinmesi gerekmez, ancak istenirse **Budgets** sayfasından kaldırılabilir.

## 9. Kaynakça
- Keycloak belgeleri: https://www.keycloak.org/documentation
- RFC 6749: The OAuth 2.0 Authorization Framework
- OpenID Connect Core 1.0: https://openid.net/specs/openid-connect-core-1_0.html
- RFC 7519: JSON Web Token (JWT)
- RFC 7636: Proof Key for Code Exchange (PKCE)
- RFC 6238: TOTP: Time-Based One-Time Password Algorithm
- OpenID Connect Front-Channel Logout 1.0: https://openid.net/specs/openid-connect-frontchannel-1_0.html
- Authlib belgeleri: https://docs.authlib.org
- Caddy belgeleri: https://caddyserver.com/docs
