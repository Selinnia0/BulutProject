"""Uçtan uca test: şifre + TOTP kurulumu + JWT + SSO.
Keycloak çalışırken (docker compose up -d) ve realm ilk kez yüklenmişken çalıştır:  python3 tests/sso_testi.py
Not: ayse kullanıcısına TOTP kaydeder; tekrar çalıştırmak için önce "docker compose down -v" ile sıfırla."""
import urllib.request, urllib.parse, http.cookiejar, re, html, hmac, hashlib, struct, time, base64, json, sys
KC="http://localhost:8080/realms/proje/protocol/openid-connect"
class P(http.cookiejar.DefaultCookiePolicy):
    def return_ok_secure(self,c,r): return True
    def set_ok_secure(self,c,r): return True
cj=http.cookiejar.CookieJar(policy=P())
class NoRedir(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,*a,**k): return None
op=urllib.request.build_opener(urllib.request.HTTPCookieProcessor(cj),NoRedir,urllib.request.ProxyHandler({}))
def req(url,data=None):
    try: r=op.open(url,urllib.parse.urlencode(data).encode() if data else None)
    except urllib.error.HTTPError as e: r=e
    return r.status, r.headers.get('Location'), r.read().decode()
def totp(secret):
    k=secret.encode()
    h=hmac.new(k,struct.pack('>Q',int(time.time())//30),hashlib.sha1).digest(); o=h[-1]&15
    return '%06d'%((struct.unpack('>I',h[o:o+4])[0]&0x7fffffff)%1000000)
import secrets
V=secrets.token_urlsafe(48); C=base64.urlsafe_b64encode(hashlib.sha256(V.encode()).digest()).rstrip(b'=').decode()
def code_for(client,port):
    s,loc,b=req(f"{KC}/auth?"+urllib.parse.urlencode(dict(client_id=client,response_type='code',scope='openid',redirect_uri=f'http://localhost:{port}/cb',code_challenge=C,code_challenge_method='S256')))
    return s,loc,b
s,loc,b=code_for('uygulama-a',5001)
action=html.unescape(re.search(r'action="([^"]+)"',b).group(1))
s,loc,b=req(action,dict(username='ayse',password='Test1234!'))
if s==302: s,loc,b=req(loc)
print('After password:', s, 'TOTP setup page' if 'totp' in b.lower() else b[:200])
secret=re.search(r'name="totpSecret"[^>]*value="([^"]+)"',b).group(1)
action=html.unescape(re.search(r'action="([^"]+)"',b).group(1))
s,loc,b=req(action,dict(totp=totp(secret),totpSecret=secret.replace(' ',''),userLabel='telefon'))
print('After TOTP:', s, loc and loc.split('?')[0])
code=urllib.parse.parse_qs(urllib.parse.urlparse(loc).query)['code'][0]
s,_,b=req(f"{KC}/token",dict(grant_type='authorization_code',code=code,client_id='uygulama-a',client_secret='uygulama-a-gelistirme-sirri',redirect_uri='http://localhost:5001/cb',code_verifier=V))
at=json.loads(b)['access_token']; p=json.loads(base64.urlsafe_b64decode(at.split('.')[1]+'=='))
print('JWT for A:', p['preferred_username'], p['realm_access']['roles'], 'acr=',p.get('acr'))
s,loc,b=code_for('uygulama-b',5002)
print('SSO to B without login:', s, loc and loc.split('?')[0], 'code' in (loc or ''))
