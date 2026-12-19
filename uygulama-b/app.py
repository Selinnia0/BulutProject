"""Uygulama B: Keycloak ile OpenID Connect (OIDC) girişi yapan örnek web uygulaması.

Çalıştırma (proje kökünden):  .venv/Scripts/python uygulama-b/app.py   ->  http://localhost:5002

Akış:
  /giris  -> Keycloak giriş sayfasına yönlendirir (Authorization Code + PKCE)
  /cb     -> Keycloak'tan dönen kodu jetonlarla (token) değiştirir, JWT'yi doğrular
  /profil -> korumalı sayfa: kullanıcı adı, roller ve doğrulanmış access token içeriği
  /yonetim -> sadece "yonetici" rolüne açık sayfa (rol tabanlı yetkilendirme örneği)
  /cikis  -> yerel oturumu siler, Keycloak oturumunu da kapatır (ortak çıkış)
  /frontchannel-logout -> başka uygulamadan çıkış yapılınca Keycloak bu adresi çağırır
"""
import json
import os
import secrets
import time
from urllib.parse import urlencode

import requests
from authlib.integrations.flask_client import OAuth, OAuthError
from flask import Flask, redirect, render_template_string, request, session
from joserfc import jwt
from joserfc.errors import JoseError
from joserfc.jwk import KeySet

# --- Ayarlar: yerelde varsayılanlar yeterli, bulutta ortam değişkenleriyle değiştirilir ---
AD = "Uygulama B"
RENK = "#7C3AED"
PORT = 5002
UYGULAMA_URL = os.environ.get("UYGULAMA_URL", f"http://localhost:{PORT}")
DIGER_AD = "Uygulama A"
DIGER_URL = os.environ.get("DIGER_UYGULAMA_URL", "http://localhost:5001")
ISSUER = os.environ.get("KEYCLOAK_ISSUER", "http://localhost:8080/realms/proje")
CLIENT_ID = os.environ.get("CLIENT_ID", "uygulama-b")
# Varsayılan sır yalnızca yerel geliştirme içindir; bulutta CLIENT_SECRET ortam değişkeni verilmeli.
CLIENT_SECRET = os.environ.get("CLIENT_SECRET", "uygulama-b-gelistirme-sirri")

app = Flask(__name__)
app.secret_key = os.environ.get("FLASK_SECRET_KEY") or secrets.token_hex(32)
# İki uygulama da "localhost" üzerinde: çerez adları farklı olmazsa birbirinin oturumunu ezer.
app.config["SESSION_COOKIE_NAME"] = "oturum_b"
# HTTPS üzerinde (bulutta) çerez yalnızca şifreli bağlantıda gönderilsin.
app.config["SESSION_COOKIE_SECURE"] = UYGULAMA_URL.startswith("https://")

oauth = OAuth(app)
keycloak = oauth.register(
    "keycloak",
    client_id=CLIENT_ID,
    client_secret=CLIENT_SECRET,
    server_metadata_url=f"{ISSUER}/.well-known/openid-configuration",
    client_kwargs={"scope": "openid profile email", "code_challenge_method": "S256"},
)

# Jetonlar tarayıcı çerezinde değil, sunucu belleğinde tutulur: hem çerezin 4 KB sınırı aşılmaz
# hem de jetonlar tarayıcıya hiç gitmez. Çerezde sadece rastgele bir "oturum_no" durur.
# Uygulama yeniden başlarsa bu sözlük boşalır; kullanıcı SSO sayesinde şifresiz tekrar girer.
OTURUMLAR = {}
_anahtarlar = None


def keycloak_anahtarlari(yenile=False):
    """Keycloak'un JWT imzalamakta kullandığı açık anahtarları (JWKS) indirir ve önbelleğe alır."""
    global _anahtarlar
    if _anahtarlar is None or yenile:
        jwks_uri = keycloak.load_server_metadata()["jwks_uri"]
        _anahtarlar = KeySet.import_key_set(requests.get(jwks_uri, timeout=5).json())
    return _anahtarlar


def access_token_dogrula(token):
    """Access token (JWT) imzasını ve içeriğini doğrular, içindeki bilgileri (claims) döndürür."""
    try:
        cozulmus = jwt.decode(token, keycloak_anahtarlari())
    except (JoseError, ValueError):
        # Keycloak anahtarını yenilemiş olabilir: bir kez taze anahtarlarla tekrar dene.
        cozulmus = jwt.decode(token, keycloak_anahtarlari(yenile=True))
    kurallar = jwt.JWTClaimsRegistry(
        iss={"essential": True, "value": ISSUER},  # bizim Keycloak'umuz mu üretti?
        azp={"essential": True, "value": CLIENT_ID},  # bu uygulama için mi verildi?
    )
    kurallar.validate(cozulmus.claims)  # exp (süre dolmuş mu?) de burada kontrol edilir
    return cozulmus.claims


def aktif_oturum():
    """Geçerli bir giriş varsa oturum kaydını, yoksa None döndürür."""
    no = session.get("oturum_no")
    kayit = OTURUMLAR.get(no)
    if not kayit:
        return None
    try:
        kayit["claims"] = access_token_dogrula(kayit["access_token"])
    except (JoseError, ValueError):
        # Jetonun süresi dolmuş (5 dk) ya da geçersiz: oturumu at, kullanıcı tekrar giriş yapsın.
        # Keycloak oturumu hâlâ açıksa bu "tekrar giriş" şifre sormadan anında olur (SSO).
        OTURUMLAR.pop(no, None)
        return None
    return kayit


SAYFA = """<!doctype html>
<html lang="tr"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{{ ad }}</title>
<style>
 :root{--vurgu:{{ renk }};
       --vurgu-15:color-mix(in srgb,var(--vurgu) 15%,transparent);
       --vurgu-acik:{{ {'#0066CC':'#60a5fa','#7C3AED':'#a78bfa'}.get(renk, renk) }};
       --yonetici:#C2410C;--metin:#f1f5f9;--soluk:#94a3b8;--cizgi:rgba(255,255,255,.10)}
 *{box-sizing:border-box}
 html{background:#0f172a}
 body{margin:0;min-height:100vh;font-family:"Inter","Segoe UI",system-ui,sans-serif;color:var(--metin);
      line-height:1.5;background:linear-gradient(160deg,#0f172a 0%,#1e293b 100%) fixed;
      padding:64px 20px 56px;position:relative;overflow-x:hidden}
 body::before,body::after{content:"";position:fixed;z-index:0;width:480px;height:480px;border-radius:50%;
      background:var(--vurgu);opacity:.22;filter:blur(120px);pointer-events:none}
 body::before{top:-180px;left:-160px}
 body::after{bottom:-200px;right:-160px}
 .ust,.kart{position:relative;z-index:1}
 .ust{text-align:center;margin-bottom:36px}
 .ust h1{margin:0;color:#fff;font-size:26px;font-weight:300;text-transform:uppercase;letter-spacing:.22em}
 .uygulama{display:inline-flex;align-items:center;justify-content:center;gap:8px;margin-top:8px;padding:6px 0;
      background:transparent;border:none;border-radius:0;color:#e2e8f0;
      font-size:17px;font-weight:500;letter-spacing:.04em;line-height:1}
 .uygulama::before{content:"";flex:none;width:10px;height:10px;border-radius:50%;background:var(--vurgu);
      box-shadow:0 0 8px var(--vurgu)}
 /* Koyu cam kart */
 .kart{max-width:960px;margin:0 auto;border-radius:0;overflow:hidden;border:none;box-shadow:none;
      background:rgba(15,23,42,.25);backdrop-filter:blur(8px);-webkit-backdrop-filter:blur(8px)}
 .kart::before{content:"";display:block;height:2px;background:linear-gradient(90deg,transparent,var(--vurgu),transparent)}
 .ic{padding:40px 44px}
 h2,h3{color:#f1f5f9}
 /* Kullanıcı */
 .kullanici{display:flex;align-items:center;gap:22px}
 .avatar{flex:none;width:76px;height:76px;border-radius:50%;font-size:32px;font-weight:400;
      display:flex;align-items:center;justify-content:center;
      background:transparent;border:2px solid var(--vurgu-acik);color:var(--vurgu-acik);
      box-shadow:0 0 12px color-mix(in srgb,var(--vurgu-acik) 25%,transparent)}
 .etiket{font-size:12px;font-weight:500;color:var(--soluk);text-transform:uppercase;letter-spacing:.08em}
 .kullanici h2{margin:2px 0 10px;font-size:26px;font-weight:600;line-height:1.2;word-break:break-all}
 .rozetler{font-size:14px;letter-spacing:.04em;line-height:1.6}
 .rozet{color:#94a3b8;font-weight:500}
 .rozet.yonetici{color:#60a5fa;font-weight:700}
 .ayirac{color:#475569;margin:0 6px}
 /* İstatistik kutuları */
 .bilgi{display:grid;grid-template-columns:repeat(auto-fit,minmax(200px,1fr));gap:14px;margin:32px 0}
 .kutu{display:flex;align-items:center;gap:14px;padding:12px 0;border:none;border-radius:0;background:transparent;
      border-bottom:1px solid rgba(96,165,250,.25);min-width:0}
 .ikon{flex:none;display:flex;align-items:center;justify-content:center;background:none;border-radius:0;color:var(--vurgu)}
 .ikon svg{width:20px;height:20px}
 .kutu .etiket{text-transform:none;letter-spacing:0;font-size:13px}
 .kutu b{display:block;font-size:18px;font-weight:600;line-height:1.3;color:var(--metin)}
 .kutu code{display:block;font:12px/1.4 Consolas,"Courier New",monospace;color:#cbd5e1;word-break:break-all}
 /* Düğmeler: sekme / bağlantı stili */
 .dugmeler{display:flex;flex-wrap:nowrap;gap:28px}
 .btn{display:inline-flex;align-items:center;justify-content:center;gap:8px;padding:10px 4px;white-space:nowrap;
      background:transparent;border:none;border-radius:0;border-bottom:2px solid rgba(96,165,250,.35);
      color:#cbd5e1;text-decoration:none;font-size:14px;font-weight:500;
      transition:color 200ms ease,border-color 200ms ease,box-shadow 200ms ease}
 .btn:hover,.btn:focus-visible{color:#e0f2fe;border-bottom-color:#60a5fa;box-shadow:0 6px 12px -6px #60a5fa;outline:none}
 .btn svg{width:16px;height:16px;flex:none}
 /* Giriş yapılmamış */
 .bos{text-align:center;padding:12px 0}
 .kilit{width:72px;height:72px;margin:0 auto 20px;border-radius:50%;display:flex;align-items:center;justify-content:center;
      background:var(--vurgu);color:#fff;box-shadow:0 0 0 8px var(--vurgu-15)}
 .kilit svg{width:32px;height:32px}
 .bos h2{margin:0 0 6px;font-size:24px;font-weight:600}
 .bos p{margin:0 0 28px;color:var(--soluk)}
 .bos .dugmeler{justify-content:center}
 /* Mesajlar */
 .uyari{padding:14px 18px;margin-bottom:28px;border-radius:0;font-size:14px;border:1px solid}
 .uyari a{display:inline-block;margin-top:6px;color:inherit;font-weight:600}
 .hata{background:rgba(220,38,38,.12);border-color:rgba(248,113,113,.35);color:#fca5a5}
 .tamam{background:rgba(34,197,94,.12);border-color:rgba(74,222,128,.35);color:#86efac}
 /* JWT */
 h3{margin:40px 0 12px;font-size:15px;font-weight:600}
 pre{margin:0;max-height:420px;overflow:auto;background:#0b1120;color:#e2e8f0;padding:18px 20px;border-radius:0;
      border:1px solid rgba(255,255,255,.06);font:13px/1.6 Consolas,"Courier New",monospace}
 @media (min-width:768px) and (max-width:1023px){
  .ic{padding:32px 28px}
  .dugmeler{gap:20px}
  .btn{font-size:13px}
 }
 @media (max-width:767px){
  .dugmeler{flex-direction:column;gap:8px}
 }
 @media (max-width:600px){
  body{padding:36px 12px 32px}
  .ust{margin-bottom:24px}
  .ust h1{font-size:18px;letter-spacing:.14em}
  .ic{padding:28px 20px}
  .kullanici{flex-direction:column;text-align:center;gap:14px}
 }
</style></head><body>
<header class="ust"><h1>Merkezi Kimlik Doğrulama</h1><br><span class="uygulama">{{ ad }}</span></header>
<main class="kart"><div class="ic">
{% if hata %}<div class="uyari hata">{{ hata }}<br><a href="/">Ana sayfaya dön</a></div>{% endif %}
{% if mesaj %}<div class="uyari tamam">{{ mesaj }}</div>{% endif %}
{% if kayit %}
  <div class="kullanici">
    <div class="avatar">{{ (kayit.kullanici or "?")[:1] | upper }}</div>
    <div>
      <div class="etiket">Giriş yapan kullanıcı</div>
      <h2>{{ kayit.kullanici }}</h2>
      <div class="rozetler">{% for rol in roller %}<span class="rozet{% if rol == 'yonetici' %} yonetici{% endif %}">{{ rol }}</span>{% if not loop.last %}<span class="ayirac">/</span>{% endif %}{% endfor %}</div>
    </div>
  </div>
  <div class="bilgi">
    <div class="kutu">
      <span class="ikon"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 2"/></svg></span>
      <div><span class="etiket">Access token'ın kalan süresi</span><b>{{ kalan }} sn</b></div>
    </div>
    {% if kayit.claims.sid %}<div class="kutu">
      <span class="ikon"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="8" cy="15" r="4"/><path d="M10.8 12.2 20 3M16 7l3 3M14 9l2 2"/></svg></span>
      <div style="min-width:0"><span class="etiket">Oturum (sid)</span><code>{{ kayit.claims.sid }}</code></div>
    </div>{% endif %}
  </div>
  <div class="dugmeler">
    <a class="btn" href="/profil">Profil</a>
    <a class="btn" href="/yonetim">Yönetim paneli (sadece yönetici)</a>
    <a class="btn cikis" href="/cikis"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M9 21H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h4"/><path d="M16 17l5-5-5-5"/><path d="M21 12H9"/></svg>Çıkış (tüm uygulamalardan)</a>
    <a class="btn ikincil" href="{{ diger_url }}/profil">{{ diger_ad }}'ye git &rarr;</a>
  </div>
{% else %}
  <div class="bos">
    <div class="kilit"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><rect x="4" y="11" width="16" height="10" rx="2"/><path d="M8 11V7a4 4 0 0 1 8 0v4"/></svg></div>
    <h2>Giriş yapılmadı</h2>
    <p>Devam etmek için merkezi kimlik doğrulama ile giriş yapın</p>
    <div class="dugmeler">
      <a class="btn" href="/giris">Keycloak ile giriş yap</a>
      <a class="btn ikincil" href="{{ diger_url }}/profil">{{ diger_ad }}'ye git &rarr;</a>
    </div>
  </div>
{% endif %}
{% if jeton %}
  <h3>Doğrulanmış access token içeriği (JWT)</h3>
  <pre>{{ jeton }}</pre>
{% endif %}
</div></main>
</body></html>"""


def sayfa(kayit=None, jeton_goster=False, **ek):
    claims = kayit["claims"] if kayit else {}
    return render_template_string(
        SAYFA, ad=AD, renk=RENK, diger_ad=DIGER_AD, diger_url=DIGER_URL, kayit=kayit,
        roller=claims.get("realm_access", {}).get("roles", []),
        kalan=max(0, int(claims.get("exp", 0) - time.time())),
        jeton=json.dumps(claims, indent=2, ensure_ascii=False) if jeton_goster else None,
        **ek,
    )


@app.route("/")
def anasayfa():
    return sayfa(aktif_oturum())


@app.route("/giris")
def giris():
    # Authlib burada "state", "nonce" ve PKCE için "code_verifier" üretip oturuma koyar.
    return keycloak.authorize_redirect(f"{UYGULAMA_URL}/cb")


@app.route("/cb")
def geri_donus():
    try:
        # Kodu jetonlarla değiştirir; ID token'ın imzasını, issuer'ını ve nonce'unu doğrular.
        token = keycloak.authorize_access_token()
        claims = access_token_dogrula(token["access_token"])
    except (OAuthError, JoseError, ValueError) as e:
        return sayfa(hata=f"Giriş başarısız: {e}"), 400

    kimlik = token["userinfo"]  # doğrulanmış ID token içeriği
    no = secrets.token_urlsafe(24)
    OTURUMLAR[no] = {
        "kullanici": kimlik.get("preferred_username"),
        "sid": kimlik.get("sid"),  # Keycloak oturum numarası: ortak çıkışta kullanılır
        "access_token": token["access_token"],
        "id_token": token["id_token"],
        "claims": claims,
    }
    session["oturum_no"] = no
    return redirect("/profil")


@app.route("/profil")
def profil():
    kayit = aktif_oturum()
    if not kayit:
        return redirect("/giris")
    return sayfa(kayit, jeton_goster=True)


@app.route("/yonetim")
def yonetim():
    """Rol tabanlı yetkilendirme: sadece JWT'sinde "yonetici" rolü olanlar girebilir."""
    kayit = aktif_oturum()
    if not kayit:
        return redirect("/giris")
    if "yonetici" not in kayit["claims"].get("realm_access", {}).get("roles", []):
        return sayfa(kayit, hata="Erişim reddedildi (403): bu sayfa için 'yonetici' rolü gerekli."), 403
    return sayfa(kayit, mesaj="Yönetim paneline hoş geldin: 'yonetici' rolün JWT içinde doğrulandı.")


@app.route("/cikis")
def cikis():
    kayit = OTURUMLAR.pop(session.pop("oturum_no", None), None)
    session.clear()
    if not kayit:
        return redirect("/")
    # Keycloak'ta da çıkış: SSO oturumu kapanır, Keycloak diğer uygulamalara da haber verir.
    bitis = keycloak.load_server_metadata()["end_session_endpoint"]
    parametreler = {
        "id_token_hint": kayit["id_token"],  # "kim çıkıyor" bilgisi; Keycloak onay sormaz
        "post_logout_redirect_uri": f"{UYGULAMA_URL}/",
        "client_id": CLIENT_ID,
    }
    return redirect(f"{bitis}?{urlencode(parametreler)}")


@app.route("/frontchannel-logout")
def frontchannel_cikis():
    """Başka bir uygulamadan çıkış yapılınca Keycloak bu adresi tarayıcıda gizli bir iframe ile açar."""
    sid = request.args.get("sid")
    if request.args.get("iss") == ISSUER and sid:
        for no in [n for n, k in OTURUMLAR.items() if k["sid"] == sid]:
            del OTURUMLAR[no]
    return "Çıkış yapıldı"


if __name__ == "__main__":
    app.run(port=PORT, debug=False)
