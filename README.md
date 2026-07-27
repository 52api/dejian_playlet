# Dejian API 项目集

得间小说 (com.chaozh.iReader.dj) 接口逆向工程 — 签名算法 + 书店数据 + 短剧详情。

## 架构

```
dejian_signature (:5000) ← 核心签名服务（必须先启动）
     ↑                ↑
dejian_bookstore (:5001)  dejian_api (:5002)
  找剧/排行榜/短剧列表      短剧详情/全集分集
```

## 快速启动

```bash
# 1. 签名服务 (必须先启动)
cd dejian_signature
pip install -r requirements.txt
python app.py                # → http://127.0.0.1:5000

# 2. 书店服务
cd dejian_bookstore
pip install -r requirements.txt
python main.py               # → http://127.0.0.1:5001

# 3. 短剧详情服务
cd dejian_api
pip install -r requirements.txt
python main.py               # → http://127.0.0.1:5002
```

---

## dejian_signature (端口 5000)

核心签名算法服务，提供 RSA-SHA256 签名生成。

**端点:**

| 方法 | 路径 | 说明 |
|------|------|------|
| POST | `/sign` | 生成 sign / sec / timestamp |
| POST | `/sign_headers` | 生成完整请求头 |
| GET | `/health` | 健康检查 |

**关键算法:**

- **密钥**: a.g (DEX 0x2616a4, 595B) + wrapper (libzywd.so 0x21888, 595B) → 链式 XOR 解码 → 1190B PKCS#1 DER
- **签名**: `RSA-SHA256 PKCS1v15(origin)`，origin = `&sorted_params&path&timestamp&SEC`
- **SEC**: `Base64(XOR("d1", ts_last_4_digits))`

---

## dejian_bookstore (端口 5001)

书店数据服务，支持排行榜和短剧列表。

**端点:** `GET/POST /` (支持 JSON 和 form-data)

| 参数 | 默认值 | 说明 |
|------|--------|------|
| `type` | `top` | `top` 排行榜 / `list` 短剧列表 |
| `key` | `channel_01b13c78` | 频道 key (仅 list) |
| `page` | `1` | 页码 (仅 list) |

**示例:**

```bash
# 排行榜
curl "http://127.0.0.1:5001/?type=top"

# 短剧列表 (指定频道)
curl "http://127.0.0.1:5001/?type=list&key=channel_576d59fd"

# 短剧列表 (翻页)
curl "http://127.0.0.1:5001/?type=list&page=2"
```

---

## dejian_api (端口 5002)

短剧详情服务，传短剧 ID 返回全部分集数据（自动分页，一次返回全集）。

**端点:** `GET/POST /` (支持 JSON 和 form-data)

| 参数 | 必填 | 说明 |
|------|------|------|
| `id` | 是 | 短剧 ID |

**示例:**

```bash
curl "http://127.0.0.1:5002/?id=54013385"
```

**响应:**

```json
{
  "id": "54013385",
  "name": "穿越后成了十个娃的娘亲",
  "total": 61,
  "episodes": [
    {
      "order": 1,
      "name": "第1集",
      "play_url": "https://video-playlet-h.zhangyuecdn.com/...",
      "duration": "3分钟37秒",
      "cover_url": "https://bookbk.img.zhangyue01.com/..."
    }
  ]
}
```

## 项目结构

```
dejian/
├── README.md                   ← 本文档
├── dejian_standalone.py        ← 独立纯算脚本（含内嵌密钥）
├── dejian_signature/           ← 签名服务
│   ├── app.py
│   ├── requirements.txt
│   └── README.md
├── dejian_bookstore/           ← 书店数据
│   ├── main.py
│   ├── test_all.py
│   ├── requirements.txt
│   └── README.md
├── dejian_api/                 ← 短剧详情
│   ├── main.py
│   ├── test_all.py
│   ├── requirements.txt
│   └── README.md
└── 逆向分析报告/               ← 完整分析文档
    ├── 逆向分析报告.md
    ├── hook_pkcs8.js
    ├── hook_full.js
    └── hook_sign.js
```
