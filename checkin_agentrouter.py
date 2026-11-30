#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""AgentRouter 每日自动签到（纯 API 版，零浏览器）"""
import json, os, sys, time

def log(msg: str) -> None:
    print(f"[{time.strftime('%Y-%m-%d %H:%M:%S')}] {msg}", flush=True)

def main() -> int:
    cookies_raw = os.getenv("AGENTROUTER_COOKIES", "").strip()
    api_user = os.getenv("AGENTROUTER_API_USER", "").strip()
    proxy = os.getenv("AGENTROUTER_PROXY", "").strip() or None
    base_url = (os.getenv("AGENTROUTER_BASE_URL", "https://agentrouter.org").strip()).rstrip("/")

    if not cookies_raw or not api_user:
        log("❌ 缺少 AGENTROUTER_COOKIES 或 AGENTROUTER_API_USER"); return 1
    try:
        cookies = json.loads(cookies_raw)
        if not isinstance(cookies, dict): raise ValueError("must be JSON object")
    except Exception as exc:
        log(f"❌ AGENTROUTER_COOKIES 解析失败: {exc}"); return 1
    if "session" not in cookies:
        log("❌ cookies 里缺少 session 字段"); return 1
    try:
        from curl_cffi import requests as creq
    except ImportError:
        log("❌ 缺少依赖 curl_cffi，请先 pip install curl_cffi"); return 1

    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/138.0.0.0 Safari/537.36",
        "Accept": "application/json, text/plain, */*",
        "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8",
        "Referer": f"{base_url}/console/",
        "Origin": base_url,
        "new-api-user": api_user,
        "X-Requested-With": "XMLHttpRequest",
    }
    log(f"🔌 目标: {base_url} | api_user={api_user} | 代理: {'有' if proxy else '无'}")

    session = creq.Session(impersonate="chrome136", proxy=proxy, timeout=30)
    for name, value in cookies.items():
        session.cookies.set(name, value, domain="agentrouter.org", path="/")

    try:
        r = session.get(f"{base_url}/api/status", headers=headers, timeout=20)
        log(f"🌐 预热 /api/status -> HTTP {r.status_code}")
    except Exception as exc:
        log(f"⚠️ 预热失败（可忽略）: {exc}")

    try:
        resp = session.get(f"{base_url}/api/user/self", headers=headers, timeout=30)
    except Exception as exc:
        log(f"❌ 请求失败: {type(exc).__name__}: {exc}"); return 1
    log(f"📡 /api/user/self -> HTTP {resp.status_code}")

    if resp.status_code == 401:
        log("❌ session 已失效（HTTP 401），需要重新获取 cookies"); log(f"   响应: {resp.text[:200]}"); return 1
    if resp.status_code in (403, 405):
        log(f"❌ 被 WAF 拦截（HTTP {resp.status_code}），建议配置 AGENTROUTER_PROXY"); log(f"   响应: {resp.text[:200]}"); return 1
    if resp.status_code != 200:
        log(f"❌ 异常状态码，响应: {resp.text[:300]}"); return 1
    try:
        data = resp.json()
    except Exception:
        log(f"❌ 返回非 JSON: {resp.text[:300]}"); return 1
    if not data.get("success"):
        log(f"❌ 接口返回失败: {data.get('message', data)}"); return 1

    user = data.get("data") or {}
    quota = user.get("quota", 0); used = user.get("used_quota", 0)
    log("✅ 签到成功（请求用户信息即触发当日签到）")
    log(f"👤 用户: {user.get('display_name') or user.get('username')} (id={user.get('id')})")
    log(f"💰 余额: ${round(quota/500000, 2)} | 已用: ${round(used/500000, 2)}")
    return 0

if __name__ == "__main__":
    sys.exit(main())
