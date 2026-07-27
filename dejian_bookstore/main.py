"""
Dejian Bookstore API v1.1
==========================
高性能异步书店接口服务 (FastAPI + aiohttp)
监听 0.0.0.0:5001

端点:
  GET|POST /?type=top            — 排行榜 (默认)
  GET|POST /?type=list           — 短剧列表
  GET|POST /?type=list&key=xxx   — 指定 channel key
  GET|POST /?type=list&page=2    — 翻页

POST 支持 JSON 和 form-data 两种格式
内部调用 dejian_signature (127.0.0.1:5000) 生成签名
"""

import re
import time
import random
from urllib.parse import urlparse, parse_qs, unquote
from fastapi import FastAPI, Query, Request, Form
from fastapi.responses import JSONResponse
from typing import Optional
import aiohttp

app = FastAPI(title="Dejian Bookstore", version="1.1")

SIGN_SVC = "http://127.0.0.1:5000"
API_HOST = "https://api-dj.palmestore.com"

# ============================================================
# 接口配置
# ============================================================

# 公共参数 (从 top.txt 提取)
COMMON_PARAMS = {
    "p2": "124298",
    "p3": "25295056",
    "p4": "501656",
    "p5": "16",
    "p7": "4f2cee7154bc8730",
    "p9": "460000",
    "p16": "PGAM10",
    "p21": "3",
    "p22": "12",
    "p24": "0",
    "p25": "25295256",
    "p29": "zy4248ba",
    "p31": "4f2cee7154bc8730",
    "p33": "com.chaozh.iReader.dj",
    "p34": "navigation_gesture_on",
    "pc": "10",
    "rgt": "7",
    "usr": "j251544021",
    "zyeid": "619c2e2d-eafd-486c-87bf-178f0e9b0182",
}

# 排行榜接口 (top)
TOP_PATH = "/bookstore/local/visual/standard/nav/v2"
TOP_PARAMS = {
    "from": "nav_shatplay_zy4248ba",
}

# 短剧列表接口 (list)
LIST_PATH = "/bookstore/local/visual/channel/list/v2"

# 不同 key 对应不同的 source 和 arithmetic_id 配置
# 从 list1.txt, list3.txt 实际抓包分析得出
LIST_KEY_CONFIG = {
    # list1.txt: key=channel_576d59fd, source=1, arithmetic_id=a1b3313c...
    "channel_576d59fd": {
        "source": "1",
        "arithmetic_id": "a1b3313c3315d3317t3337",
    },
    # list3.txt: key=channel_01b13c78, source=0, 无 arithmetic_id
    "channel_01b13c78": {
        "source": "0",
    },
}
# 默认 key (不传或为空时使用)
LIST_DEFAULT_KEY = "channel_01b13c78"

UA = "Dalvik/2.1.0 (Linux; U; Android 12; PGAM10 Build/95b4616.0)"
APP_ID = "zy4248ba"


# ============================================================
# 辅助函数
# ============================================================

def build_params(extra: dict = None, page: int = None):
    """构建请求参数"""
    now = int(time.time() * 1000)
    p = dict(COMMON_PARAMS)
    p["p1"] = str(now) + str(random.randint(100000, 999999))
    if extra:
        p.update(extra)
    if page is not None:
        p["page"] = str(page)
    return p


async def get_sign(session: aiohttp.ClientSession, path: str, params: dict) -> dict:
    """调用签名服务"""
    async with session.post(
        f"{SIGN_SVC}/sign",
        json={"path": path, "params": params},
        timeout=aiohttp.ClientTimeout(total=10),
    ) as resp:
        return await resp.json()


async def fetch_api(session: aiohttp.ClientSession, path: str, sign_data: dict,
                    params: dict) -> dict:
    """调用官方 API"""
    ts = str(sign_data["timestamp"])
    headers = {
        "Host": "api-dj.palmestore.com",
        "User-Agent": UA,
        "X-AppId": APP_ID,
        "X-SIG-Timestamp": ts,
        "X-SIG-Alg": "RSA-SHA256",
        "X-SIG-Sign": sign_data["sign"],
        "X-SIG-Ver": "v1.1",
        "X-SIG-Sec": sign_data["sec"],
        "Accept-Encoding": "gzip",
    }
    url = f"{API_HOST}{path}"
    async with session.get(url, params=params, headers=headers,
                           timeout=aiohttp.ClientTimeout(total=15)) as resp:
        return await resp.json()


# ============================================================
# 业务逻辑
# ============================================================

async def do_top():
    """排行榜"""
    params = build_params(extra=TOP_PARAMS)
    async with aiohttp.ClientSession() as session:
        sign_data = await get_sign(session, TOP_PATH, params)
        data = await fetch_api(session, TOP_PATH, sign_data, params)

    body_list = data.get("body", {}).get("list", [])
    result = {"lists": []}
    for item in body_list:
        result["lists"].append({
            "title": item.get("title", ""),
            "key": item.get("key", ""),
        })
    return result


async def do_list(page: int = 1, key: str = None):
    """Short drama list"""
    # 未传 key 时用默认值
    key = key or LIST_DEFAULT_KEY
    # 根据 key 查找配置 (未配置的 key 不给默认 source/arithmetic_id)
    cfg = LIST_KEY_CONFIG.get(key, {})
    params = build_params()
    params["key"] = key
    params["page"] = str(page)
    if cfg.get("source") is not None:
        params["source"] = cfg["source"]
    if cfg.get("arithmetic_id"):
        params["arithmetic_id"] = cfg["arithmetic_id"]
    if page >= 2:
        params["current_cursor"] = "0"
        params["start_cursor"] = "0"

    async with aiohttp.ClientSession() as session:
        sign_data = await get_sign(session, LIST_PATH, params)
        data = await fetch_api(session, LIST_PATH, sign_data, params)

    short_plays = data.get("body", {}).get("list", [{}])[0].get("short_plays", [])
    result = {"lists": []}
    for sp in short_plays:
        result["lists"].append({
            "id": sp.get("id", ""),
            "name": sp.get("short_play_name", ""),
            "cover": sp.get("cover_url", ""),
            "current_count": sp.get("current_count", ""),
            "target_count": sp.get("target_count", ""),
            "favor_count": sp.get("favor_count", ""),
            "collect_count": sp.get("collect_count", ""),
            "introduce": sp.get("introduce", ""),
            "zy_record_numer": sp.get("zy_record_numer", ""),
            "yk_record_numer": sp.get("yk_record_numer", ""),
        })
    return result


def _extract_params(request: Request, type: str, page: int, key: str):
    """从 Request 中提取 type/page/key，合并 GET query 和 POST body"""
    # GET query 参数
    q_type = request.query_params.get("type", type)
    q_page = request.query_params.get("page", str(page))
    q_key = request.query_params.get("key", key)
    return q_type, int(q_page), q_key


# ============================================================
# API 路由 (GET + POST 统一入口)
# ============================================================

@app.api_route("/", methods=["GET", "POST"])
async def bookstore(request: Request):
    """统一入口: GET + POST (JSON/form-data)"""
    qp = request.query_params
    t = qp.get("type", "top")

    # 尝试从 POST body 读取参数 (JSON 或 form)
    body = None
    if request.method == "POST":
        ct = request.headers.get("content-type", "")
        if "application/json" in ct:
            try:
                body = await request.json()
            except Exception:
                pass
        else:
            try:
                form = await request.form()
                body = dict(form)
            except Exception:
                pass

    # 合并参数优先级: query string > body
    t = qp.get("type") or (body or {}).get("type", "top")
    try:
        p = int(qp.get("page") or (body or {}).get("page", 1))
    except (ValueError, TypeError):
        p = 1
    k = qp.get("key") or (body or {}).get("key", None)

    if t == "top":
        data = await do_top()
    else:
        data = await do_list(page=p, key=k)
    return JSONResponse(content=data)


@app.get("/health")
async def health():
    return {"status": "ok", "service": "dejian_bookstore"}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="0.0.0.0", port=5001)

