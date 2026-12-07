# 晴れる屋 複数店舗 横断検索ランチャー v2
# 支店サイトの検索結果をサーバー側で取得し、価格・在庫を一覧表示する。
# TC東京（通販）は別サイトのためリンク生成のみ。

import re
import time
import urllib.parse
from urllib.parse import urljoin

import requests
import streamlit as st
from bs4 import BeautifulSoup

st.set_page_config(
    page_title="晴れる屋 複数店舗 横断検索ランチャー",
    page_icon="🃏",
    layout="wide",
)

STORES = {
    "秋葉原店": "https://shops.hareruyamtg.com/akihabara/products/search/result/",
    "札幌店": "https://shops.hareruyamtg.com/sapporo/products/search/result/",
    "仙台店": "https://shops.hareruyamtg.com/sendai/products/search/result/",
    "郡山店": "https://shops.hareruyamtg.com/koriyama/products/search/result/",
    "水戸店": "https://shops.hareruyamtg.com/mito/products/search/result/",
    "宇都宮店": "https://shops.hareruyamtg.com/utsunomiya/products/search/result/",
    "高崎店": "https://shops.hareruyamtg.com/takasaki/products/search/result/",
    "千葉店": "https://shops.hareruyamtg.com/chiba/products/search/result/",
    "大宮店": "https://shops.hareruyamtg.com/omiya/products/search/result/",
    "渋谷店": "https://shops.hareruyamtg.com/shibuya/products/search/result/",
    "吉祥寺店": "https://shops.hareruyamtg.com/kichijoji/products/search/result/",
    "町田店": "https://shops.hareruyamtg.com/machida/products/search/result/",
    "川崎店": "https://shops.hareruyamtg.com/kawasaki/products/search/result/",
    "横浜店": "https://shops.hareruyamtg.com/yokohama/products/search/result/",
    "新潟店": "https://shops.hareruyamtg.com/niigata/products/search/result/",
    "金沢店": "https://shops.hareruyamtg.com/kanazawa/products/search/result/",
    "長野店": "https://shops.hareruyamtg.com/nagano/products/search/result/",
    "甲府店": "https://shops.hareruyamtg.com/kofu/products/search/result/",
    "静岡店": "https://shops.hareruyamtg.com/shizuoka/products/search/result/",
    "名古屋店": "https://shops.hareruyamtg.com/nagoya/products/search/result/",
    "大須店": "https://shops.hareruyamtg.com/osu/products/search/result/",
    "四日市店": "https://shops.hareruyamtg.com/yokkaichi/products/search/result/",
    "TC大阪店": "https://shops.hareruyamtg.com/osaka/products/search/result/",
    "京都店": "https://shops.hareruyamtg.com/kyoto/products/search/result/",
    "日本橋店": "https://shops.hareruyamtg.com/nipponbashi/products/search/result/",
    "三宮店": "https://shops.hareruyamtg.com/sannomiya/products/search/result/",
    "岡山店": "https://shops.hareruyamtg.com/okayama/products/search/result/",
    "広島店": "https://shops.hareruyamtg.com/hiroshima/products/search/result/",
    "高松店": "https://shops.hareruyamtg.com/takamatsu/products/search/result/",
    "福岡店": "https://shops.hareruyamtg.com/fukuoka/products/search/result/",
}

DEFAULT_STORES = ["秋葉原店", "千葉店"]


def build_branch_query(keyword, lang_jp, lang_en, lang_other,
                       r_mythic, r_rare, r_unc, r_com, stock_only):
    params = ["sort=default", "order=ASC", "cardId=", "saleFlg="]
    if keyword:
        params.append(f"product={urllib.parse.quote(keyword)}")
    params.extend(["category=", "cardset=", "colorsType=0"])
    if r_mythic:
        params.append("rarity%5B%5D=4")
    if r_rare:
        params.append("rarity%5B%5D=3")
    if r_unc:
        params.append("rarity%5B%5D=2")
    if r_com:
        params.append("rarity%5B%5D=1")
    params.append("cardtypesType=0")
    params.append("illustrator=")
    if lang_jp:
        params.append("language%5B%5D=1")
    if lang_en:
        params.append("language%5B%5D=2")
    if lang_other:
        params.append("language%5B%5D=3")
    if stock_only:
        params.append("stock=0")
    return "&".join(params)


@st.cache_data(ttl=600, max_entries=64, show_spinner=False)
def fetch_html(url):
    """検索結果HTMLを取得する。10分キャッシュして相手サーバーへの負荷を抑える。"""
    resp = requests.get(url, timeout=20)
    return resp.status_code, resp.text


def parse_products(html, base_url):
    """検索結果HTMLから商品一覧を抜き出す。

    クラス名に依存せず、商品詳細リンク（/products/detail/）を起点に
    価格と在庫を含む最小の親要素を探してテキストから抽出する。
    """
    soup = BeautifulSoup(html, "html.parser")
    products = []
    seen = set()

    for link in soup.find_all("a", href=re.compile(r"/products/detail/")):
        href = link.get("href", "")
        detail_url = urljoin(base_url, href)
        if detail_url in seen:
            continue

        node = link
        card_text = ""
        for _ in range(8):
            node = node.parent
            if node is None:
                break
            text = node.get_text(" ", strip=True)
            if re.search(r"[¥￥]\s*[\d,]+", text) and "NM" in text:
                card_text = text
                break
        if not card_text:
            continue
        seen.add(detail_url)

        price_m = re.search(r"[¥￥]\s*([\d,]+)", card_text)
        stock_m = re.search(r"NM\s*[:：]\s*(\d+)", card_text)
        lang_m = re.search(r"【(JP|EN|OTHER|[A-Z]{2})】", card_text)
        set_m = re.search(r"\[([A-Z0-9]{2,6})\]", card_text)
        name_m = re.search(r"《(.+?)》", card_text)

        products.append({
            "言語": lang_m.group(1) if lang_m else "",
            "Foil": "Foil" if "【Foil】" in card_text else "",
            "セット": set_m.group(1) if set_m else "",
            "カード名": name_m.group(1) if name_m else card_text[:60],
            "価格": int(price_m.group(1).replace(",", "")) if price_m else None,
            "NM在庫": int(stock_m.group(1)) if stock_m else 0,
            "詳細": detail_url,
        })

    total_m = re.search(r"商品数\s*[:：]\s*(\d+)", soup.get_text(" ", strip=True))
    total = int(total_m.group(1)) if total_m else None
    return products, total


st.title("🃏 晴れる屋 複数店舗 横断検索ランチャー")
st.write("カード名を指定して、支店の在庫・価格をこのページで一覧表示します。"
         "TC東京（通販）は別サイトのためリンクのみ生成します。")

with st.form(key="search_form"):
    st.markdown("### 🔍 検索条件")
    card_query = st.text_input(
        "探したいカード名を入力してください（例：意志の力、bowmas）", "")
    selected_stores = st.multiselect(
        "調べる店舗（増やすほど時間がかかります）",
        options=list(STORES.keys()),
        default=DEFAULT_STORES,
    )

    st.markdown("### ⚙️ 詳細フィルター設定")
    col_f1, col_f2, col_f3 = st.columns(3)

    with col_f1:
        st.markdown("**言語**")
        lang_jp = st.checkbox("JP (日本語)", value=False)
        lang_en = st.checkbox("EN (英語)", value=False)
        lang_other = st.checkbox("OTHER", value=False)

    with col_f2:
        st.markdown("**レアリティ**")
        rarity_mythic = st.checkbox("神話レア", value=False)
        rarity_rare = st.checkbox("レア", value=False)
        rarity_uncommon = st.checkbox("アンコモン", value=False)
        rarity_common = st.checkbox("コモン", value=False)

    with col_f3:
        st.markdown("**加工・状態**")
        foil = st.checkbox("Foilのみ", value=False)
        normal = st.checkbox("通常のみ", value=False)
        stock_only = st.checkbox("在庫ありのみ", value=True)

    submit_button = st.form_submit_button(label="在庫を調べる", type="primary")

if submit_button:
    if not card_query.strip():
        st.warning("カード名を入力してください。")
    elif not selected_stores:
        st.warning("店舗を1つ以上選んでください。")
    else:
        query_str = build_branch_query(
            card_query, lang_jp, lang_en, lang_other,
            rarity_mythic, rarity_rare, rarity_uncommon, rarity_common,
            stock_only,
        )

        rows = []
        store_notes = []
        progress = st.progress(0, text="取得中…")

        for i, store_name in enumerate(selected_stores):
            base_url = STORES[store_name]
            target_url = f"{base_url}?{query_str}"
            progress.progress(
                i / len(selected_stores),
                text=f"{store_name} を取得中…（{i + 1}/{len(selected_stores)}）",
            )
            try:
                status, html = fetch_html(target_url)
                if status != 200:
                    store_notes.append(f"{store_name}: HTTP {status} で取得失敗")
                else:
                    products, total = parse_products(html, base_url)
                    for p in products:
                        if foil and not normal and p["Foil"] != "Foil":
                            continue
                        if normal and not foil and p["Foil"] == "Foil":
                            continue
                        if stock_only and p["NM在庫"] <= 0:
                            continue
                        rows.append({"店舗": store_name, **p})
                    note = f"{store_name}: {len(products)}件取得"
                    if total is not None and total > len(products):
                        note += f"（検索結果は全{total}件・1ページ目のみ表示）"
                    store_notes.append(note)
            except Exception as e:
                store_notes.append(f"{store_name}: 取得エラー（{type(e).__name__}）")
            time.sleep(0.3)

        progress.progress(1.0, text="完了")
        time.sleep(0.5)
        progress.empty()

        if rows:
            rows.sort(key=lambda r: (r["価格"] is None, r["価格"] or 0))
            st.success(f"「{card_query}」の在庫 {len(rows)}件（価格順）")
            st.dataframe(
                rows,
                use_container_width=True,
                hide_index=True,
                column_config={
                    "価格": st.column_config.NumberColumn("価格", format="¥%d"),
                    "詳細": st.column_config.LinkColumn("詳細", display_text="開く"),
                },
            )
            st.caption("在庫はNM（Near Mint）の数のみ。NM以外の状態は詳細ページで確認してください。")
        else:
            st.info("条件に合う在庫が見つかりませんでした。")

        with st.expander("店舗別の取得状況・検索ページへのリンク"):
            for store_name in selected_stores:
                target_url = f"{STORES[store_name]}?{query_str}"
                st.markdown(f"- [{store_name} の検索結果を開く]({target_url})")
            st.write(" / ".join(store_notes))

        tc_url = ("https://www.hareruyamtg.com/ja/products/search"
                  f"?suggest_type=all&product={urllib.parse.quote(card_query)}")
        st.markdown(f"TC東京（通販）はこちら: [検索結果を開く]({tc_url})")
