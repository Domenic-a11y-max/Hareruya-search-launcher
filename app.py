import streamlit as st
import urllib.parse

st.set_page_config(page_title="晴れる屋 複数店舗 横断検索ランチャー", page_icon="🃏", layout="wide")

st.title("🃏 晴れる屋 複数店舗 横断検索ランチャー")
st.write("カード名や詳細条件を指定して、本店（通販）および全国の支店検索ページを一度に生成します。")

# フォームを使ってエンターキーでの検索に対応
with st.form(key="search_form"):
    st.markdown("### 🔍 検索条件")
    card_query = st.text_input("探したいカード名を入力してください（例：意志の力、bowmas）", "")

    st.markdown("### ⚙️ 詳細フィルター設定")
    col_f1, col_f2, col_f3, col_f4 = st.columns(4)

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
        foil = st.checkbox("Foil", value=False)
        normal = st.checkbox("通常", value=False)
        stock_only = st.checkbox("在庫ありのみ", value=True)

    with col_f4:
        st.markdown("**色**")
        color_w = st.checkbox("白", value=False)
        color_u = st.checkbox("青", value=False)
        color_b = st.checkbox("黒", value=False)
        color_r = st.checkbox("赤", value=False)
        color_g = st.checkbox("緑", value=False)

    submit_button = st.form_submit_button(label="全店舗の検索ページを生成する", type="primary")

# 支店用のクエリパラメータを組み立てる関数
def build_branch_query(keyword, lang_jp, lang_en, lang_other, r_mythic, r_rare, r_unc, r_com, foil, normal, stock_only, c_w, c_u, c_b, c_r, c_g):
    params = [
        "sort=default",
        "order=ASC",
        "cardId=",
        "saleFlg="
    ]
    
    if keyword:
        params.append(f"product={urllib.parse.quote(keyword)}")
    
    params.extend(["category=", "cardset="])
    
    # 色タイプ (必要に応じたパラメータマッピング)
    params.append("colorsType=0")
    
    # レアリティ
    if r_mythic: params.append("rarity%5B%5D=4")
    if r_rare: params.append("rarity%5B%5D=3")
    if r_unc: params.append("rarity%5B%5D=2")
    if r_com: params.append("rarity%5B%5D=1")
    
    params.append("cardtypesType=0")
    params.append("illustrator=")
    
    # 言語
    if lang_jp: params.append("language%5B%5D=1")
    if lang_en: params.append("language%5B%5D=2")
    if lang_other: params.append("language%5B%5D=3")
    
    # 在庫
    if stock_only:
        params.append("stock=0")
        
    return "&".join(params)

# 店舗定義
STORES = {
    "TC東京": "https://www.hareruyamtg.com/ja/products/search?suggest_type=all&product=",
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

if submit_button:
    if not card_query.strip():
        st.warning("カード名を入力してください。")
    else:
        encoded_keyword = urllib.parse.quote(card_query)
        st.success(f"「{card_query}」の検索リンクを作成しました！")
        
        with st.expander("📌 現在適用されている検索条件の詳細", expanded=True):
            conditions = []
            if lang_jp: conditions.append("JP(日本語)")
            if lang_en: conditions.append("EN(英語)")
            if lang_other: conditions.append("OTHER")
            if rarity_mythic: conditions.append("神話レア")
            if rarity_rare: conditions.append("レア")
            if rarity_uncommon: conditions.append("アンコモン")
            if rarity_common: conditions.append("コモン")
            if foil: conditions.append("Foil")
            if normal: conditions.append("通常")
            if stock_only: conditions.append("在庫ありのみ")
            # 色の条件を追記
            if color_w: conditions.append("白")
            if color_u: conditions.append("青")
            if color_b: conditions.append("黒")
            if color_r: conditions.append("赤")
            if color_g: conditions.append("緑")
            
            st.write(f"- **検索ワード**: {card_query}")
            st.write(f"- **有効なフィルター**: {', '.join(conditions) if conditions else 'なし（デフォルト）'}")

        st.write("### 🔗 店舗別 検索結果リンク")
        
        for store_name, base_url in STORES.items():
            if store_name == "TC東京":
                target_url = base_url + encoded_keyword
            else:
                query_str = build_branch_query(
                    card_query, lang_jp, lang_en, lang_other, 
                    rarity_mythic, rarity_rare, rarity_uncommon, rarity_common, 
                    foil, normal, stock_only,
                    color_w, color_u, color_b, color_r, color_g
                )
                target_url = f"{base_url}?{query_str}"
            
            col1, col2 = st.columns([1, 4])
            with col1:
                st.markdown(f"**{store_name}**")
            with col2:
                st.markdown(f"[🔍 {store_name} の検索結果を開く]({target_url})", unsafe_allow_html=True)
            
            st.divider()



# ============================================================
# ここから下を app.py の一番最後に貼り付ける（接続テスト用）
# 既存のコードは変更しない。ページ下部に折りたたみが増える。
# ============================================================

def _connection_test():
    import time
    import requests
    import re
    from urllib.parse import quote_plus

    headers = {
        "User-Agent": (
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
            "AppleWebKit/537.36 (KHTML, like Gecko) "
            "Chrome/131.0.0.0 Safari/537.36"
        ),
        "Accept-Language": "ja,en;q=0.9",
    }
    markers = ["cloudflare", "challenge-platform", "Just a moment",
               "Attention Required", "captcha"]

    def diagnose(label, resp, card_name):
        text = resp.text or ""
        m = re.search(r"<title[^>]*>(.*?)</title>", text, re.I | re.S)
        title = m.group(1).strip()[:80] if m else "(titleなし)"
        found = [x for x in markers if x.lower() in text.lower()]
        ok = resp.status_code == 200 and card_name in text and "NM" in text
        report = "\n".join([
            f"[{label}]",
            f"  status: {resp.status_code}",
            f"  final_url: {resp.url}",
            f"  html_length: {len(text)}",
            f"  title: {title}",
            f"  カード名を含む: {card_name in text}",
            f"  'NM' を含む: {'NM' in text}",
            f"  'SOLD OUT' を含む: {'SOLD OUT' in text}",
            f"  bot対策らしき文字列: {found if found else 'なし'}",
            f"  server header: {resp.headers.get('Server', '(なし)')}",
        ])
        return ok, report

    with st.expander("🔌 接続テスト（支店サイト取得可否）"):
        st.write("Streamlit Cloud のサーバーから支店サイトの検索結果HTMLを"
                 "取得できるか3パターンで確認します。")
        store = st.selectbox("店舗", ["akihabara", "chiba"], key="ct_store")
        card = st.text_input("カード名", value="Swan Song", key="ct_card")

        if st.button("テスト実行", key="ct_button"):
            search_url = (f"https://shops.hareruyamtg.com/{store}"
                          f"/products/search/result/?product={quote_plus(card)}")
            top_url = f"https://shops.hareruyamtg.com/{store}/"
            results, verdicts = [], {}

            try:
                r = requests.get(search_url, timeout=20)
                ok, report = diagnose("1. 素のrequests", r, card)
            except Exception as e:
                ok, report = False, f"[1. 素のrequests]\n  例外: {type(e).__name__}: {e}"
            verdicts["1"], _ = ok, results.append(report)
            time.sleep(1)

            try:
                r = requests.get(search_url, headers=headers, timeout=20)
                ok, report = diagnose("2. ブラウザ風ヘッダー", r, card)
            except Exception as e:
                ok, report = False, f"[2. ブラウザ風ヘッダー]\n  例外: {type(e).__name__}: {e}"
            verdicts["2"], _ = ok, results.append(report)
            time.sleep(1)

            try:
                s = requests.Session()
                s.headers.update(headers)
                s.get(top_url, timeout=20)
                time.sleep(1)
                r = s.get(search_url, headers={"Referer": top_url}, timeout=20)
                ok, report = diagnose("3. Session+トップ経由", r, card)
            except Exception as e:
                ok, report = False, f"[3. Session+トップ経由]\n  例外: {type(e).__name__}: {e}"
            verdicts["3"], _ = ok, results.append(report)

            if any(verdicts.values()):
                passed = ", ".join(k for k, v in verdicts.items() if v)
                st.success(f"取得成功パターン: {passed}。"
                           "サーバー経由の一覧表示が実装できます。")
            else:
                st.error("全パターン失敗。サーバー経由は弾かれている可能性が高いです。")
            st.code("\n\n".join(results), language="text")
            st.caption("上の結果をコピーして送ってください（スクリーンショットでも可）。")


_connection_test()

