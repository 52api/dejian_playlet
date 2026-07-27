# Dejian API

得间小说短剧详情服务，传入短剧 ID 返回全部分集数据（自动分页，一次性返回全集）。

**依赖 `dejian_signature` (端口 5000)，必须先启动签名服务。**

## 快速启动

```bash
pip install -r requirements.txt

# 先启动签名服务
cd ../dejian_signature && python app.py &

# 启动短剧详情服务
python main.py                     # 监听 0.0.0.0:5002
```

## API

### `GET/POST /?id=xxx`

传入短剧 ID，返回该剧全部集数的播放链接和详情。支持 GET、POST JSON、POST form-data。

**参数:**

| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `id` | string | 是 | 短剧 ID |

**示例:**

```bash
# GET
curl "http://127.0.0.1:5002/?id=54013385"

# POST JSON
curl -X POST http://127.0.0.1:5002/ \
  -H "Content-Type: application/json" \
  -d '{"id":"54013385"}'

# POST form
curl -X POST http://127.0.0.1:5002/ -d "id=54013385"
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
    },
    {
      "order": 2,
      "name": "第2集",
      "play_url": "https://...",
      "duration": "2分钟4秒",
      "cover_url": "https://..."
    }
  ]
}
```

## 自动分页

官方 API `/bookstore/short_play/v1/episode_list/for_dj` 每次最多返回约 30 集，本服务自动循环请求直到取完全部集数，合并为单次响应返回。

抓包验证:

| 文件 | start_id | end_id | 返回 |
|------|----------|--------|------|
| curl1.txt | 1 | 3 | 第 1-3 集 |
| curl2.txt | 1 | 30 | 第 1-30 集 |
| curl3.txt | 61 | 90 | 第 61-90 集 |

## duration 格式

官方返回秒数，自动转为中文: `217 → "3分钟37秒"`, `3660 → "1小时1分钟0秒"`。

## 项目文件

```
dejian_api/
├── main.py              # FastAPI 服务
├── test_all.py          # 测试脚本
├── requirements.txt     # fastapi, aiohttp, uvicorn
└── README.md            # 本文档
```
