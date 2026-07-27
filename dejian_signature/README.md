# Dejian Signature

得间小说核心签名算法服务，提供 RSA-SHA256 签名生成能力。**所有依赖官方 API 的项目都必须先启动本项目。**

## 快速启动

```bash
pip install -r requirements.txt
python app.py                    # 监听 0.0.0.0:5000
```

## API

### `POST /sign`

生成签名参数，供其他项目调用。

**请求:**
```json
{
  "path": "/bookstore/local/visual/standard/nav/v2",
  "params": {
    "from": "nav_shatplay_zy4248ba",
    "p1": "1785000000000123456",
    "p2": "124298",
    "...": "..."
  }
}
```

**响应:**
```json
{
  "sign": "Base64 RSA-SHA256 签名",
  "sec": "安全令牌 (Base64)",
  "timestamp": "1785000000000",
  "origin": "签名原文"
}
```

### `POST /sign_headers`

生成完整 HTTP 请求头。

### `GET /health`

健康检查。

## 签名算法

### 密钥

- **来源**: APK `classes10.dex` 的 `a.g` (595B) + `libzywd.so` 的 wrapper (595B @0x21888)
- **解码**: 链式 XOR (`decoded[i] = raw[i] ^ (8 if i==0 else decoded[i-1])`)
- **格式**: 1190 字节 PKCS#1 RSAPrivateKey DER, 2048-bit RSA

### Origin 构造

```
origin = "&" + sorted_params + "&" + path + "&" + timestamp + "&" + sec
```

参数按 key 字典序排列，末尾拼接 SEC token。

### SEC 生成

```
SEC = Base64(XOR("d1", timestamp_last_4_digits))
```

### 签名

```
SIGN = RSA-SHA256-PKCS1v15_Sign(private_key, origin)
```

## 项目文件

```
dejian_signature/
├── app.py              # Flask 服务
├── test_api.py         # 测试脚本
├── requirements.txt    # flask, cryptography, requests
└── README.md           # 本文档
```
