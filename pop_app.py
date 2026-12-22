import streamlit as st
import pandas as pd
import unicodedata
import random
import glob
import json
import os
import urllib.request
from collections import Counter

# 1. Oldalbeállítás (Mindig az első Streamlit parancs!)
st.set_page_config(
    page_title="Könnyűzenei Világslágerek Top 700+ (1950–2020s)",
    page_icon="📻",
    layout="wide"
)

# 2. Jelszavas védelem (Streamlit Secrets-ből olvassa az APP_PASSWORD-öt)
if "pop_authenticated" not in st.session_state:
    st.session_state.pop_authenticated = False

if not st.session_state.pop_authenticated:
    pwd = st.text_input("Add meg a belépési jelszót:", type="password")
    expected_pwd = st.secrets.get("APP_PASSWORD", "Hajni2026+-")
    if expected_pwd and pwd == expected_pwd:
        st.session_state.pop_authenticated = True
        st.rerun()
    elif pwd:
        st.error("Hibás jelszó!")
    st.stop()

st.info(
    "ℹ️ **Tájékoztató:** Ez az alkalmazás mesterséges intelligencia (AI) közreműködésével készült. "
    "A megjelenő zenei adatok, rangsorok és történeti leírások tájékoztató és szórakoztató célokat szolgálnak."
)

DECADES = ["1950s", "1960s", "1970s", "1980s", "1990s", "2000s", "2010s", "2020s"]

ORIGINS = [
    "Magyarország",
    "USA",
    "Egyesült Királyság",
    "Európa (Svédország / Franciaország / Olaszország / stb.)",
    "Puerto Rico / Kolumbia / Latin-Amerika",
    "Világ / Egyéb"
]

GENRES = [
    "Rock & Roll", "Vocal Jazz / Swing", "Chanson", "Pop / Klasszikus Pop",
    "Rock / Klasszikus Rock", "Diszkó / Funk", "New Wave / Szintipop",
    "Hard Rock / Metal", "R&B / Soul", "Hip-Hop", "Indie / Alternatív",
    "Elektronikus / Dance", "Latin Pop / Rock", "Salsa", "Instrumentális / Jazz Fusion"
]

def load_all_songs():
    songs = []
    json_files = sorted(glob.glob("songs_*.json"))
    if not json_files and os.path.exists("songs.json"):
        json_files = ["songs.json"]

    for filepath in json_files:
        try:
            with open(filepath, "r", encoding="utf-8") as f:
                data = json.load(f)
                if isinstance(data, list):
                    songs.extend([item for item in data if isinstance(item, dict)])
        except Exception as e:
            st.error(f"Hiba a(z) {filepath} beolvasásakor: {e}")
    return songs

def clean_query(text):
    nfkd = unicodedata.normalize("NFKD", str(text))
    ascii_text = "".join([c for c in nfkd if c.isalnum() or c == " "])
    return "+".join(ascii_text.split())

def build_yt_url(query_text):
    q = clean_query(query_text)
    return "https://youtube.com" + q

def build_lyrics_url(artist, title):
    q = clean_query(f"{artist} {title} lyrics")
    return "https://genius.com" + q

def build_chords_url(artist, title):
    q = clean_query(f"{artist} {title}")
    return "https://ultimate-guitar.com" + q

def call_gemini_optional(prompt_text):
    api_key = st.session_state.get("user_gemini_key", "").strip()
    if not api_key:
        try:
            api_key = st.secrets.get("GEMINI_API_KEY", "")
        except Exception:
            api_key = ""
    if not api_key:
        return None

    try:
        base_api = "https://googleapis.com"
        endpoint = f"{base_api}/v1beta/models/gemini-2.5-flash:generateContent?key={api_key}"
        payload = json.dumps({
            "contents": [{"parts": [{"text": prompt_text}]}]
        }).encode("utf-8")
        req = urllib.request.Request(
            endpoint, data=payload, headers={"Content-Type": "application/json"}
        )
        with urllib.request.urlopen(req, timeout=25) as resp:
            data = json.loads(resp.read().decode("utf-8"))
            return data["candidates"][0]["content"]["parts"][0]["text"]
    except Exception as e:
        return f"⚠️ AI kapcsolati hiba: {e}"

if "added_songs" not in st.session_state:
    st.session_state.added_songs = []

all_songs = load_all_songs() + st.session_state.added_songs

st.title("📻 Nemzetközi & Magyar Könnyűzenei Világslágerek (1950–2020s)")
st.markdown(
    f"Jelenleg **{len(all_songs)} ikonikus sláger** érhető el a gyűjteményben – "
    "Frank Sinatrától és az Illéstől a Queenen át a modern klasszikusokig."
)

tab_browse, tab_radio, tab_add, tab_history, tab_press, tab_avatar = st.tabs([
    "🎵 Slágerek Böngészése",
    "📻 Sláger Rádió (Folyamatos)",
    "➕ Új Sláger Hozzáadása",
    "🕰️ Zenei Időutazás & Kvíz",
    "📰 Sajtóvisszhang & Portré",
    "🎭 AI Avatár & Stílus Stúdió"
])
# ==============================================================================
# 1. FÜL: SLÁGEREK BÖNGÉSZÉSE + MEGLEPETÉS SLÁGER RÁDIÓ
# ==============================================================================
with tab_browse:
    st.sidebar.header("🔍 Szűrés és Keresés")
    selected_decade = st.sidebar.selectbox("Évtized választása:", ["Összes évtized"] + DECADES)
    selected_origin = st.sidebar.selectbox(
        "Régió / Ország:",
        ["Összes régió", "Magyarország", "USA", "Egyesült Királyság", "Európa", "Puerto Rico", "Kolumbia", "Világ"]
    )
    search_q = st.sidebar.text_input("Keresés (előadó, dalcím, műfaj):", placeholder="pl. Queen, Illés, Salsa, 1980...")

    filtered = all_songs

    if selected_decade != "Összes évtized":
        filtered = [s for s in filtered if s.get("decade") == selected_decade]

    if selected_origin != "Összes régió":
        filtered = [s for s in filtered if selected_origin.lower() in s.get("origin", "").lower()]

    if search_q.strip():
        q = search_q.strip().lower()
        filtered = [
            s for s in filtered
            if q in s.get("title", "").lower()
            or q in s.get("artist", "").lower()
            or q in s.get("genre", "").lower()
            or q in str(s.get("year", ""))
        ]

    filtered = sorted(filtered, key=lambda x: (x.get("decade", "9999"), x.get("rank", 999)))

    if not filtered:
        st.warning("Nincs találat erre a szűrésre. A '➕ Új Sláger Hozzáadása' fülön azonnal felvehetsz új dalokat!")
    else:
        st.caption(f"Találatok száma: **{len(filtered)} dal**")
        song_options = {
            f"[{s.get('decade', '')} #{s.get('rank', '?')}] {s.get('artist', 'Ismeretlen')} – {s.get('title', 'Cím nélkül')} ({s.get('year', '')}) [{idx+1}]": s
            for idx, s in enumerate(filtered)
        }
        option_keys = list(song_options.keys())

        if "radio_pick" not in st.session_state or st.session_state.radio_pick not in option_keys:
            st.session_state.radio_pick = option_keys[0]

        sel_col1, sel_col2 = st.columns([3, 1])
        with sel_col2:
            if st.button("🎲 Meglepetés sláger", use_container_width=True, help="Véletlenszerű dal sorsolása a találatokból"):
                st.session_state.radio_pick = random.choice(option_keys)
        with sel_col1:
            chosen_label = st.selectbox(
                "Válassz egy dalt a listából (vagy sorsolj egyet):",
                option_keys,
                key="radio_pick"
            )
        song = song_options[chosen_label]
        st.session_state["current_selected_song"] = song

        st.divider()

        col1, col2, col3 = st.columns((3, 1, 1))
        with col1:
            st.subheader(f"🎶 {song.get('artist', '')} – {song.get('title', '')}")
            st.markdown(
                f"**Megjelenés éve:** {song.get('year', 'N/A')} | "
                f"**Műfaj:** {song.get('genre', 'N/A')} | "
                f"**Származás:** {song.get('origin', 'N/A')}"
            )
        with col2:
            st.metric("Évtized", song.get("decade", "N/A"))
        with col3:
            st.metric("Évtizedes rangsor", f"#{song.get('rank', '?')}")

        if song.get("iconic_lyric"):
            st.success(f"💬 *„{song['iconic_lyric']}”*")

        st.markdown("### 📖 A dal története és sikere")
        st.write(song.get("history", "Ehhez a dalhoz még nincs rögzített háttértörténet."))

        st.markdown("### 🎬 Eredeti felvétel & Legendás verziók")
        main_yt = song.get("youtube_url", "").strip()
        if "watch?v=" in main_yt or "youtu.be/" in main_yt:
            st.video(main_yt)

        versions = song.get("versions", [])
        if versions:
            v_cols = st.columns(min(3, len(versions)))
            for idx, ver in enumerate(versions[:3]):
                v_label = ver.get("label", f"{idx+1}. verzió")
                v_url = ver.get("youtube_url", "").strip()
                v_search = build_yt_url(f"{song.get('artist', '')} {song.get('title', '')} {v_label}")
                with v_cols[idx]:
                    with st.container(border=True):
                        st.markdown(f"**{v_label}**")
                        st.caption(ver.get("note", ""))
                        if "watch?v=" in v_url or "youtu.be/" in v_url:
                            st.video(v_url)
                            st.link_button("▶️ Megnyitás YouTube-on", v_url, use_container_width=True)
                        else:
                            st.link_button("🔍 Keresés a YouTube-on", v_search, use_container_width=True)
        else:
            default_yt = build_yt_url(f"{song.get('artist', '')} {song.get('title', '')} official")
            st.link_button("🎬 Dal megnyitása a YouTube-on", default_yt)

        st.divider()

        st.markdown("### 📝 Eredeti dalszöveg (Lyrics) és Gitár/Zongora akkordok")
        l_col1, l_col2 = st.columns(2)
        with l_col1:
            with st.container(border=True):
                st.markdown("**📜 Eredeti dalszöveg + soronkénti sztorik (Genius):**")
                st.write("Olvasd el a teljes eredeti dalszöveget és a sorok mögötti jelentéseket.")
                lyrics_link = song.get("lyrics_url") or build_lyrics_url(song.get("artist", ""), song.get("title", ""))
                st.link_button("📖 Dalszöveg megnyitása (Genius)", lyrics_link, use_container_width=True)
        with l_col2:
            with st.container(border=True):
                st.markdown("**🎸 Akkordok és kotta (Ultimate Guitar):**")
                st.write("Nézd meg a dal eredeti gitár- és zongoraakkordjait.")
                chords_link = build_chords_url(song.get("artist", ""), song.get("title", ""))
                st.link_button("🎼 Akkordok keresése", chords_link, use_container_width=True)
# ==============================================================================
# 2. FÜL: SLÁGER RÁDIÓ (FOLYAMATOS ZENEKAR- VAGY MŰFAJALAPÚ LEJÁTSZÁS)
# ==============================================================================
with tab_radio:
    st.subheader("📻 Sláger Rádió – Folyamatos Zenehallgatás")
    st.markdown(
        "Állítsd be a rádiót **kedvenc zenekarodra** vagy egy **műfajra**, és indítsd el a dalokat "
        "vagy a folyamatos YouTube lejátszási listát!"
    )

    r_col1, r_col2 = st.columns([1, 2])
    with r_col1:
        radio_mode = st.radio(
            "Rádió üzemmód:",
            ["🎤 Zenekar / Előadó alapján", "🎸 Műfaj alapján", "🎲 Teljes gyűjtemény (Véletlen mix)"],
            key="radio_mode_select"
        )

    radio_pool = []
    station_name = ""

    with r_col2:
        if radio_mode == "🎤 Zenekar / Előadó alapján":
            artists_list = sorted({s.get("artist", "Ismeretlen") for s in all_songs if s.get("artist")})
            default_art_idx = next((i for i, a in enumerate(artists_list) if "Omega" in a or "Queen" in a), 0)
            chosen_radio_artist = st.selectbox("Válassz zenekart vagy előadót:", artists_list, index=default_art_idx, key="radio_artist")
            radio_pool = [s for s in all_songs if s.get("artist") == chosen_radio_artist]
            station_name = f"🎤 {chosen_radio_artist} Rádió"

        elif radio_mode == "🎸 Műfaj alapján":
            all_genres_raw = sorted({s.get("genre", "Egyéb") for s in all_songs if s.get("genre")})
            chosen_radio_genre = st.selectbox("Válassz műfajt (pl. Salsa, Rock, Pop):", all_genres_raw, key="radio_genre")
            radio_pool = [s for s in all_songs if s.get("genre") == chosen_radio_genre]
            station_name = f"🎸 {chosen_radio_genre} Rádió"

        else:
            radio_pool = list(all_songs)
            station_name = "🎲 Világ- és Magyar Sláger Mix FM"

    if not radio_pool:
        st.warning("Ehhez a beállításhoz jelenleg nincs dal az adatbázisban.")
    else:
        playlist_key = f"{radio_mode}_{station_name}"
        if st.session_state.get("radio_current_station") != playlist_key:
            shuffled_pool = list(radio_pool)
            random.shuffle(shuffled_pool)
            st.session_state.radio_playlist = shuffled_pool
            st.session_state.radio_current_station = playlist_key
            st.session_state.radio_idx = 0

        playlist = st.session_state.radio_playlist
        cur_idx = st.session_state.radio_idx % len(playlist)
        current_song = playlist[cur_idx]

        with st.container(border=True):
            st.markdown(f"### 📡 Adásban: **{station_name}** ({len(playlist)} dal a műsorlistán)")
            st.markdown(
                f"#### ▶️ Most szól ({cur_idx + 1} / {len(playlist)}): "
                f"**{current_song.get('artist')} – {current_song.get('title')}** ({current_song.get('year', '')})"
            )
            if current_song.get("iconic_lyric"):
                st.caption(f"💬 *„{current_song['iconic_lyric']}”*")

            b1, b2, b3, b4 = st.columns(4)
            with b1:
                if st.button("⏮️ Előző dal", use_container_width=True, key="rad_prev"):
                    st.session_state.radio_idx = (cur_idx - 1) % len(playlist)
                    st.rerun()
            with b2:
                if st.button("⏭️ Következő dal", use_container_width=True, key="rad_next"):
                    st.session_state.radio_idx = (cur_idx + 1) % len(playlist)
                    st.rerun()
            with b3:
                if st.button("🔀 Műsorlista keverése", use_container_width=True, key="rad_shuf"):
                    random.shuffle(st.session_state.radio_playlist)
                    st.session_state.radio_idx = 0
                    st.rerun()
            with b4:
                yt_direct = current_song.get("youtube_url", "").strip()
                if not ("watch?v=" in yt_direct or "youtu.be/" in yt_direct):
                    yt_direct = build_yt_url(f"{current_song.get('artist', '')} {current_song.get('title', '')} official")
                st.link_button("▶️ Dal indítása YouTube-on", yt_direct, type="primary", use_container_width=True)

            cur_yt = current_song.get("youtube_url", "").strip()
            if "watch?v=" in cur_yt or "youtu.be/" in cur_yt:
                st.video(cur_yt)

            if radio_mode == "🎤 Zenekar / Előadó alapján":
                mix_link = build_yt_url(f"{chosen_radio_artist} best songs mix playlist") + "&sp=EgIQAw%253D%253D"
                st.link_button(f"🎶 Folyamatos {chosen_radio_artist} lejátszási lista indítása a YouTube-on", mix_link, use_container_width=True)
            elif radio_mode == "🎸 Műfaj alapján":
                mix_link = build_yt_url(f"{chosen_radio_genre} greatest hits mix playlist") + "&sp=EgIQAw%253D%253D"
                st.link_button(f"🎶 Folyamatos {chosen_radio_genre} rádió-mix indítása a YouTube-on", mix_link, use_container_width=True)

        st.markdown("#### 📋 Műsorlista (kattints a dal kiválasztásához vagy indításához):")
        for idx, item in enumerate(playlist):
            prefix = "🔊 **MOST SZÓL:** " if idx == cur_idx else f"{idx + 1}. "
            col_list1, col_list2, col_list3 = st.columns([4, 1, 1])
            with col_list1:
                st.markdown(f"{prefix}**{item.get('artist')}** – {item.get('title')} ({item.get('year', '')}) • *{item.get('genre', '')}*")
            with col_list2:
                if st.button("📌 Kiválaszt", key=f"sel_rad_{idx}", use_container_width=True):
                    st.session_state.radio_idx = idx
                    st.rerun()
            with col_list3:
                item_yt = item.get("youtube_url", "").strip()
                if not ("watch?v=" in item_yt or "youtu.be/" in item_yt):
                    item_yt = build_yt_url(f"{item.get('artist', '')} {item.get('title', '')}")
                st.link_button("▶️ Indít", item_yt, use_container_width=True)


# ==============================================================================
# 3. FÜL: ÚJ SLÁGER HOZZÁADÁSA
# ==============================================================================
with tab_add:
    st.subheader("➕ Új sláger hozzáadása a katalógushoz")
    st.markdown("Vedd fel a kedvenc slágereidet, és töltsd le a frissített JSON fájlt GitHubhoz!")

    with st.form("add_song_form", clear_on_submit=True):
        c1, c2 = st.columns(2)
        with c1:
            new_artist = st.text_input("Előadó / Zenekar (pl. Queen)*")
            new_title = st.text_input("Dal címe (pl. Bohemian Rhapsody)*")
            new_decade = st.selectbox("Évtized*", DECADES, index=2)
            new_year = st.number_input("Megjelenés éve", min_value=1950, max_value=2026, value=1975)
        with c2:
            new_rank = st.number_input("Évtizeden belüli rangsor", min_value=1, max_value=1000, value=1)
            new_genre = st.selectbox("Műfaj", GENRES)
            new_origin = st.selectbox("Származás / Régió", ORIGINS)
            new_lyric = st.text_input("Ikonikus idézet a dalból (opcionális)", placeholder="pl. Is this the real life? Is this just fantasy?")

        new_yt = st.text_input("Hivatalos YouTube videó link (opcionális – ha megadod, beágyazza)", placeholder="https://youtube.com...")
        new_lyrics_url = st.text_input("Genius / Dalszöveg link (opcionális – üresen automatikusan keres)", placeholder="https://genius.com...")
        new_history = st.text_area("A dal története, sikere és érdekességei*", height=120)

        st.markdown("#### 🎬 2 Legendás verzió / élő fellépés (opcionális)")
        v_cols = st.columns(2)
        vers_input = []
        for i in range(2):
            with v_cols[i]:
                v_lbl = st.text_input(f"Verzió címe #{i+1} (pl. Live Aid 1985)", key=f"vlbl_{i}")
                v_note = st.text_input(f"Rövid megjegyzés #{i+1}", key=f"vnote_{i}")
                v_url = st.text_input(f"YouTube link #{i+1} (opcionális)", key=f"vurl_{i}")
                if v_lbl.strip():
                    vers_input.append({"label": v_lbl.strip(), "note": v_note.strip(), "youtube_url": v_url.strip()})

        submitted = st.form_submit_button("💾 Sláger hozzáadása a listához", use_container_width=True)

        if submitted:
            if not new_artist or not new_title or not new_history:
                st.error("Kérlek add meg az előadót, a dal címét és a háttértörténetet!")
            else:
                new_song = {
                    "decade": new_decade,
                    "rank": int(new_rank),
                    "title": new_title.strip(),
                    "artist": new_artist.strip(),
                    "year": int(new_year),
                    "genre": new_genre,
                    "origin": new_origin,
                    "iconic_lyric": new_lyric.strip(),
                    "history": new_history.strip(),
                    "youtube_url": new_yt.strip(),
                    "lyrics_url": new_lyrics_url.strip(),
                    "versions": vers_input
                }
                st.session_state.added_songs.append(new_song)
                st.success(f"Sikeresen hozzáadtad: {new_artist} – {new_title} ({new_decade})!")

    st.divider()
    st.markdown("### 📥 Frissített JSON letöltése GitHubhoz")
    dl_col1, dl_col2 = st.columns(2)
    with dl_col1:
        full_json = json.dumps(all_songs, ensure_ascii=False, indent=2)
        st.download_button(
            label=f"⬇️ Teljes gyűjtemény letöltése ({len(all_songs)} dal)",
            data=full_json,
            file_name="songs_1950s.json",
            mime="application/json",
            use_container_width=True
        )
    with dl_col2:
        export_decade = st.selectbox("Vagy csak egy évtized letöltése:", DECADES, key="export_dec")
        decade_songs = sorted(
            [s for s in all_songs if s.get("decade") == export_decade],
            key=lambda x: x.get("rank", 999)
        )
        json_export = json.dumps(decade_songs, ensure_ascii=False, indent=2)
        st.download_button(
            label=f"⬇️ songs_{export_decade}.json letöltése ({len(decade_songs)} dal)",
            data=json_export,
            file_name=f"songs_{export_decade}.json",
            mime="application/json",
            use_container_width=True
        )
# ==============================================================================
# 4. FÜL: ZENEI IDŐUTAZÁS, ELŐADÓI ÉLETMŰ & KVÍZ
# ==============================================================================
with tab_history:
    st.header("🕰️ Könnyűzenei időutazás: Frank Sinatrától és az Illéstől napjainkig")
    st.markdown(
        "Fedezd fel a 20. és 21. század legnagyobb nemzetközi és magyar slágereinek korszakait, "
        "az előadók életművét és a dalok mögötti izgalmas történeteket!"
    )

    if all_songs:
        c_m1, c_m2, c_m3, c_m4 = st.columns(4)
        c_m1.metric("Összes sláger", f"{len(all_songs)} dal")
        top_artist = Counter(s.get("artist", "Ismeretlen") for s in all_songs).most_common(1)
        c_m2.metric("Leggyakoribb előadó", f"{top_artist[0][0]} ({top_artist[0][1]} dal)" if top_artist else "N/A")
        top_genre = Counter(s.get("genre", "Egyéb") for s in all_songs).most_common(1)
        c_m3.metric("Legnépszerűbb műfaj", f"{top_genre[0][0]}" if top_genre else "N/A")
        dec_count = len({s.get("decade") for s in all_songs if s.get("decade")})
        c_m4.metric("Lefedett évtizedek", f"{dec_count} / 8 évtized")

        st.divider()

        ch1, ch2 = st.columns(2)
        with ch1:
            st.subheader("📊 Dalok megoszlása évtizedenként")
            dec_counts = Counter(s.get("decade", "Ismeretlen") for s in all_songs)
            df_dec = pd.DataFrame(
                [{"Évtized": d, "Dalok száma": dec_counts.get(d, 0)} for d in DECADES]
            ).set_index("Évtized")
            st.bar_chart(df_dec, use_container_width=True)

        with ch2:
            st.subheader("🌍 Származási régiók aránya")
            orig_counts = Counter(s.get("origin", "Ismeretlen") for s in all_songs)
            df_orig = pd.DataFrame(
                [{"Régió": k, "Dalok száma": v} for k, v in orig_counts.most_common()]
            ).set_index("Régió")
            st.bar_chart(df_orig, use_container_width=True)

    st.divider()

    st.subheader("🎤 Előadó szerinti életmű-áttekintő")
    all_artists = sorted({s.get("artist", "Ismeretlen") for s in all_songs if s.get("artist")})
    if all_artists:
        default_idx = next((i for i, a in enumerate(all_artists) if a == "Queen"), 0)
        chosen_artist = st.selectbox("Válassz egy előadót vagy zenekart:", all_artists, index=default_idx)
        artist_songs = sorted(
            [s for s in all_songs if s.get("artist") == chosen_artist],
            key=lambda x: (x.get("year", 9999), x.get("rank", 999))
        )
        st.caption(f"**{chosen_artist}** – összesen **{len(artist_songs)} sláger** a gyűjteményben:")
        for s in artist_songs:
            with st.expander(f"{s.get('year', '?')} | {s.get('title')} ({s.get('decade')} #{s.get('rank', '?')})"):
                st.write(s.get("history", ""))
                if s.get("iconic_lyric"):
                    st.caption(f"Idézet: „{s['iconic_lyric']}”")
                st.link_button("▶️ Meghallgatás YouTube-on", build_yt_url(f"{chosen_artist} {s.get('title', '')}"))
    st.divider()

    st.subheader("📻 Korszakok krónikája és a gyűjtemény dalai")
    POP_ERAS = {
        "1950s – A Croonerek eleganciája és a Rock & Roll robbanása": {
            "summary": (
                "Az évtized elején még a nagyzenekari swing és az elegáns 'crooner' énekesek – élükön **Frank Sinatrával** – "
                "uralták a világot, miközben Európában az olasz Sanremo fesztivál (Domenico Modugno) és a francia sanzon "
                "(Édith Piaf, Jacques Brel) hódított. Az évtized közepén azonban Chuck Berry, Elvis Presley és Little Richard "
                "robbantotta be a **Rock & Roll** forradalmát, amely örökre megváltoztatta a fiatalok kultúráját."
            ),
            "milestone": "A kislemez-piac születése, az elektromos gitár térhódítása és a globális popsztárok megjelenése."
        },
        "1960s – A Brit Invázió, a Beatkorszak és a Woodstock-generáció": {
            "summary": (
                "A **Beatles** és a **Rolling Stones** vezette brit invázió megfordította a zenei irányt, miközben "
                "Magyarországon az **Illés**, az **Omega** és a Táncdalfesztivál sztárjai elindították a magyar nyelvű beatkorszakot. "
                "Ezzel párhuzamosan Aretha Franklin soul-klasszikusai, Bob Dylan és Jimi Hendrix forradalmasították a könnyűzenét."
            ),
            "milestone": "A konceptalbumok megjelenése, a magyar nyelvű beat születése és a társadalmi üzenetű dalszövegek."
        },
        "1970s – A Stadionrock, a Diszkó és a Magyar Rock Aranykora": {
            "summary": (
                "A hetvenes évek a zenei sokszínűség aranykora: a **Queen** szimfonikus stadionrockja, a Led Zeppelin és a Pink Floyd "
                "mellett a svéd **ABBA** és a Bee Gees diszkóláza uralta a világ tánctereit, itthon pedig az **LGT**, az **Omega**, "
                "a **Piramis**, a **Fonográf** és **Máté Péter** írták meg örökzöld klasszikusaikat."
            ),
            "milestone": "A szintetizátorok elterjedése, az arénakoncertek és az európai valamint magyar rockzene csúcskorszaka."
        },
        "1980s – Az MTV korszaka, a Szintipop és a Magyar Újhullám": {
            "summary": (
                "A videóklip vált a legfontosabb fegyverré: **Michael Jackson**, **Madonna** és **Prince** látványos "
                "produkciói mellett a brit szintipop (Depeche Mode, George Michael, U2) hódított, Magyarországon pedig "
                "a **Hungária**, az **Edda**, a **KFT**, a **Bikini**, az **R-GO** és a **Neoton Família** töltötte meg a stadionokat."
            ),
            "milestone": "A CD-lemez megjelenése, a szintetizátorok dominanciája és a globális videóklip-kultúra."
        },
        "1990s – Grunge, Britpop, Eurodance és a Magyar Megújulás": {
            "summary": (
                "A Nirvana grunge-hangzása után az Egyesült Királyságban az Oasis és a Blur vívott csatát, Európát az Eurodance "
                "táncoltatta meg, miközben itthon a rendszerváltás után a **Republic**, a **Bonanza Banzai**, a **Rapülők**, "
                "**Ákos**, **Charlie**, a **Tankcsapda** és a **Kispál és a Borz** új korszakot nyitott."
            ),
            "milestone": "A hip-hop mainstream áttörése, az elektronikus tánczene és a CD-eladások történelmi csúcsa."
        },
        "2000s – A Digitális forradalom, Pop-Rock és Modern R&B": {
            "summary": (
                "Az iPod és az MP3 korszakában Coldplay, Amy Winehouse, Adele, Beyoncé, Eminem és Rihanna uralták a listákat, "
                "miközben Magyarországon a **Quimby**, a **Hooligans**, a **30Y**, **Rúzsa Magdi** és a **Magna Cum Laude** "
                "vált a fesztiválok és rádiók meghatározó erejévé."
            ),
            "milestone": "A digitális zeneletöltés kezdete és a műfajok közötti határok elmosódása."
        },
        "2010s – A Streaming-korszak és a Globális Pop": {
            "summary": (
                "A Spotify és a YouTube átírta a zeneipart: Ed Sheeran, Taylor Swift, Bruno Mars, The Weeknd és Dua Lipa "
                "milliárdos lejátszásokat értek el, miközben itthon a **Halott Pénz**, a **Wellhello**, a **Bagossy Brothers Company**, "
                "a **Follow The Flow** és a **Punnany Massif** uralta a hazai fesztiválokat."
            ),
            "milestone": "A streaming-algoritmusok kora és a nem angol nyelvű slágerek globális visszatérése."
        },
        "2020s – Retro-reneszánsz, Latin Hullám és az Új Generáció": {
            "summary": (
                "A 80-as évek szintihangzásának újjászületése (The Weeknd, Dua Lipa), a modern salsa és latin slágerek "
                "(Bad Bunny, Rauw Alejandro, Marc Anthony), valamint itthon **Azahriah**, **Krúbi**, **Beton.Hofi**, "
                "**Carson Coma** és **Dzsúdló** stadiontöltő sikereinek évtizede."
            ),
            "milestone": "A közösségi platformok hatása és a magyar előadók történelmi arénarekordjai."
        }
    }

    sel_era = st.selectbox("Válassz egy évtizedet az áttekintéshez:", DECADES)
    era_key = [k for k in POP_ERAS.keys() if k.startswith(sel_era)][0]
    with st.container(border=True):
        st.markdown(f"### {era_key}")
        st.write(POP_ERAS[era_key]["summary"])
        st.info(f"**Korszakos mérföldkő:** {POP_ERAS[era_key]['milestone']}")

    era_songs = sorted([s for s in all_songs if s.get("decade") == sel_era], key=lambda x: x.get("rank", 999))
    st.markdown(f"**Rögzített slágerek ebből az évtizedből ({len(era_songs)} dal):**")
    for s in era_songs:
        with st.expander(f"#{s.get('rank', '?')} | {s.get('artist')} – {s.get('title')} ({s.get('year')})"):
            st.write(s.get("history", ""))
            if s.get("iconic_lyric"):
                st.caption(f"Idézet: „{s['iconic_lyric']}”")

    st.divider()

    st.subheader("🎯 Világ- és Magyar Sláger Kvíz: Háttérsztorik, idézetek és párbajok")
    if "pop_quiz_score" not in st.session_state:
        st.session_state.pop_quiz_score = 0
        st.session_state.pop_quiz_total = 0


    POP_CURATED_Q = [
        {
            "q": "Melyik 1958-as olasz dal lett az első nem angol nyelvű szerzemény, amely elnyerte az Év Dala Grammy-díjat?",
            "options": ["Domenico Modugno: Nel blu, dipinto di blu (Volare)", "Édith Piaf: Hymne à l'amour", "Jacques Brel: Ne me quitte pas", "Ritchie Valens: La Bamba"],
            "answer": "Domenico Modugno: Nel blu, dipinto di blu (Volare)",
            "info": "Az 1958-as Sanremói Dalfesztivál győztese az egész világon letarolta a slágerlistákat."
        },
        {
            "q": "Melyik 1958-as rock & roll dal került fel a Voyager űrszondák aranylemezére az emberiség zenei örökségeként?",
            "options": ["Chuck Berry: Johnny B. Goode", "Bill Haley: Rock Around the Clock", "Elvis Presley: Jailhouse Rock", "Little Richard: Tutti Frutti"],
            "answer": "Chuck Berry: Johnny B. Goode",
            "info": "Carl Sagan csapata választotta be 1977-ben a csillagközi utazásra induló aranylemezre."
        },
        {
            "q": "Melyik 1969-es magyar rockballadát dolgozta fel a Scorpions 'White Dove' címen és használta fel Kanye West is?",
            "options": ["Omega: Gyöngyhajú lány", "Illés: Az utcán", "Locomotiv GT: Ringasd el magad", "Bergendy: Iskolatáska"],
            "answer": "Omega: Gyöngyhajú lány",
            "info": "Presser Gábor és Adamis Anna szerzeménye minden idők legismertebb magyar dala a világon."
        }
    ]

    def build_pop_question(songs_list):
        story_songs = [s for s in songs_list if len(s.get("history", "")) > 50]
        lyric_songs = [s for s in songs_list if len(s.get("iconic_lyric", "")) > 10 and not s.get("iconic_lyric", "").startswith("(")]

        if len(story_songs) >= 4 and random.random() < 0.65:
            target = random.choice(story_songs)
            distractors = random.sample([s for s in story_songs if s != target], 3)
            masked = target["history"].replace(target.get("artist", ""), "[Az előadó]")
            correct = f"{target['artist']} – {target['title']}"
            opts = [correct] + [f"{d['artist']} – {d['title']}" for d in distractors]
            random.shuffle(opts)
            return {
                "type": "📖 Sláger-sztori nyomozó",
                "q": f"Melyik dalra illik ez a történet?\n\n*„{masked}”*",
                "options": opts,
                "answer": correct,
                "info": f"Évtized: {target.get('decade')} | Megjelenés: {target.get('year')} | Műfaj: {target.get('genre')}"
            }
        elif len(lyric_songs) >= 4 and random.random() < 0.5:
            target = random.choice(lyric_songs)
            distractors = random.sample([s for s in lyric_songs if s != target], 3)
            correct = f"{target['artist']} – {target['title']}"
            opts = [correct] + [f"{d['artist']} – {d['title']}" for d in distractors]
            random.shuffle(opts)
            return {
                "type": "💬 Dalszöveg-felismerő",
                "q": f"Melyik slágerből származik ez az ikonikus sor?\n\n*„{target['iconic_lyric']}”*",
                "options": opts,
                "answer": correct,
                "info": target.get("history", "")
            }
        else:
            cq = random.choice(POP_CURATED_Q)
            opts = list(cq["options"])
            random.shuffle(opts)
            return {
                "type": "🏆 Zenetörténeti kuriózum",
                "q": cq["q"],
                "options": opts,
                "answer": cq["answer"],
                "info": cq["info"]
            }

    pq1, pq2 = st.columns([3, 1])
    with pq2:
        st.metric("Pontszámod", f"{st.session_state.pop_quiz_score} / {st.session_state.pop_quiz_total}")
        if st.button("🔄 Új kérdés", use_container_width=True):
            st.session_state.pop_current_q = build_pop_question(all_songs)
            st.session_state.pop_answered = False

    if "pop_current_q" not in st.session_state:
        st.session_state.pop_current_q = build_pop_question(all_songs)
        st.session_state.pop_answered = False

    pcq = st.session_state.pop_current_q
    with pq1:
        st.caption(pcq["type"])
        st.markdown(f"#### {pcq['q']}")
        ans = st.radio("Válaszd ki a helyes dalt:", pcq["options"], key="pop_quiz_radio")
        if st.button("✅ Ellenőrzés") and not st.session_state.pop_answered:
            st.session_state.pop_answered = True
            st.session_state.pop_quiz_total += 1
            if ans == pcq["answer"]:
                st.session_state.pop_quiz_score += 1
                st.success(f"🎉 Telitalálat! **{pcq['answer']}**\n\n💡 {pcq['info']}")
            else:
                st.error(f"❌ Nem talált. A helyes válasz: **{pcq['answer']}**\n\n💡 {pcq['info']}")
# ==============================================================================
# 5. FÜL: SAJTÓVISSZHANG, STATISZTIKA & ELŐADÓI PORTRÉ
# ==============================================================================
with tab_press:
    st.header("📰 Sajtóvisszhang, Statisztikák & Előadói Portré")
    st.markdown(
        "Válassz ki egy dalt a gyűjteményből, és nézd meg az előadó publikus történetét, "
        "a korabeli kritikai fogadtatást és a slágerlista-statisztikákat!"
    )

    with st.sidebar:
        st.divider()
        st.markdown("### 🤖 AI Stúdió Beállítás")
        st.text_input(
            "Gemini API kulcs (opcionális):",
            type="password",
            key="user_gemini_key",
            help="Ha megadsz egy Google AI Studio kulcsot (vagy beteszed a Secrets-be GEMINI_API_KEY néven), élő sajtóelemzést és egyedi avatár-átiratokat generál."
        )

    if all_songs:
        sorted_for_select = sorted(
            all_songs,
            key=lambda x: (x.get("artist", ""), x.get("year", 9999), x.get("title", ""))
        )
        press_labels = [
            f"{s.get('artist', 'Ismeretlen')} – {s.get('title', 'Cím nélkül')} ({s.get('year', '?')}) [{s.get('decade', '?')} #{s.get('rank', '?')}]"
            for s in sorted_for_select
        ]

        default_press_idx = 0
        cur_s = st.session_state.get("current_selected_song")
        if cur_s:
            for idx, item in enumerate(sorted_for_select):
                if item.get("artist") == cur_s.get("artist") and item.get("title") == cur_s.get("title"):
                    default_press_idx = idx
                    break

        sel_press_idx = st.selectbox(
            "Válassz egy dalt az elemzéshez:",
            range(len(sorted_for_select)),
            index=default_press_idx,
            format_func=lambda i: press_labels[i],
            key="press_song_select"
        )
        p_song = sorted_for_select[sel_press_idx]
        p_artist = p_song.get("artist", "Ismeretlen")
        p_title = p_song.get("title", "Ismeretlen")
        p_year = p_song.get("year", "?")
        p_decade = p_song.get("decade", "?")
        p_genre = p_song.get("genre", "Egyéb")
        p_origin = p_song.get("origin", "Ismeretlen")

        # Katalógus-szintű statisztikák az előadóról
        artist_catalog = [s for s in all_songs if s.get("artist") == p_artist]
        best_rank = min((s.get("rank", 999) for s in artist_catalog), default="?")
        active_years = sorted({s.get("year") for s in artist_catalog if isinstance(s.get("year"), int)})
        span_str = (
            f"{active_years[0]}–{active_years[-1]}"
            if len(active_years) > 1
            else (str(active_years[0]) if active_years else str(p_year))
        )

        m1, m2, m3, m4 = st.columns(4)
        m1.metric("Slágerek a gyűjteményben", f"{len(artist_catalog)} dal")
        m2.metric("Legjobb évtizedes helyezés", f"#{best_rank}")
        m3.metric("Időszak a listán", span_str)
        m4.metric("Műfaj / Régió", f"{p_genre} ({p_origin})")

        st.divider()

        col_bio, col_press = st.columns(2)

        with col_bio:
            with st.container(border=True):
                st.subheader(f"👤 Előadói portré: {p_artist}")
                st.markdown(
                    f"**Származás:** {p_origin} | **Meghatározó korszak:** {p_decade}\n\n"
                    f"A(z) **{p_artist}** a(z) **{p_genre}** műfaj kiemelkedő alakja, amely összesen "
                    f"**{len(artist_catalog)}** ikonikus felvétellel szerepel a gyűjteményben. "
                    f"A kiválasztott *{p_title}* ({p_year}) a(z) {p_decade} évtized **#{p_song.get('rank', '?')}.** "
                    f"legjelentősebb slágereként került be a válogatásba."
                )
                if len(artist_catalog) > 1:
                    other_titles = [s.get("title") for s in artist_catalog if s.get("title") != p_title][:5]
                    st.info(f"**További kiemelt dalai a katalógusban:** {', '.join(other_titles)}")

                wiki_q = clean_query(f"{p_artist} zenekar énekes wikipedia")
                st.link_button(
                    "🔎 Publikus életrajz keresése",
                    f"https://google.com{wiki_q}",
                    use_container_width=True
                )

        with col_press:
            with st.container(border=True):
                st.subheader("🗞️ Korabeli sajtóvisszhang & fogadtatás")
                st.markdown(f"**Fókuszban:** *{p_artist} – {p_title}* ({p_year})")
                st.write(p_song.get("history", "Nincs rögzített háttértörténet."))
                if p_song.get("iconic_lyric"):
                    st.caption(f"💬 A sajtó által legtöbbet idézett sor: *„{p_song['iconic_lyric']}”*")

                review_q = clean_query(f"{p_artist} {p_title} review kritika")
                st.link_button(
                    "📰 Korabeli kritikák keresése",
                    f"https://google.com{review_q}",
                    use_container_width=True
                )

        st.divider()

        cache_key_press = f"press_ai_{p_artist}_{p_title}"
        if st.button("✨ Részletes Sajtóvisszhang, Statisztika & Életrajz generálása (AI)", type="primary", use_container_width=True, key="btn_ai_press"):
            prompt_press = (
                f"Írj egy magyar nyelvű, olvasmányos, szakmailag hiteles zenei magazin-összeállítást a következő dalról és előadóról:\n"
                f"Előadó: {p_artist}\nDal: {p_title} ({p_year}, {p_genre}, {p_origin})\n"
                f"Ismert háttér: {p_song.get('history', '')}\n\n"
                f"Tagold pontosan erre a 3 részre:\n"
                f"### 🎤 Az előadó / zenekar története\n"
                f"(Megalakulás/indulás, legfontosabb publikus életrajzi adatok, áttörés, zenei örökség – 4-5 tömör pontban.)\n\n"
                f"### 📰 Korabeli és későbbi sajtóvisszhang\n"
                f"(Hogyan fogadták a kritikusok és a zenei szaklapok a megjelenéskor? Mit írt róla a korabeli sajtó, és hogyan változott a megítélése az évtizedek alatt?)\n\n"
                f"### 📈 Slágerlista- és eladási statisztikák\n"
                f"(Milyen listavezető helyezéseket ért el, milyen arany/platina minősítéseket vagy díjakat kapott, és hol használták fel filmekben vagy feldolgozásokban?)"
            )
            with st.spinner("Zenei archívumok és korabeli kritikák feldolgozása..."):
                ai_res = call_gemini_optional(prompt_press)
                if ai_res:
                    st.session_state[cache_key_press] = ai_res
                else:
                    st.warning(
                        "💡 **Tipp:** Add meg a bal oldali sávban a **Gemini API kulcsodat** (vagy tedd be a Streamlit Secrets-be `GEMINI_API_KEY` néven), "
                        "és az AI valós időben megírja a teljes sajtótörténeti elemzést és az előadó részletes portréját! "
                        "Addig is fentebb látod a katalógus-adatokból összeállított profilt."
                    )

        if cache_key_press in st.session_state:
            with st.container(border=True):
                st.markdown(st.session_state[cache_key_press])
# ==============================================================================
# 6. FÜL: „MI LENNE, HA?” AI AVATÁR & INTERAKTÍV HANGSZINTETIZÁTOR STÚDIÓ
# ==============================================================================
with tab_avatar:
    st.header("🎭 „Mi lenne, ha?” – Zenei Avatár & Stílus Átalakító Stúdió")
    st.markdown(
        "Alakíts át ikonikus slágereket más zenei stílusba **helyben, előfizetés nélkül** a beépített "
        "Python hangszintetizátorral, vagy tervezz meg teljes stúdió-feldolgozásokat!"
    )

    # --------------------------------------------------------------------------
    # 1. RÉSZ: VALÓDI PYTHON HANGSZINTETIZÁTOR (ELŐFIZETÉS NÉLKÜL, AZONNALI LEJÁTSZÁS)
    # --------------------------------------------------------------------------
    import io
    import math
    import wave
    import struct

    NOTE_FREQS = {
        "R": 0.0,
        "G3": 196.00, "A3": 220.00, "B3": 246.94,
        "C4": 261.63, "C#4": 277.18, "D4": 293.66, "D#4": 311.13,
        "E4": 329.63, "F4": 349.23, "F#4": 369.99, "G4": 392.00,
        "G#4": 415.30, "A4": 440.00, "A#4": 466.16, "B4": 493.88,
        "C5": 523.25, "C#5": 554.37, "D5": 587.33, "D#5": 622.25,
        "E5": 659.25, "F5": 698.46, "F#5": 739.99, "G5": 783.99, "A5": 880.00
    }

    BUILT_IN_MELODIES = {
        "👑 Queen – We Will Rock You (Ikonikus riff & refrén)": [
            ("G4", 0.35), ("F#4", 0.35), ("E4", 0.35), ("D4", 0.35),
            ("E4", 0.5), ("E4", 0.5), ("R", 0.2),
            ("G4", 0.35), ("F#4", 0.35), ("E4", 0.35), ("D4", 0.35),
            ("E4", 0.5), ("E4", 0.5)
        ],
        "🇭🇺 Omega – Gyöngyhajú lány (Főtéma)": [
            ("E4", 0.45), ("G4", 0.45), ("A4", 0.9), ("G4", 0.45), ("E4", 0.45),
            ("D4", 0.9), ("R", 0.15),
            ("E4", 0.45), ("G4", 0.45), ("A4", 0.7), ("B4", 0.35), ("A4", 0.45), ("G4", 0.45),
            ("E4", 1.0)
        ],
        "🎸 Bill Haley – Rock Around the Clock (Boogie dallam)": [
            ("C4", 0.3), ("E4", 0.3), ("G4", 0.3), ("A4", 0.3),
            ("A#4", 0.3), ("A4", 0.3), ("G4", 0.3), ("E4", 0.3),
            ("F4", 0.3), ("A4", 0.3), ("C5", 0.3), ("D5", 0.3),
            ("C5", 0.3), ("A4", 0.3), ("G4", 0.6)
        ],
        "🕺 Michael Jackson – Billie Jean (Legendás basszus & ének)": [
            ("F#4", 0.25), ("C#4", 0.25), ("E4", 0.25), ("F#4", 0.25),
            ("E4", 0.25), ("C#4", 0.25), ("B3", 0.25), ("C#4", 0.25),
            ("F#4", 0.25), ("C#4", 0.25), ("E4", 0.25), ("F#4", 0.25),
            ("E4", 0.25), ("C#4", 0.25), ("B3", 0.25), ("C#4", 0.25)
        ],
        "🇸🇪 ABBA – Dancing Queen (Refrén dallam)": [
            ("B4", 0.4), ("A4", 0.4), ("F#4", 0.6), ("R", 0.1),
            ("B4", 0.4), ("A4", 0.4), ("F#4", 0.6), ("R", 0.1),
            ("A4", 0.35), ("G#4", 0.35), ("F#4", 0.35), ("E4", 0.35), ("F#4", 0.8)
        ],
        "🎹 Beethoven / Chuck Berry – Örömóda Rock-átirat": [
            ("E4", 0.35), ("E4", 0.35), ("F4", 0.35), ("G4", 0.35),
            ("G4", 0.35), ("F4", 0.35), ("E4", 0.35), ("D4", 0.35),
            ("C4", 0.35), ("C4", 0.35), ("D4", 0.35), ("E4", 0.35),
            ("E4", 0.55), ("D4", 0.2), ("D4", 0.7)
        ],
        "✍️ Saját dallam írása (Írd be a hangjegyeket!)": []
    }

    SYNTH_AVATARS = {
        "🕹️ 8-bites Retro Videójáték (Nintendo / C64 Chiptune)": {
            "wave": "square",
            "tempo_mult": 0.85,
            "octave_shift": 1.0,
            "desc": "Pattogós, nosztalgikus 80-as évekbeli videójáték-hangzás (négyszöghullám)."
        },
        "🎸 Torzított Stadionrock Gitár (Overdrive Riff)": {
            "wave": "overdrive",
            "tempo_mult": 0.9,
            "octave_shift": 0.5,
            "desc": "Mélyebb fekvésű, túlhajtott, zúzós elektromos gitárhangzás."
        },
        "🎹 80-as Évek Szintipop (Meleg Analóg Szinti)": {
            "wave": "sawtooth",
            "tempo_mult": 1.0,
            "octave_shift": 1.0,
            "desc": "Klasszikus analóg szintetizátor hangszín (fűrészfog-hullám)."
        },
        "🎶 Klasszikus Zenedoboz & Harangjáték (Lassú, meghitt)": {
            "wave": "musicbox",
            "tempo_mult": 1.35,
            "octave_shift": 2.0,
            "desc": "Magas, csilingelő, lassított zenedoboz-feldolgozás."
        }
    }

    def synthesize_wav(notes_list, style_cfg):
        sample_rate = 22050
        buf = io.BytesIO()
        wav_file = wave.open(buf, "wb")
        wav_file.setnchannels(1)
        wav_file.setsampwidth(2)
        wav_file.setframerate(sample_rate)

        wave_type = style_cfg["wave"]
        tempo_mult = style_cfg["tempo_mult"]
        oct_shift = style_cfg["octave_shift"]

        frames = bytearray()
        for note_name, dur in notes_list:
            freq = NOTE_FREQS.get(note_name.upper(), 0.0) * oct_shift
            actual_dur = dur * tempo_mult
            num_samples = int(sample_rate * actual_dur)

            for i in range(num_samples):
                t = i / sample_rate
                # Lágy felfutás és lecsengés, hogy ne kattogjon
                env = 1.0
                if i < 300:
                    env = i / 300.0
                elif i > num_samples - 600:
                    env = max(0.0, (num_samples - i) / 600.0)

                if freq <= 0:
                    val = 0.0
                else:
                    phase = (freq * t) % 1.0
                    if wave_type == "square":
                        val = 0.6 if phase < 0.5 else -0.6
                    elif wave_type == "sawtooth":
                        val = (2.0 * phase - 1.0) * 0.7
                    elif wave_type == "overdrive":
                        raw = math.sin(2.0 * math.pi * freq * t) * 3.0
                        val = max(-0.85, min(0.85, raw))
                    else:  # musicbox
                        decay = math.exp(-4.0 * t)
                        val = math.sin(2.0 * math.pi * freq * t) * decay * 0.9

                sample_int = int(val * env * 14000)
                frames.extend(struct.pack("<h", max(-32767, min(32767, sample_int))))

        wav_file.writeframes(bytes(frames))
        wav_file.close()
        return buf.getvalue()

    with st.container(border=True):
        st.subheader("🎹 1. Játékos Dallam-Átalakító (Azonnal meghallgatható, 100% ingyenes!)")
        st.caption("Válassz egy ismert sláger-témát és egy zenei stílust – a Python azonnal újraszintetizálja és lejátssza!")

        sc1, sc2 = st.columns(2)
        with sc1:
            chosen_melody_name = st.selectbox(
                "Válassz egy ismert dallamot:",
                list(BUILT_IN_MELODIES.keys()),
                key="synth_melody_sel"
            )
        with sc2:
            chosen_synth_style = st.selectbox(
                "Milyen stílusban szólaljon meg?",
                list(SYNTH_AVATARS.keys()),
                key="synth_style_sel"
            )

        st.info(f"🎛️ **Hangzás:** {SYNTH_AVATARS[chosen_synth_style]['desc']}")

        active_notes = BUILT_IN_MELODIES[chosen_melody_name]
        if chosen_melody_name.startswith("✍️"):
            custom_str = st.text_input(
                "Írj be hangjegyeket szóközzel elválasztva (pl. C4 D4 E4 G4 E4 D4 C4):",
                value="C4 E4 G4 A4 G4 E4 C4 R D4 F4 A4 G4 E4 C4"
            )
            active_notes = [(tok.strip(), 0.35) for tok in custom_str.split() if tok.strip()]

        if st.button("🔊 Átalakítás és Lejátszás most!", type="primary", use_container_width=True, key="btn_play_synth"):
            if active_notes:
                wav_bytes = synthesize_wav(active_notes, SYNTH_AVATARS[chosen_synth_style])
                st.audio(wav_bytes, format="audio/wav")
                st.download_button(
                    "⬇️ Feldolgozás letöltése (WAV hangfájl)",
                    data=wav_bytes,
                    file_name="avatar_remix.wav",
                    mime="audio/wav",
                    use_container_width=True
                )
            else:
                st.warning("Adj meg legalább néhány hangjegyet!")

    st.divider()

    # --------------------------------------------------------------------------
    # 2. RÉSZ: „MI LENNE, HA?” KREATÍV STÚDIÓ-VÍZIÓ ÉS UDIO/SUNO PROMPT GENERÁTOR
    # --------------------------------------------------------------------------
    st.subheader("🎬 2. „Mi lenne, ha?” – Stúdió Koncepció & Udio/Suno Stílusleíró")

    AVATAR_PROFILES = {
        "👑 A Stadionrock Királya (70-es évekbeli teátrális tenor)": {
            "voice": "4 oktávos, kristálytiszta, operai drámaisággal szárnyaló férfi tenor",
            "style": "Szimfonikus stadionrock, többszólamú kórusbetétek, zongora-bevezető és torzított szólógitár",
            "signature": "Közönségénekeltető 'Éó-ó!' kiállások, drámai tempóváltás a refrén előtt",
            "suno_prompt": "1970s theatrical British stadium rock, soaring operatic male tenor vocals, grand piano, layered choir harmonies, dramatic electric guitar solo, anthemic arena sound"
        },
        "🎷 A Füstös Bár-Díva (Éjféli jazz & soul klub)": {
            "voice": "Bársonyos, mély, enyhén fátyolos női alt hang, érzéki hajlításokkal",
            "style": "Lassú, füstös éjszakai jazz-ballada, nagybőgő, seprűs dob, zongora és szaxofonszóló",
            "signature": "Intim suttogás a verzében, majd libabőrös, erőteljes soul-kitörés a fináléban",
            "suno_prompt": "Smoky late-night jazz lounge ballad, velvety deep female alto vocals, upright double bass, brushed drums, warm Rhodes piano, soulful saxophone solo, intimate club vibe"
        },
        "🎹 A 80-as Évek Szintipop Úttörője (Neon & New Wave)": {
            "voice": "Melankolikus, mély férfi bariton, visszhangosított (reverb) stúdióhangzással",
            "style": "1984-es analóg szintipop, lüktető basszusszinti, elektronikus dobgép és hideg neon-hangulat",
            "signature": "Hipnotikus, ismétlődő szintetizátor-riff és drámai refrén-robbanás",
            "suno_prompt": "1980s dark synthpop new wave, melancholic deep male baritone vocals, analog Moog bassline, gated reverb snare drum machine, atmospheric retro synthesizers"
        },
        "🎻 A Táncdalfesztivál Legendája (60-as évekbeli magyar nagyzenekar)": {
            "voice": "Elegáns, tiszta artikulációjú, érzelmes klasszikus táncdalénekes",
            "style": "1968-as budapesti stúdió-nagyzenekar: vonóskar, fúvósok, hammond orgona és elegáns keringő/beat lüktetés",
            "signature": "Teátrális kézmozdulatokat idéző, felemelő nagyzenekari finálé",
            "suno_prompt": "1960s classic European festival pop, elegant dramatic crooner vocals, lush orchestral strings, brass section, vintage Hammond organ, nostalgic vinyl warmth"
        },
        "🎸 A Rekedtes Blues-Vándor (Delta & Akusztikus Rock)": {
            "voice": "Élettől megfáradt, karcos, mélyről jövő rekedtes blues-hang",
            "style": "Nyers akusztikus slide-gitár, lábdobogás, síró szájharmonika és tábortűz-hangulat",
            "signature": "Lassú, súlyos gitárpengetés, minden egyes szónak súlya van",
            "suno_prompt": "Gritty acoustic Delta blues rock, raspy weathered male vocals, resonator slide guitar, stomping foot percussion, wailing harmonica, raw live recording"
        },
        "💃 A Modern Latin & Salsa Szupersztár (Karibi fesztivál)": {
            "voice": "Szenvedélyes, energikus, ritmusos latin pop- és salsa-énekes",
            "style": "Forró karibi salsa és modern latin pop: kongák, timbales, tüzes trombiták és táncolható montuno zongora",
            "signature": "Tüzes fúvós-kiállások és ellenállhatatlan tánctéri ritmusváltás",
            "suno_prompt": "Vibrant modern Latin salsa fusion, passionate energetic vocals, syncopated piano montuno, fiery brass trumpets, congas, timbales, tropical dancefloor groove"
        }
    }

    if all_songs:
        sorted_av_songs = sorted(
            all_songs,
            key=lambda x: (x.get("artist", ""), x.get("year", 9999), x.get("title", ""))
        )
        song_labels_av = [
            f"{s.get('artist', 'Ismeretlen')} – {s.get('title', 'Cím nélkül')} ({s.get('year', '?')}) [{s.get('decade', '?')}]"
            for s in sorted_av_songs
        ]

        default_av_idx = 0
        cur_s_av = st.session_state.get("current_selected_song")
        if cur_s_av:
            for idx, item in enumerate(sorted_av_songs):
                if item.get("artist") == cur_s_av.get("artist") and item.get("title") == cur_s_av.get("title"):
                    default_av_idx = idx
                    break

        av_c1, av_c2 = st.columns(2)
        with av_c1:
            sel_av_song_idx = st.selectbox(
                "1️⃣ Válaszd ki az eredeti slágert:",
                range(len(sorted_av_songs)),
                index=default_av_idx,
                format_func=lambda i: song_labels_av[i],
                key="avatar_song_select"
            )
        with av_c2:
            chosen_avatar_name = st.selectbox(
                "2️⃣ Válaszd ki az új előadó Avatárt & Stílust:",
                list(AVATAR_PROFILES.keys()),
                key="avatar_profile_select"
            )

        orig_song = sorted_av_songs[sel_av_song_idx]
        av_data = AVATAR_PROFILES[chosen_avatar_name]

        with st.container(border=True):
            st.markdown(f"#### 🎛️ Stúdió Koncepció: *{orig_song.get('title')}* ➡️ {chosen_avatar_name}")
            st.markdown(
                f"- **Eredeti verzió:** {orig_song.get('artist')} ({orig_song.get('year')}, *{orig_song.get('genre')}*)\n"
                f"- **Új énekkarakter:** {av_data['voice']}\n"
                f"- **Új hangszerelés:** {av_data['style']}\n"
                f"- **Jellegzetes stúdió-csavar:** {av_data['signature']}"
            )

        st.caption("Tiszta, szerzői jog-biztos stílusleíró AI zene-generátorokhoz:")
        st.code(av_data["suno_prompt"], language="text")

