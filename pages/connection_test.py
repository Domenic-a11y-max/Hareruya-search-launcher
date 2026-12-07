# 晴れる屋 支店サイト 接続テスト用ページ
# 配置先: リポジトリ直下に pages/ フォルダを作り、このファイルを
# pages/connection_test.py として置く（app.py は触らない）。
# Streamlit のサイドバーに「connection_test」ページが増える。

import re
import time
from urllib.parse import quote_plus

import requests
import streamlit as st

st.title("接続テスト（支店サイト取得可否）")
st.write(
    "Streamlit Cloud のサーバーから晴れる屋支店サイトの検索結果HTMLを"
    "取得できるか、3パターンで確認します。1店舗・1カードのみ、"
    "ボタンを押したときだけアクセスします。"
)

store = st.selectbox("店舗", ["akihabara", "chiba"], index=0)
card = st.text_input("カード名", value="Swan Song")

BROWSER_HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/131.0.0.0 Safari/537.36"
    ),
    "Accept-Language": "ja,en;q=0.9",
}

CHALLENGE_MARKERS = [
    "cloudflare",
    "challenge-platform",
    "Just a moment",
    "Attention Required",
    "captcha",
]


def diagnose(label, resp, card_name):
    text = resp.text or ""
    title_match = re.search(r"<title[^>]*>(.*?)</title>", text, re.I | re.S)
    title = title_match.group(1).strip()[:80] if title_match else "(titleなし)"
    markers = [m for m in CHALLENGE_MARKERS if m.lower() in text.lower()]
    lines = [
        f"[{label}]",
        f"  status: {resp.status_code}",
        f"  final_url: {resp.url}",
        f"  html_length: {len(text)}",
        f"  title: {title}",
        f"  カード名を含む: {card_name in text}",
        f"  'NM' を含む: {'NM' in text}",
        f"  'SOLD OUT' を含む: {'SOLD OUT' in text}",
        f"  bot対策らしき文字列: {markers if markers else 'なし'}",
        f"  server header: {resp.headers.get('Server', '(なし)')}",
    ]
    ok = resp.status_code == 200 and card_name in text and "NM" in text
    return ok, "\n".join(lines)


if st.button("テスト実行"):
    search_url = (
        f"https://shops.hareruyamtg.com/{store}"
        f"/products/search/result/?product={quote_plus(card)}"
    )
    top_url = f"https://shops.hareruyamtg.com/{store}/"
    results = []
    verdicts = {}

    # パターン1: 素の requests（ヘッダー指定なし）
    try:
        r = requests.get(search_url, timeout=20)
        ok, report = diagnose("1. 素のrequests", r, card)
    except Exception as e:
        ok, report = False, f"[1. 素のrequests]\n  例外: {type(e).__name__}: {e}"
    verdicts["1"] = ok
    results.append(report)
    time.sleep(1)

    # パターン2: ブラウザ風ヘッダー付き
    try:
        r = requests.get(search_url, headers=BROWSER_HEADERS, timeout=20)
        ok, report = diagnose("2. ブラウザ風ヘッダー", r, card)
    except Exception as e:
        ok, report = False, f"[2. ブラウザ風ヘッダー]\n  例外: {type(e).__name__}: {e}"
    verdicts["2"] = ok
    results.append(report)
    time.sleep(1)

    # パターン3: Sessionでトップページを先に踏んでCookieを持ってから検索
    try:
        s = requests.Session()
        s.headers.update(BROWSER_HEADERS)
        s.get(top_url, timeout=20)
        time.sleep(1)
        r = s.get(search_url, headers={"Referer": top_url}, timeout=20)
        ok, report = diagnose("3. Session+トップ経由", r, card)
    except Exception as e:
        ok, report = False, f"[3. Session+トップ経由]\n  例外: {type(e).__name__}: {e}"
    verdicts["3"] = ok
    results.append(report)

    report_text = "\n\n".join(results)
    st.subheader("結果")
    if any(verdicts.values()):
        passed = [k for k, v in verdicts.items() if v]
        st.success(
            f"取得成功パターン: {', '.join(passed)}。"
            "サーバー経由の一覧表示が実装できます。"
        )
    else:
        st.error(
            "全パターン失敗。サーバー経由は弾かれている可能性が高いです。"
            "結果テキストをそのまま共有してください。"
        )
    st.code(report_text, language="text")
    st.caption("上の結果をコピーして送ってください（スクリーンショットでも可）。")
