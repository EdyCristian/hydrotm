# Decriptare independentă (Python) a fișierelor publicate de HydroTM — pentru teste.
import base64, hashlib, json, re, unicodedata
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
def norm(c):
    c = unicodedata.normalize('NFD', c)
    return re.sub('[^A-Z0-9]', '', ''.join(ch for ch in c if not unicodedata.combining(ch)).upper())
def dec(env, cod):
    k = hashlib.pbkdf2_hmac('sha256', norm(cod).encode(), base64.b64decode(env['kdf']['salt']), env['kdf']['iter'], 32)
    return json.loads(AESGCM(k).decrypt(base64.b64decode(env['iv']), base64.b64decode(env['date']), None))
def dec_photo(b, k):
    assert b[:4] == b'HTE1'
    return AESGCM(base64.b64decode(k)).decrypt(b[4:16], b[16:], None)
