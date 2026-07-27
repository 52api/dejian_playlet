"""
Dejian Signature Service v1.0
==============================
Flask HTTP 服务，提供得间小说 API 签名参数生成。
监听 0.0.0.0:5000

端点:
  POST /sign          生成签名参数 (sign, sec, timestamp)
  POST /sign_headers  生成完整请求头
  GET  /health        健康检查

请求示例 (POST /sign):
  {
    "path": "/bookstore/local/visual/standard/nav/v2",
    "params": {
      "from": "nav_shatplay_zy4248ba",
      "p1": "1785000000000123456",
      "p2": "124298",
      ...
    }
  }

响应:
  {
    "sign": "base64...",
    "sec": "base64...",
    "timestamp": "1785000000000",
    "origin": "&from=...&/path&ts&sec"
  }
"""

import base64
import time
from flask import Flask, request, jsonify

app = Flask(__name__)

# ============================================================
# 内嵌密钥数据 (从 APK 提取)
# ============================================================

# a.g: API signing key (DEX classes10 @0x2616a4, 595B)
RAW_KEY_A_G = (
    "OLKGpqADAQKAgwABmE4hv+zv7sLSbkuSxVseQZe4CVy0lgnxjYrsbl3Xe2+"
    "XrUmDTOMZjwRXwxliMYn8rXSW+kL1Py2y+/hn+pjFcWGf1Cn1zaSlccG90q8"
    "HWA7gVJvd9LfAKQzA+Gwi3nH9YKO9fba5DsZPk7Z9iiGbXG6AADC/8+5/"
    "WhNgLkzVfRVhstbKK6rhjScQBDq4AA+hHqiytV0ezP4oVKT2zzFpbCwuzBg"
    "x/cbE/705+5pVFaDOCfwvSCJWzRf6UmIbAXtVbP933JKNtsfH8R55a9cDhA"
    "YeO8mNUL2wFcOT5FRxB2K0Ru0E7rOgMd+VpR5+E+0ieJbUW6mdMwGYHcleD"
    "XWvHTcBAgEBA4CDAWlilZXP89JNqRuvdSO1xQ6PyKF2HvvH+cLvFem4pBeG"
    "bCiUn9M1zRb3AiZmrx1PShXh+Q/qgv908X9Mc6o8T9agkfBnYoo8+JdLVIAB"
    "8lDmVmt1xVthhZZy4a6uIHJLrYi2oPhMQ55KppoFLMJCet+jlLYtbm0CgBF2"
    "gbE0D0VcLaZ+/Cvf+2Z9aekbeUdpQwlsWQ3DUz+dQP6wYLSJ2gFP3mBSgfl"
    "F/R8irRQcWrf0uhVF+iGkfveetS/eNt1Xw6HXNzfm+d9H87MQm69BvZg9M7"
    "a4Xp85dyKehjoMPgLn6MNFo3rJlprYOaNV8U2IQpF8hyi02gJuTc8HrMhjR"
    "+yngwCByZclCMk05XanJ6p5nioPYY1Go10Tbpl3Br1wxJTMUooiapelfaVm"
    "AS/Si5QTl3SFKJLqTGYQPN8mPw=="
)

# Wrapper: libzywd.so @0x21888 (595B)
WRAPPER_A_G = (
    "PpIKJUt8ZdXOh5VDjpoE2LTSApHraw/NRR0pbhle62QGqneBoREoOQGzPl"
    "99Azr781+2GLDoqINxByyNThCTWZcFMVnNgwKBgQDCTgO9s9X6zPw5H2cU"
    "HeV13ygDDcqCRFdz/S2O44ojIbg/BD0kpHHkV96gTsKkC5luMV7CpS31G0z"
    "sypyoizOQe8I+lo43lH7SkaUMrsUWhojdz+p83nsOJwEUUuyTQBcJQcLiwn"
    "Aw+qWeEFYFKQHHhAEohXGcGvDBMUggDRe95wKBgGkTqmvLT4HJs5VSRQh7z"
    "CYJz7KuVfznBrmvvaVVfYHGq2+KqhoPTn1jfgUO0rpSpuhncJCU14DVQJal"
    "eeNdbrRtF1J8IYFtKiWZR1HHEYm9BjPg+sShtQ942Ws5DL9R4vgQNzjnNUC"
    "wrNjIOIt2+umM9XnHepIJyFB7kXieNfQtAoGASMMqR3n24aqtsT5/PVtMuG"
    "1O8IXTliC9lyPyUZYH/sv70S1nMDecpuP47JNR9FibplY6pC1zHlyQ3AOr0"
    "rn+H1cZEJMUwt+K9pOv+SXhjGPpERdxOj2eW1hj4RaEnUfc2IyVzJD/rnfO"
    "WXjInboTfoGCZYhDWTAFhHNODSKaB3UCgYAlqAIXku4VM4bcq6tjyrf8uMP"
    "cfopzB8L51MGx+2uv83mtEZeAxX8USZBlHixBN9nEi0wdZZKhg4MW6TbX5V"
    "v9Me5VWk4B9FO+DZNTBK9lpCFXBvXt+ZKENpHCkYtlYld+52hW1oAdDCBA"
    "jkpfJGkntudefPyj5AAzVjBq56Wr5w=="
)

# ============================================================
# 密钥加载
# ============================================================

from cryptography.hazmat.primitives import serialization, hashes
from cryptography.hazmat.primitives.asymmetric import padding
from cryptography.hazmat.backends import default_backend

def chain_xor(data, first_xor=8):
    r = bytearray(len(data))
    for i in range(len(data)):
        r[i] = data[i] ^ (first_xor if i == 0 else r[i - 1])
    return bytes(r)

def load_key():
    raw = base64.b64decode(RAW_KEY_A_G)
    wrapper = base64.b64decode(WRAPPER_A_G)
    decoded = chain_xor(raw, 8)
    combined = decoded + wrapper
    return serialization.load_der_private_key(combined, password=None)

KEY = load_key()

# ============================================================
# 签名生成
# ============================================================

def generate_sec(ts):
    """SEC = Base64(XOR('d1', ts_last_4_digits))"""
    digits = [int(d) for d in str(ts)[-4:]]
    src = b"d1"
    return base64.b64encode(bytes(src[i] ^ digits[i % 4] for i in range(len(src)))).decode()

def build_origin(params, path, ts, sec):
    """Origin = '&' + sorted_params + '&' + path + '&' + ts + '&' + sec"""
    sk = sorted(params.keys())
    ps = "&".join(f"{k}={params[k]}" for k in sk)
    return f"&{ps}&{path}&{ts}&{sec}"

def sign(params, path, ts=None):
    """Generate sign + sec + origin"""
    if ts is None:
        ts = int(time.time() * 1000)
    sec = generate_sec(ts)
    origin = build_origin(params, path, ts, sec)
    sig_bytes = KEY.sign(origin.encode(), padding.PKCS1v15(), hashes.SHA256())
    sig_b64 = base64.b64encode(sig_bytes).decode()
    return {
        "sign": sig_b64,
        "sec": sec,
        "timestamp": ts,
        "origin": origin,
    }

APP_ID = "zy4248ba"
UA = "Dalvik/2.1.0 (Linux; U; Android 12; PGAM10 Build/95b4616.0)"


# ============================================================
# Flask 路由
# ============================================================

@app.route("/health", methods=["GET"])
def health():
    return jsonify({"status": "ok", "key_bits": KEY.key_size})


@app.route("/sign", methods=["POST"])
def sign_endpoint():
    data = request.get_json(force=True)
    path = data["path"]
    params = data.get("params", {})
    ts = data.get("timestamp")
    result = sign(params, path, ts)
    return jsonify(result)


@app.route("/sign_headers", methods=["POST"])
def sign_headers_endpoint():
    data = request.get_json(force=True)
    path = data["path"]
    params = data.get("params", {})
    ts = data.get("timestamp")
    result = sign(params, path, ts)
    headers = {
        "Host": "api-dj.palmestore.com",
        "User-Agent": UA,
        "X-AppId": APP_ID,
        "X-SIG-Timestamp": str(result["timestamp"]),
        "X-SIG-Alg": "RSA-SHA256",
        "X-SIG-Sign": result["sign"],
        "X-SIG-Ver": "v1.1",
        "X-SIG-Sec": result["sec"],
        "Accept-Encoding": "gzip",
    }
    return jsonify(headers)


if __name__ == "__main__":
    print(f"Dejian Signature Service v1.0")
    print(f"Key: RSA {KEY.key_size}-bit")
    print(f"Listening on http://0.0.0.0:5000")
    print(f"Endpoints: POST /sign | POST /sign_headers | GET /health")
    app.run(host="0.0.0.0", port=5000, debug=False)
