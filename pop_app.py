import streamlit as st
import pandas as pd
import unicodedata
import random
import glob
import json
import os
from collections import Counter

# 1. Oldalbeállítás (Mindig az első Streamlit parancs!)
st.set_page_config(
    page_title="Könnyűzenei Világslágerek Top 500 (1950–2020s)",
    page_icon="📻",
    layout="wide"
)

# 2. Jelszavas védelem (ha nem szeretnéd, ezt a blokkot nyugodtan törölheted)
if "pop_authenticated" not in st.session_state:
    st.session_state.pop_authenticated = False

if not st.session_state.pop_authenticated:
    pwd = st.text_input("Add meg a belépési jelszót:", type="password")
    expected_pwd = st.secrets.get("APP_PASSWORD", "slager2026")
    if pwd == expected_pwd:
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
    "USA",
    "Egyesült Királyság",
    "Európa (Svédország / Franciaország / Olaszország / stb.)",
    "Világ / Egyéb"
]

GENRES = [
    "Rock & Roll", "Vocal Jazz / Swing", "Chanson", "Pop / Klasszikus Pop",
    "Rock / Klasszikus Rock", "Diszkó / Funk", "New Wave / Szintipop",
    "Hard Rock / Metal", "R&B / Soul", "Hip-Hop", "Indie / Alternatív",
    "Elektronikus / Dance", "Latin Pop / Rock", "Instrumentális / Jazz Fusion"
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
                    songs.extend(data)
        except Exception as e:
            st.error(f"Hiba a(z) {filepath} beolvasásakor: {e}")
    return songs

def clean_query(text):
    nfkd = unicodedata.normalize("NFKD", str(text))
    ascii_text = "".join([c for c in nfkd if c.isalnum() or c == " "])
    return "+".join(ascii_text.split())

def build_yt_url(query_text):
    q = clean_query(query_text)
    return "https://youtube.com" + "/results?search_query=" + q

def build_lyrics_url(artist, title):
    q = clean_query(f"{artist} {title} lyrics")
    return "https://genius.com" + "/search?q=" + q

def build_chords_url(artist, title):
    q = clean_query(f"{artist} {title}")
    return "https://ultimate-guitar.com" + "/search.php?search_type=title&value=" + q

if "added_songs" not in st.session_state:
    st.session_state.added_songs = []

all_songs = load_all_songs() + st.session_state.added_songs

st.title("📻 Nemzetközi Könnyűzenei Világslágerek (1950–2020s)")
st.markdown(
    f"Jelenleg **{len(all_songs)} ikonikus világsláger** érhető el a gyűjteményben – "
    "Frank Sinatrától a Queenen és az ABBÁ-n át a modern klasszikusokig."
)

tab_browse, tab_add, tab_history = st.tabs([
    "🎵 Slágerek Böngészése",
    "➕ Új Sláger Hozzáadása",
    "🕰️ Zenei Időutazás & Kvíz"
])

# ==============================================================================
# 1. FÜL: SLÁGEREK BÖNGÉSZÉSE + MEGLEPETÉS SLÁGER RÁDIÓ
# ==============================================================================
with tab_browse:
    st.sidebar.header("🔍 Szűrés és Keresés")
    selected_decade = st.sidebar.selectbox("Évtized választása:", ["Összes évtized"] + DECADES)
    selected_origin = st.sidebar.selectbox("Régió / Ország:", ["Összes régió", "USA", "Egyesült Királyság", "Európa", "Világ"])
    search_q = st.sidebar.text_input("Keresés (előadó, dalcím, műfaj):", placeholder="pl. Sinatra, Queen, ABBA, 1975...")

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

        st.markdown("### 📖 A dal története és nemzetközi sikere")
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
# 2. FÜL: ÚJ SLÁGER HOZZÁADÁSA
# ==============================================================================
with tab_add:
    st.subheader("➕ Új világsláger hozzáadása a katalógushoz")
    st.markdown("Vedd fel a kedvenc slágereidet, és töltsd le a frissített JSON fájlt GitHubhoz!")

    with st.form("add_song_form", clear_on_submit=True):
        c1, c2 = st.columns(2)
        with c1:
            new_artist = st.text_input("Előadó / Zenekar (pl. Queen)*")
            new_title = st.text_input("Dal címe (pl. Bohemian Rhapsody)*")
            new_decade = st.selectbox("Évtized*", DECADES, index=2)
            new_year = st.number_input("Megjelenés éve", min_value=1950, max_value=2026, value=1975)
        with c2:
            new_rank = st.number_input("Évtizeden belüli rangsor", min_value=1, max_value=500, value=1)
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
# 3. FÜL: ZENEI IDŐUTAZÁS, ELŐADÓI ÉLETMŰ & KVÍZ
# ==============================================================================
with tab_history:
    st.header("🕰️ Könnyűzenei időutazás: Frank Sinatrától napjainkig")
    st.markdown(
        "Fedezd fel a 20. és 21. század legnagyobb nemzetközi slágereinek korszakait, "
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
        "1960s – A Brit Invázió, a Soul és a Woodstock-generáció": {
            "summary": (
                "A **Beatles** és a **Rolling Stones** vezette brit invázió megfordította a zenei irányt: Európa hódította meg Amerikát. "
                "Ezzel párhuzamosan a Motown kiadó (Supremes, Marvin Gaye), Aretha Franklin soul-klasszikusai, valamint Bob Dylan "
                "és Jimi Hendrix forradalmasították a dalszövegírást és a stúdiótechnikát."
            ),
            "milestone": "A stúdió mint hangszer (konceptalbumok), a pszichedelikus rock és a társadalmi üzenetű dalszövegek."
        },
        "1970s – A Stadionrock, a Diszkó és a Svéd Popcsoda (ABBA & Queen)": {
            "summary": (
                "A hetvenes évek a zenei sokszínűség aranykora: a **Queen** szimfonikus stadionrockja, a Led Zeppelin és a Pink Floyd "
                "monumentális albumai mellett a svéd **ABBA** tökéletesre csiszolt popdalai és a Bee Gees diszkóláza uralta "
                "a világ tánctereit, miközben Stevie Wonder és Elton John sorra írta az örökzöldeket."
            ),
            "milestone": "A szintetizátorok elterjedése, az arénakoncertek és az európai popzene világsikere."
        },
        "1980s – Az MTV korszaka, a Szintipop és a Pop Királyai": {
            "summary": (
                "A videóklip vált a legfontosabb fegyverré: **Michael Jackson** (Thriller), **Madonna** és **Prince** látványos "
                "produkciói mellett a brit szintipop és new wave (Depeche Mode, Eurythmics, George Michael, U2) meghatározta "
                "az évtized hangzását, amelyet az 1985-ös Live Aid koncert koronázott meg."
            ),
            "milestone": "A CD-lemez megjelenése, a dobgépek és szintetizátorok dominanciája, valamint a globális videóklip-kultúra."
        },
        "1990s – Grunge, Britpop, Eurodance és R&B": {
            "summary": (
                "A Nirvana nyers grunge-hangzása után az Egyesült Királyságban az Oasis és a Blur (Britpop) vívott csatát, "
                "Európát az Eurodance slágerek (Ace of Base, Haddaway) táncoltatták meg, miközben Whitney Houston, Céline Dion, "
                "a Backstreet Boys és Tupac/Dr. Dre új csúcsokra vitték a popot, az R&B-t és a hip-hopot."
            ),
            "milestone": "A hip-hop mainstream áttörése, az elektronikus tánczene és a CD-eladások történelmi csúcsa."
        },
        "2000s – A Digitális forradalom, Pop-Rock és Modern R&B": {
            "summary": (
                "Az iPod és az MP3 korszakában Coldplay, Amy Winehouse, Adele, Beyoncé, Eminem és Rihanna uralták a listákat, "
                "miközben a modern pop-rock (Linkin Park, Green Day, The Killers) és az elektronikus zene (Daft Punk) "
                "új hangzásokat hozott a rádiókba."
            ),
            "milestone": "A digitális zeneletöltés kezdete és a műfajok közötti határok elmosódása."
        },
        "2010s – A Streaming-korszak és a Globális Pop": {
            "summary": (
                "A Spotify és a YouTube átírta a zeneipart: Ed Sheeran, Taylor Swift, Bruno Mars, The Weeknd és Dua Lipa "
                "milliárdos lejátszásokat értek el, miközben a latin pop (Despacito) és a K-pop (BTS) nyelvi határok nélkül "
                "hódította meg a világot."
            ),
            "milestone": "A streaming-algoritmusok kora és a nem angol nyelvű slágerek globális visszatérése."
        },
        "2020s – Retro-reneszánsz és a TikTok-slágerek": {
            "summary": (
                "A 80-as évek szintihangzásának újjászületése (The Weeknd: Blinding Lights, Dua Lipa), Billie Eilish "
                "minimalista hálószoba-popja és a közösségi médián keresztül pillanatok alatt világsikerré váló dalok évtizede."
            ),
            "milestone": "A rövid videós platformok hatása és a klasszikus évtizedek hangzásának modern újraértelmezése."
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

    st.subheader("🎯 Világsláger Kvíz: Háttérsztorik, idézetek és párbajok")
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
            "q": "Melyik 1959-es belga sanzonklasszikus zongorakíséretét inspirálta Liszt Ferenc 6. magyar rapszódiája?",
            "options": ["Jacques Brel: Ne me quitte pas", "Édith Piaf: Hymne à l'amour", "Frank Sinatra: Come Fly with Me", "Bobby Darin: Mack the Knife"],
            "answer": "Jacques Brel: Ne me quitte pas",
            "info": "A dal angolul 'If You Go Away' címen is világsiker lett, több száz előadó feldolgozta."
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
                "q": f"Melyik világslágerből származik ez az ikonikus sor?\n\n*„{target['iconic_lyric']}”*",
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
