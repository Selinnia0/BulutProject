"""Sistem mimarisi diyagramını üretir: docs/mimari.png

Çalıştırma (proje kökünden):
  .venv/Scripts/pip install matplotlib      # bir kez (uygulamalar için gerekmez, requirements.txt'te yok)
  .venv/Scripts/python docs/mimari_ciz.py
"""
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch

CIKTI = Path(__file__).resolve().parent / "mimari.png"

fig, ax = plt.subplots(figsize=(16, 13.6))
ax.set_xlim(0, 160)
ax.set_ylim(-38, 100)
ax.axis("off")
plt.rcParams["font.family"] = "DejaVu Sans"  # Türkçe karakterleri destekler


def kutu(x, y, w, h, baslik, alt="", renk="#ffffff", kenar="#334155", yazi="#0f172a",
         cizgi="-", kalinlik=1.6, baslik_boyut=12, alt_boyut=9.5, baslik_ust=False):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.4,rounding_size=1.6",
                                facecolor=renk, edgecolor=kenar, linewidth=kalinlik, linestyle=cizgi))
    if baslik_ust:  # kapsayıcı kutular: başlık sol üstte
        ax.text(x + 1.5, y + h - 1.8, baslik, fontsize=baslik_boyut, fontweight="bold", color=yazi, va="top")
        if alt:
            ax.text(x + 1.5, y + h - 4.6, alt, fontsize=alt_boyut, color=yazi, va="top")
        return
    cx = x + w / 2
    if alt:
        ax.text(cx, y + h * 0.66, baslik, fontsize=baslik_boyut, fontweight="bold", color=yazi, ha="center", va="center")
        ax.text(cx, y + h * 0.30, alt, fontsize=alt_boyut, color=yazi, ha="center", va="center", linespacing=1.35)
    else:
        ax.text(cx, y + h / 2, baslik, fontsize=baslik_boyut, fontweight="bold", color=yazi, ha="center", va="center")


def ok(x1, y1, x2, y2, etiket="", renk="#334155", kesikli=False, iki_yon=False, egri=0.0,
       ex=0.0, ey=0.0, boyut=9, ha="center"):
    ax.add_patch(FancyArrowPatch((x1, y1), (x2, y2), arrowstyle="<|-|>" if iki_yon else "-|>",
                                 mutation_scale=16, color=renk, linewidth=1.8,
                                 linestyle=(0, (5, 3)) if kesikli else "-",
                                 connectionstyle=f"arc3,rad={egri}"))
    if etiket:
        ax.text((x1 + x2) / 2 + ex, (y1 + y2) / 2 + ey, etiket, fontsize=boyut, color=renk, ha=ha, va="center",
                bbox=dict(boxstyle="round,pad=0.25", facecolor="white", edgecolor="none", alpha=0.9))


# --- Başlık ---
ax.text(80, 98.5, "Merkezi Kimlik Doğrulama Servisi: Sistem Mimarisi", fontsize=19, fontweight="bold",
        ha="center", va="center", color="#0f172a")
ax.text(80, 95.3, "OAuth2 / OpenID Connect + JWT + TOTP (2FA) ile tek oturumla iki uygulamaya giriş (SSO)",
        fontsize=11.5, ha="center", va="center", color="#475569")

# --- Dış dünya (sol sütun) ---
ax.text(17, 88, "İnternet", fontsize=12, fontweight="bold", ha="center", color="#475569")
kutu(3, 62, 28, 20, "Kullanıcı tarayıcısı", "Uygulama A ve B'yi açar,\nşifre ve TOTP kodunu\nyalnızca Keycloak'a girer",
     renk="#f8fafc")
kutu(3, 34, 28, 16, "Telefon", "Google Authenticator\n30 sn'de bir 6 haneli kod (TOTP)", renk="#f8fafc")
kutu(3, 9, 28, 13, "Let's Encrypt", "ücretsiz HTTPS sertifikası\n(otomatik yenilenir)", renk="#f8fafc")

# --- Azure ---
kutu(38, 2, 119, 88, "Microsoft Azure (Azure for Students)",
     "Bölge: Denmark East  ·  Kaynak grubu: kimlik-proje-rg  ·  Bütçe uyarısı: proje-butce (10 $/ay)",
     renk="#eff6ff", kenar="#2563eb", yazi="#1e3a8a", baslik_ust=True, baslik_boyut=13, alt_boyut=10)
ax.text(97.5, 4.4, "Ağ güvenlik grubu (NSG): yalnızca 22 (SSH), 80, 443, 5001, 5002 açık  ·  "
        "DNS: kimlik-proje-selin.denmarkeast.cloudapp.azure.com", fontsize=9.5, ha="center", color="#1e3a8a")

kutu(41, 9, 113, 72, "Sanal makine: kimlik-vm",
     "Ubuntu 24.04 LTS  ·  Standard_B2ls_v2 (2 vCPU, 4 GB RAM)  ·  Premium SSD  ·  kullanılmadığında elle durdurulur",
     renk="#f1f5f9", kenar="#64748b", yazi="#0f172a", baslik_ust=True, baslik_boyut=12, alt_boyut=9.5)
kutu(44, 12, 107, 60, "Docker Compose (iç ağ: konteynerler dışarıya kapalı, sadece Caddy açık)", renk="#ffffff",
     kenar="#94a3b8", cizgi="--", yazi="#475569", baslik_ust=True, baslik_boyut=10.5, kalinlik=1.2)

kutu(47, 26, 22, 34, "Caddy", "ters vekil sunucu\n(reverse proxy)\n\nHTTPS sonlandırma\nLet's Encrypt\n\n"
     ":80  :443\n:5001  :5002", renk="#dcfce7", kenar="#15803d", yazi="#14532d")
kutu(84, 49, 34, 18, "Keycloak 26.8", "realm: proje  ·  start modu  ·  :8080\nOIDC · JWT imzalama · TOTP · SSO\n"
     "roller: kullanici, yonetici", renk="#ffedd5", kenar="#c2410c", yazi="#7c2d12")
kutu(128, 51, 20, 14, "PostgreSQL 17", "kullanıcılar,\nayarlar, oturumlar", renk="#e2e8f0", kenar="#475569")
kutu(84, 31, 30, 12, "Uygulama A", "Flask + Authlib + gunicorn  ·  :5001", renk="#dbeafe", kenar="#2563eb",
     yazi="#1e3a8a")
kutu(84, 15, 30, 12, "Uygulama B", "Flask + Authlib + gunicorn  ·  :5002\n/yonetim: sadece 'yonetici' rolü",
     renk="#ede9fe", kenar="#7c3aed", yazi="#4c1d95")
ax.text(132, 28, "Her iki uygulama:\n• access token (JWT) imzasını\n  JWKS ile doğrular\n  (iss, azp, exp)\n"
        "• jetonları sunucu\n  belleğinde tutar\n• /frontchannel-logout ile\n  ortak çıkışa katılır",
        fontsize=9, color="#334155", va="center", linespacing=1.3,
        bbox=dict(boxstyle="round,pad=0.6", facecolor="#f8fafc", edgecolor="#cbd5e1"))

# --- Oklar ---
ok(31.5, 72, 46.5, 52, "HTTPS\n443 / 5001 / 5002", renk="#0f172a", ex=1, ey=3)
ok(17, 50.5, 17, 61.5, "kullanıcı kodu\nokur ve girer", renk="#64748b", kesikli=True, ex=0.5, ha="left", boyut=8.5)
ok(31.5, 15.5, 46.5, 30, "sertifika\n(HTTP-01, port 80)", renk="#15803d", iki_yon=True, ex=2, ey=-3)
ok(69.5, 52, 83.5, 57, ":443 → :8080", renk="#c2410c", ey=2.2)
ok(69.5, 40, 83.5, 37, ":5001", renk="#2563eb", ey=2)
ok(69.5, 30, 83.5, 21, ":5002", renk="#7c3aed", ey=-2.5)
ok(118.5, 58, 127.5, 58, "JDBC", renk="#475569", ey=2)
ok(105, 43.6, 105, 48.4, "", renk="#c2410c", kesikli=True)
ok(114.6, 21, 116.5, 48.4, "", renk="#c2410c", kesikli=True, egri=0.18)
ax.text(119.5, 43.5, "arka kanal: kod → jeton (PKCE),\nJWKS anahtarları\n(aynı issuer, Caddy üzerinden)",
        fontsize=8.5, color="#c2410c", ha="left", va="center")

# --- Akış (altta) ---
ax.add_patch(FancyBboxPatch((3, -36), 154, 34, boxstyle="round,pad=0.4,rounding_size=1.6",
                            facecolor="#fffbeb", edgecolor="#d97706", linewidth=1.4))
ax.text(5, -4.6, "Giriş, SSO ve ortak çıkış akışı", fontsize=12.5, fontweight="bold", color="#78350f", va="center")
adimlar = [
    "Kullanıcı Uygulama A'yı açar. A, tarayıcıyı Keycloak'a yönlendirir (Authorization Code akışı + PKCE).",
    "Kullanıcı şifresini ve telefondaki TOTP kodunu yalnızca Keycloak'a girer. Keycloak bir SSO oturumu açar.",
    "Keycloak tarayıcıyı tek kullanımlık bir \"kod\" ile A'ya geri gönderir. A bu kodu arka kanaldan jetonlara "
    "(ID token + access token, JWT) çevirir.",
    "A, access token'ın imzasını Keycloak'un açık anahtarlarıyla (JWKS) doğrular, rolleri JWT'den okur.",
    "Kullanıcı Uygulama B'yi açar. Keycloak'ta oturum zaten açık olduğu için şifre ve TOTP sorulmaz (SSO); "
    "B kendi jetonunu alır.",
    "Çıkış: A, tarayıcıyı Keycloak'un çıkış adresine gönderir. Keycloak oturumu kapatır ve çıkış sayfasında "
    "B'nin /frontchannel-logout adresini açar; B de oturumunu siler.",
]
for i, metin in enumerate(adimlar):
    y = -9.4 - i * 4.4
    ax.add_patch(plt.Circle((7.2, y), 1.45, color="#d97706"))
    ax.text(7.2, y, str(i + 1), fontsize=10, fontweight="bold", color="white", ha="center", va="center")
    ax.text(10, y, metin, fontsize=10, color="#1f2937", va="center")

fig.savefig(CIKTI, dpi=130, bbox_inches="tight", facecolor="white")
print(f"{CIKTI} kaydedildi.")
