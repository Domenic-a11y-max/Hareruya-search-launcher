# 晴れる屋 複数店舗 横断検索ランチャー v5（結果保持＋フィルター改善＋候補強化）
# 支店サイトの検索結果をサーバー側で取得し、価格・在庫を一覧表示する。
# TC東京（通販）は別サイトのためリンク生成のみ。

import html as html_lib
import re
import time
import urllib.parse
from urllib.parse import urljoin

import requests
import streamlit as st
from bs4 import BeautifulSoup

try:
    from streamlit_searchbox import st_searchbox
except Exception:
    st_searchbox = None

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
        img_tag = node.find("img")
        img_src = ""
        if img_tag is not None:
            img_src = img_tag.get("data-src") or img_tag.get("src") or ""
            if img_src:
                img_src = urljoin(base_url, img_src)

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
            "画像": img_src,
        })

    total_m = re.search(r"商品数\s*[:：]\s*(\d+)", soup.get_text(" ", strip=True))
    total = int(total_m.group(1)) if total_m else None
    return products, total



STORE_PRESETS = {
    "よく使う": ["秋葉原店", "千葉店"],
    "都内": ["秋葉原店", "渋谷店", "吉祥寺店", "町田店"],
    "関東": ["秋葉原店", "千葉店", "大宮店", "渋谷店", "吉祥寺店",
             "町田店", "川崎店", "横浜店", "水戸店", "宇都宮店", "高崎店"],
    "全国": list(STORES.keys()),
    "クリア": [],
}

SCRYFALL_HEADERS = {
    "User-Agent": "hareruya-search-launcher/1.0",
    "Accept": "application/json",
}


@st.cache_data(ttl=3600, max_entries=256, show_spinner=False)
def suggest_card_names(term):
    """入力予測の候補を返す。(表示ラベル, 検索に使う名前) のリスト。

    英語入力は Scryfall の autocomplete、日本語入力は Scryfall の
    日本語印刷名検索を使う。候補が取れなくても入力そのままで
    検索できるよう、先頭に必ず入力文字列自体を入れる。
    """
    term = (term or "").strip()
    if len(term) < 2:
        return []
    options = [(f"そのまま検索: {term}", term)]
    seen = {term.lower()}
    try:
        if term.isascii():
            resp = requests.get(
                "https://api.scryfall.com/cards/autocomplete",
                params={"q": term},
                headers=SCRYFALL_HEADERS,
                timeout=10,
            )
            names = resp.json().get("data", []) if resp.status_code == 200 else []
            if not names:
                fuzzy = requests.get(
                    "https://api.scryfall.com/cards/named",
                    params={"fuzzy": term},
                    headers=SCRYFALL_HEADERS,
                    timeout=10,
                )
                if fuzzy.status_code == 200:
                    fname = fuzzy.json().get("name", "")
                    if fname:
                        options.append((f"もしかして: {fname}", fname))
            for name in names:
                if name.lower() not in seen:
                    seen.add(name.lower())
                    options.append((name, name))
            partial = requests.get(
                "https://api.scryfall.com/cards/search",
                params={"q": f'name:"{term}"', "unique": "cards", "order": "name"},
                headers=SCRYFALL_HEADERS,
                timeout=10,
            )
            if partial.status_code == 200:
                for card in partial.json().get("data", []):
                    name = card.get("name") or ""
                    if name and name.lower() not in seen:
                        seen.add(name.lower())
                        options.append((name, name))
                    if len(options) >= 21:
                        break
        else:
            resp = requests.get(
                "https://api.scryfall.com/cards/search",
                params={
                    "q": f'lang:ja name:"{term}"',
                    "unique": "cards",
                    "order": "name",
                },
                headers=SCRYFALL_HEADERS,
                timeout=10,
            )
            cards = resp.json().get("data", []) if resp.status_code == 200 else []
            for card in cards:
                printed = card.get("printed_name") or ""
                english = card.get("name") or ""
                label = f"{printed} / {english}" if printed and english else (printed or english)
                value = printed or english
                if value and value.lower() not in seen:
                    seen.add(value.lower())
                    options.append((label, value))
                if len(options) >= 21:
                    break
    except Exception:
        pass
    return options


st.markdown(
    """
    <style>
    .hareruya-header {
        background: #e60012; color: #fff; padding: 14px 20px;
        border-radius: 6px; margin-bottom: 16px;
    }
    .hareruya-header .title { font-size: 28px; font-weight: 800; letter-spacing: 1px; }
    .hareruya-header .subtitle { font-size: 13px; opacity: .92; margin-top: 2px; }
    .product-card {
        background: #f2f2f2; border-radius: 6px; padding: 10px;
        margin-bottom: 14px;
    }
    .product-card img { width: 72%; display: block; margin: 0 auto; border-radius: 8px; }
    .product-card .pname { font-size: 13px; font-weight: 700; margin: 8px 0 4px; }
    .product-card .pstore {
        display: inline-block; background: #333; color: #fff;
        font-size: 11px; padding: 1px 7px; border-radius: 3px;
    }
    .product-card .pprice { font-size: 20px; font-weight: 800; margin-top: 4px; }
    .product-card .pstock { font-size: 13px; }
    .product-card .soldout {
        display: inline-block; border: 2px solid #e60012; color: #e60012;
        font-weight: 800; padding: 2px 14px; border-radius: 4px; margin-top: 6px;
    }
    .product-card a { color: #e60012; font-weight: 700; text-decoration: none; }
    </style>
    <div class="hareruya-header">
      <div class="title">HARERUYA 支店在庫 横断検索</div>
      <div class="subtitle">カード名を指定して、支店の在庫・価格をこのページで一覧表示します。TC東京（通販）はフィルター付きリンクを生成します。</div>
    </div>
    """,
    unsafe_allow_html=True,
)

st.markdown("### 🔍 検索条件")
if st_searchbox is not None:
    card_query = st_searchbox(
        suggest_card_names,
        placeholder="探したいカード名を入力（例：意志の力、bowmas）",
        label="カード名（入力すると候補が出ます）",
        key="card_searchbox",
    ) or ""
else:
    card_query = st.text_input(
        "探したいカード名を入力してください（例：意志の力、bowmas）", "")

if "selected_stores" not in st.session_state:
    st.session_state["selected_stores"] = list(DEFAULT_STORES)

preset_cols = st.columns(len(STORE_PRESETS))
for col, (preset_name, preset_stores) in zip(preset_cols, STORE_PRESETS.items()):
    with col:
        if st.button(preset_name, use_container_width=True):
            st.session_state["selected_stores"] = list(preset_stores)

selected_stores = st.multiselect(
    "調べる店舗（増やすほど時間がかかります）",
    options=list(STORES.keys()),
    key="selected_stores",
)
if len(selected_stores) >= 20:
    st.caption("⚠️ 店舗数が多いため、取得に時間がかかり相手サーバーへの負荷も大きくなります。")

st.markdown("### ⚙️ 詳細フィルター設定")
lang_selected = st.pills(
    "言語", ["JP", "EN", "OTHER"], selection_mode="multi", default=[])
lang_jp = "JP" in lang_selected
lang_en = "EN" in lang_selected
lang_other = "OTHER" in lang_selected

rarity_selected = st.pills(
    "レアリティ", ["神話レア", "レア", "アンコモン", "コモン"],
    selection_mode="multi", default=[])
rarity_mythic = "神話レア" in rarity_selected
rarity_rare = "レア" in rarity_selected
rarity_uncommon = "アンコモン" in rarity_selected
rarity_common = "コモン" in rarity_selected

foil_mode = st.segmented_control(
    "加工", ["すべて", "Foilのみ", "通常のみ"], default="すべて")
foil = foil_mode == "Foilのみ"
normal = foil_mode == "通常のみ"
stock_only = st.toggle("在庫ありのみ", value=True)

view_mode = st.radio("表示形式", ["グリッド", "表"], horizontal=True)
submit_button = st.button("在庫を調べる", type="primary")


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

        tc_params = [f"product={urllib.parse.quote(card_query)}"]
        if lang_jp:
            tc_params.append("language%5B%5D=1")
        if lang_en:
            tc_params.append("language%5B%5D=2")
        if lang_other:
            tc_params.append("language%5B%5D=100")
        if foil and not normal:
            tc_params.append("foilFlg%5B%5D=1")
        if normal and not foil:
            tc_params.append("foilFlg%5B%5D=0")
        if rarity_mythic:
            tc_params.append("rarity%5B%5D=4")
        if rarity_rare:
            tc_params.append("rarity%5B%5D=3")
        if rarity_uncommon:
            tc_params.append("rarity%5B%5D=2")
        if rarity_common:
            tc_params.append("rarity%5B%5D=1")
        if stock_only:
            tc_params.append("stock=1")
        tc_url = "https://www.hareruyamtg.com/ja/products/search?" + "&".join(tc_params)

        rows.sort(key=lambda r: (r["価格"] is None, r["価格"] or 0))
        st.session_state["last_result"] = {
            "query": card_query,
            "rows": rows,
            "store_notes": store_notes,
            "stores": list(selected_stores),
            "query_str": query_str,
            "tc_url": tc_url,
        }

if "last_result" in st.session_state:
    result = st.session_state["last_result"]
    rows = result["rows"]
    if rows:
        st.success(f"「{result['query']}」の在庫 {len(rows)}件（価格順）")
        if view_mode == "グリッド":
            cols = st.columns(4)
            for idx, r in enumerate(rows):
                esc = html_lib.escape
                lang_foil = " ".join(
                    x for x in [f"【{r['言語']}】" if r["言語"] else "",
                                "【Foil】" if r["Foil"] else ""] if x)
                title = f"{lang_foil}《{r['カード名']}》[{r['セット']}]"
                price = f"¥{r['価格']:,}" if r["価格"] is not None else "価格不明"
                stock_html = (
                    f'<div class="pstock">NM :{r["NM在庫"]}</div>'
                    if r["NM在庫"] > 0
                    else '<div class="pstock">NM :0</div><div class="soldout">SOLD OUT</div>'
                )
                img_html = (f'<img src="{esc(r["画像"], quote=True)}">'
                            if r.get("画像") else "")
                with cols[idx % 4]:
                    st.markdown(
                        f'<div class="product-card">{img_html}'
                        f'<div class="pname">{esc(title)}</div>'
                        f'<span class="pstore">{esc(r["店舗"])}</span>'
                        f'<div class="pprice">{price}</div>'
                        f'{stock_html}'
                        f'<div style="margin-top:6px"><a href="{esc(r["詳細"], quote=True)}" target="_blank">詳細を開く</a></div>'
                        f'</div>',
                        unsafe_allow_html=True,
                    )
        else:
            table_rows = [{k: v for k, v in r.items() if k != "画像"} for r in rows]
            st.dataframe(
                table_rows,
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
        for store_name in result["stores"]:
            target_url = f"{STORES[store_name]}?{result['query_str']}"
            st.markdown(f"- [{store_name} の検索結果を開く]({target_url})")
        st.write(" / ".join(result["store_notes"]))

    st.markdown(f"TC東京（通販）はこちら（フィルター適用済み）: [検索結果を開く]({result['tc_url']})")
