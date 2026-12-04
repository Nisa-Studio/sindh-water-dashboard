import base64
import re
from pathlib import Path

import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

try:
    import statsmodels  # noqa: F401
    HAS_STATSMODELS = True
except Exception:
    HAS_STATSMODELS = False


def stretch():
    """Full-width argument that works on both old and new Streamlit versions."""
    try:
        major, minor = (int(p) for p in st.__version__.split(".")[:2])
        new_api = (major, minor) >= (1, 50)
    except Exception:
        new_api = True
    return {"width": "stretch"} if new_api else {"use_container_width": True}


# =====================================================
# 1. PAGE CONFIGURATION
# =====================================================

st.set_page_config(
    page_title="Sindh Water Quality Intelligence",
    layout="wide",
    initial_sidebar_state="expanded",
)

# Put this app.py next to your Excel file (this is what works after deployment).
# The old Windows folder is kept as a second option for running on your own laptop.
CANDIDATE_DIRS = [
    Path(__file__).resolve().parent,
    Path(r"C:\Users\Nisa\Desktop\Sindh_Water_Quality_Analysis"),
]
DATA_NAME = "Sindh_Water_Quality_Cleaned.xlsx"

BASE_DIR = next((d for d in CANDIDATE_DIRS if (d / DATA_NAME).exists()), CANDIDATE_DIRS[0])
DATA_FILE = BASE_DIR / DATA_NAME

# =====================================================
# 2. COLOURS
# =====================================================

INK = "#16324F"        # text and headings
LAGOON = "#2A7F95"     # primary accent
SEAFOAM = "#7CCBB9"
SKY = "#5FA8D3"
PERIWINKLE = "#8C9EE8"
BLUSH = "#E8A5B3"
SUN = "#F2C78A"
SAFE = "#4FB59A"
UNSAFE = "#D96C7F"
NEUTRAL = "#8A9BAE"

COLORS = [LAGOON, PERIWINKLE, BLUSH, SEAFOAM, SUN, INK, "#B7A6E0", SKY]
WQI_SCALE = [[0, SEAFOAM], [0.35, SKY], [0.7, SUN], [1, UNSAFE]]


# =====================================================
# 3. BACKGROUND + THEME
# =====================================================

def image_to_base64(file_bytes):
    return base64.b64encode(file_bytes).decode()


def inject_css(bg_mode, image_b64=None, image_url="", bubbles=True, image_mime="image/jpeg"):
    # The slow "tide" animation only suits the gradient. A photo must keep background-size: cover.
    animation = "background-size: 300% 300%; animation: tide 50s ease infinite;"

    if bg_mode == "Custom image (upload)" and image_b64:
        background = (
            f"linear-gradient(rgba(232,241,246,.80), rgba(232,241,246,.92)), "
            f"url(data:{image_mime};base64,{image_b64}) center/cover fixed no-repeat"
        )
        animation = ""
    elif bg_mode == "Image from URL" and image_url.strip():
        safe_url = image_url.strip().replace("'", "%27").replace(")", "%29").replace("\\", "")
        background = (
            f"linear-gradient(rgba(232,241,246,.80), rgba(232,241,246,.92)), "
            f"url('{safe_url}') center/cover fixed no-repeat"
        )
        animation = ""
    else:
        background = "linear-gradient(135deg, #E6F0F5, #D3E5EE, #E7E3F3, #D8EAE8, #E6F0F5)"

    bubble_html = ""
    if bubbles:
        spans = []
        sizes = [14, 26, 10, 34, 18, 22, 12, 30, 16, 24]
        for i, s in enumerate(sizes):
            left = 5 + i * 9.5
            delay = (i * 1.7) % 11
            dur = 14 + (i * 2.3) % 12
            spans.append(
                f'<span class="bubble" style="left:{left}%;width:{s}px;height:{s}px;'
                f'animation-delay:-{delay}s;animation-duration:{dur}s;"></span>'
            )
        bubble_html = '<div class="bubbles">' + "".join(spans) + "</div>"

    css = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Cormorant+Garamond:wght@500;600;700&family=Manrope:wght@400;500;600;700&display=swap');

.stApp, .stMarkdown, p, label, input, textarea, button, li,
[data-testid="stSidebar"], [data-testid="stMetric"] {
    font-family: 'Manrope', system-ui, sans-serif;
}

.stApp {
    background: __BG__;
    __ANIM__
    color: #16324F;
}
@keyframes tide {
    0%   { background-position: 0% 50%; }
    50%  { background-position: 100% 50%; }
    100% { background-position: 0% 50%; }
}

header[data-testid="stHeader"] { background: transparent; }
footer { visibility: hidden; }

.block-container { padding-top: 1.5rem; padding-bottom: 3rem; max-width: 1500px; position: relative; z-index: 2; }

h1, h2, h3, h4 {
    font-family: 'Cormorant Garamond', Georgia, serif !important;
    color: #16324F !important; letter-spacing: -0.005em; font-weight: 600 !important;
}
h2 { font-size: 2rem !important; }
h3 { font-size: 1.6rem !important; }
p, li, .stCaption, [data-testid="stCaptionContainer"] { color: #44607A !important; }
label, .stSelectbox label, .stMultiSelect label, .stSlider label, .stRadio label, .stToggle label {
    color: #2A6F85 !important; font-weight: 600; font-size: 0.86rem;
}

/* ---------- bubbles ---------- */
.bubbles { position: fixed; inset: 0; pointer-events: none; z-index: 1; overflow: hidden; }
.bubble {
    position: absolute; bottom: -60px; border-radius: 50%;
    background: radial-gradient(circle at 30% 30%, rgba(255,255,255,.95), rgba(140,158,232,.16));
    border: 1px solid rgba(42,127,149,.22);
    animation: rise linear infinite;
}
@keyframes rise {
    0%   { transform: translateY(0) translateX(0); opacity: 0; }
    10%  { opacity: .9; }
    50%  { transform: translateY(-55vh) translateX(18px); }
    100% { transform: translateY(-115vh) translateX(-12px); opacity: 0; }
}

/* ---------- hero ---------- */
.hero {
    position: relative; overflow: hidden; border-radius: 26px;
    padding: 54px 44px 100px 44px; margin-bottom: 28px;
    background: linear-gradient(120deg, #16324F 0%, #2A7F95 62%, #5FA8D3 100%);
    box-shadow: 0 18px 40px rgba(22,50,79,.18);
}
.hero h1 {
    font-size: 56px !important; font-weight: 700 !important; line-height: 1.05;
    margin: 0 0 12px 0; color: #FFFFFF !important;
}
.hero p { font-size: 17px; max-width: 700px; margin: 0; color: #DCEFF3 !important; line-height: 1.6; }
.waves { position: absolute; left: 0; bottom: 0; width: 200%; height: 70px; opacity: .55; animation: drift 16s linear infinite; }
.waves.two { opacity: .28; height: 54px; animation-duration: 26s; animation-direction: reverse; }
@keyframes drift { from { transform: translateX(0); } to { transform: translateX(-50%); } }

/* ---------- glass panels ---------- */
.glass {
    background: rgba(255,255,255,.62);
    border: 1px solid rgba(255,255,255,.9);
    border-radius: 18px; padding: 18px 22px;
    backdrop-filter: blur(14px);
    box-shadow: 0 10px 28px rgba(22,50,79,.07);
}
.kpi { text-align: left; transition: transform .2s ease, box-shadow .2s ease; }
.kpi:hover { transform: translateY(-3px); box-shadow: 0 16px 34px rgba(22,50,79,.12); }
.kpi .label { font-size: 13px; color: #5B7690; margin-bottom: 2px; font-weight: 600; }
.kpi .value { font-family: 'Cormorant Garamond', Georgia, serif; font-size: 44px; font-weight: 700; color: #16324F; line-height: 1.1; }
.kpi .sub   { font-size: 12.5px; color: #2A7F95; margin-top: 2px; font-weight: 500; }

.insight { border-left: 5px solid #7CCBB9; color: #44607A; }
.insight.warn { border-left-color: #F2C78A; }
.insight.bad  { border-left-color: #D96C7F; }
.insight b { color: #16324F; }

/* ---------- sidebar ---------- */
[data-testid="stSidebar"] {
    background: rgba(255,255,255,.58);
    border-right: 1px solid rgba(255,255,255,.9);
    backdrop-filter: blur(16px);
}

/* ---------- charts and tables ---------- */
div[data-testid="stPlotlyChart"] {
    background: rgba(255,255,255,.62);
    border: 1px solid rgba(255,255,255,.9);
    border-radius: 18px; padding: 8px;
    box-shadow: 0 10px 28px rgba(22,50,79,.06);
}
div[data-testid="stDataFrame"] { border: 1px solid rgba(22,50,79,.1); border-radius: 14px; overflow: hidden; }

/* ---------- tabs ---------- */
.stTabs [data-baseweb="tab-list"] { gap: 6px; }
.stTabs [data-baseweb="tab"] {
    background: rgba(255,255,255,.45); border-radius: 999px; padding: 8px 20px;
    color: #44607A; font-weight: 600;
}
.stTabs [aria-selected="true"] {
    background: #FFFFFF !important; color: #16324F !important;
    box-shadow: 0 4px 12px rgba(22,50,79,.1);
}
.stTabs [data-baseweb="tab-highlight"] { display: none; }

/* ---------- buttons ---------- */
.stDownloadButton button, .stButton button {
    background: linear-gradient(90deg, #2A7F95, #8C9EE8); color: #FFFFFF; border: 0;
    font-weight: 600; border-radius: 999px; padding: 0.5rem 1.4rem;
}
.stDownloadButton button:hover, .stButton button:hover { color: #FFFFFF; filter: brightness(1.06); }

hr { border-color: rgba(22,50,79,.1); }

@media (prefers-reduced-motion: reduce) {
    .stApp, .waves, .bubble { animation: none !important; }
}
</style>
"""
    st.markdown(css.replace("__BG__", background).replace("__ANIM__", animation) + bubble_html,
                unsafe_allow_html=True)


def hero(title, subtitle):
    wave = (
        '<svg class="waves {cls}" viewBox="0 0 1200 80" preserveAspectRatio="none">'
        '<path d="M0,40 C150,80 350,0 600,40 C850,80 1050,0 1200,40 L1200,80 L0,80 Z" fill="#7CCBB9"/></svg>'
    )
    st.markdown(
        f"""
        <div class="hero">
            <h1>{title}</h1>
            <p>{subtitle}</p>
            {wave.format(cls="")}
            {wave.format(cls="two")}
        </div>
        """,
        unsafe_allow_html=True,
    )


def kpi(col, label, value, sub=""):
    col.markdown(
        f'<div class="glass kpi"><div class="label">{label}</div>'
        f'<div class="value">{value}</div><div class="sub">{sub}</div></div>',
        unsafe_allow_html=True,
    )


def insight(text, kind=""):
    st.markdown(f'<div class="glass insight {kind}">{text}</div>', unsafe_allow_html=True)


def style_chart(fig, height=420, title=None):
    fig.update_layout(
        template="plotly_white",
        height=height,
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font=dict(family="Manrope", color=INK, size=12),
        margin=dict(l=25, r=25, t=55 if title else 30, b=35),
        legend_title_text="",
        hoverlabel=dict(bgcolor="white", font_size=13, bordercolor=LAGOON, font_color=INK),
        title=dict(text=title, x=0.01, font=dict(family="Cormorant Garamond", size=24, color=INK)) if title else None,
    )
    fig.update_xaxes(showgrid=False, linecolor="rgba(22,50,79,.2)")
    fig.update_yaxes(gridcolor="rgba(22,50,79,.07)", zeroline=False)
    return fig


def show(fig):
    st.plotly_chart(fig, **stretch())


# =====================================================
# 4. LOAD DATA
# =====================================================

@st.cache_data
def load_data(file_path):
    data = pd.read_excel(file_path)
    text_cols = ["District", "Final_drinking_status", "Source", "Subdistrict", "WQI_Class",
                 "Sample_ID", "Villages"]
    for column in data.columns:
        if column not in text_cols:
            converted = pd.to_numeric(data[column], errors="coerce")
            if converted.notna().sum() > 0:
                data[column] = converted
    return data


if not DATA_FILE.exists():
    st.error("Cleaned Excel dataset was not found.")
    st.write("Expected file:")
    st.code(str(DATA_FILE))
    st.write("Place `Sindh_Water_Quality_Cleaned.xlsx` in the same folder as app.py, or edit CANDIDATE_DIRS at the top.")
    st.stop()

try:
    df = load_data(str(DATA_FILE))
except Exception as error:
    st.error("Unable to read the Excel dataset.")
    st.write(str(error))
    st.stop()

required = ["District", "WQI", "Final_drinking_status"]
missing = [c for c in required if c not in df.columns]
if missing:
    st.error("Required columns are missing.")
    st.write("Missing:", missing)
    st.write("Available columns:", df.columns.tolist())
    st.stop()

df["District"] = df["District"].fillna("Unknown").astype(str)
df["Final_drinking_status"] = df["Final_drinking_status"].fillna("Unknown").astype(str)
df["WQI"] = pd.to_numeric(df["WQI"], errors="coerce")


# =====================================================
# 5. HELPERS
# =====================================================

# The dataset uses the words "Suitable" and "Unsafe". Both spellings are covered here.
UNSAFE_WORDS = r"unsafe|not safe|not potable|unfit|unsuitable|not suitable"
SAFE_WORDS = r"safe|potable|fit|suitable"


def safe_status(series):
    values = series.astype(str).str.lower()
    unsafe = values.str.contains(UNSAFE_WORDS, regex=True, na=False)
    safe = values.str.contains(SAFE_WORDS, regex=True, na=False) & ~unsafe
    return safe, unsafe


def numeric_parameters(data):
    excluded = {"WQI", "Latitude", "Longitude", "latitude", "longitude",
                "Lat", "Lon", "Long", "lat", "lon", "Cluster", "_unsafe"}
    # the 1/0 flag columns (EC_safe, pH_safe ...) and failure counts are results, not measurements
    return [
        c for c in data.select_dtypes(include="number").columns
        if c not in excluded
        and not str(c).endswith("_safe")
        and not str(c).endswith("_unsafe_n")
        and data[c].nunique() > 1
    ]


# Approximate district centres, used only when the dataset has no coordinates.
DISTRICT_COORDS = {
    "karachi": (24.86, 67.01), "hyderabad": (25.39, 68.37), "sukkur": (27.70, 68.86),
    "larkana": (27.56, 68.21), "jacobabad": (28.28, 68.44), "shikarpur": (27.96, 68.64),
    "khairpur": (27.53, 68.76), "ghotki": (28.00, 69.32), "dadu": (26.73, 67.78),
    "jamshoro": (25.43, 68.28), "thatta": (24.75, 67.92), "sujawal": (24.60, 68.07),
    "badin": (24.66, 68.84), "tando allahyar": (25.46, 68.72), "tando muhammad khan": (25.12, 68.54),
    "matiari": (25.60, 68.45), "sanghar": (26.05, 68.95), "mirpurkhas": (25.53, 69.01),
    "mirpur khas": (25.53, 69.01), "umerkot": (25.36, 69.74), "tharparkar": (24.74, 69.80),
    "thar": (24.74, 69.80), "naushahro feroze": (26.84, 68.12), "nowshero feroze": (26.84, 68.12),
    "naushero feroze": (26.84, 68.12),
    "shaheed benazirabad": (26.25, 68.41), "nawabshah": (26.25, 68.41),
    "kashmore": (28.43, 69.58), "qambar": (27.59, 68.00), "kambar": (27.59, 68.00),
    "malir": (25.10, 67.20), "korangi": (24.84, 67.13), "keamari": (24.83, 66.97),
}


def lookup_coords(name):
    n = name.lower().strip()
    for key, val in DISTRICT_COORDS.items():
        if key in n or n in key:
            return val
    return (np.nan, np.nan)


def wqi_label(value):
    """Same classes as the WQI_Class column in the dataset: lower values mean better water."""
    if pd.isna(value):
        return "N/A"
    if value < 25:
        return "Excellent"
    if value <= 50:
        return "Good"
    if value <= 75:
        return "Poor"
    if value <= 100:
        return "Very poor"
    return "Unsuitable"


# =====================================================
# 6. SIDEBAR
# =====================================================

st.sidebar.markdown("## Water Intelligence")
st.sidebar.caption("Sindh environmental analytics")

page = st.sidebar.radio(
    "Go to",
    ["Overview", "Map & Geography", "Water Parameters", "District Comparison", "Data Explorer"],
)

st.sidebar.divider()
st.sidebar.subheader("Filters")

district_list = sorted(df["District"].unique())
selected_districts = st.sidebar.multiselect("Districts", district_list, default=district_list)

status_list = sorted(df["Final_drinking_status"].unique())
selected_statuses = st.sidebar.multiselect("Drinking water status", status_list, default=status_list)

wqi_min = float(np.nanmin(df["WQI"]))
wqi_max = float(np.nanmax(df["WQI"]))
wqi_range = st.sidebar.slider(
    "WQI range", wqi_min, wqi_max, (wqi_min, wqi_max),
    help="Narrow this to focus on a band of water quality.",
)

st.sidebar.divider()
st.sidebar.subheader("Appearance")
bg_mode = st.sidebar.selectbox(
    "Background", ["Animated ocean", "Custom image (upload)", "Image from URL"]
)
uploaded_bytes = None
uploaded_mime = "image/jpeg"
image_url = ""
if bg_mode == "Custom image (upload)":
    up = st.sidebar.file_uploader("Upload a water photo", type=["jpg", "jpeg", "png"])
    if up is not None:
        uploaded_bytes = up.read()
        uploaded_mime = up.type or "image/jpeg"
elif bg_mode == "Image from URL":
    image_url = st.sidebar.text_input("Image link", placeholder="https://...")
bubbles_on = st.sidebar.toggle("Floating bubbles", value=True)

inject_css(
    bg_mode,
    image_b64=image_to_base64(uploaded_bytes) if uploaded_bytes else None,
    image_url=image_url,
    bubbles=bubbles_on,
    image_mime=uploaded_mime,
)

filtered_df = df[
    df["District"].isin(selected_districts)
    & df["Final_drinking_status"].isin(selected_statuses)
    & df["WQI"].between(wqi_range[0], wqi_range[1])
].copy()

st.sidebar.divider()
st.sidebar.caption(f"Records in dataset: {len(df):,}")
st.sidebar.caption(f"Records selected: {len(filtered_df):,}")

if filtered_df.empty:
    hero("No matching samples", "Widen the filters in the sidebar to see data again.")
    st.stop()


# =====================================================
# 7. COMMON CALCULATIONS
# =====================================================

total_samples = len(filtered_df)
average_wqi = filtered_df["WQI"].mean()

safe_mask, unsafe_mask = safe_status(filtered_df["Final_drinking_status"])
classified = safe_mask | unsafe_mask
if classified.sum() > 0:
    safe_pct = safe_mask.sum() / classified.sum() * 100
    unsafe_pct = unsafe_mask.sum() / classified.sum() * 100
else:
    safe_pct = unsafe_pct = 0

filtered_df["_unsafe"] = unsafe_mask.astype(int)

status_counts = filtered_df["Final_drinking_status"].value_counts().reset_index()
status_counts.columns = ["Status", "Samples"]

district_summary = (
    filtered_df.groupby("District")
    .agg(Samples=("District", "count"), Average_WQI=("WQI", "mean"), Unsafe_pct=("_unsafe", "mean"))
    .reset_index()
)
district_summary["Average_WQI"] = district_summary["Average_WQI"].round(2)
district_summary["Unsafe_pct"] = (district_summary["Unsafe_pct"] * 100).round(1)

# upper end for the WQI bars / gauge, rounded up to the next 50
wqi_axis_max = float(max(150, np.ceil(district_summary["Average_WQI"].max() / 50) * 50))

parameters = numeric_parameters(filtered_df)
status_color_map = {}
for s in status_counts["Status"]:
    sl = s.lower()
    if re.search(UNSAFE_WORDS, sl) or "not" in sl:
        status_color_map[s] = UNSAFE
    elif re.search(SAFE_WORDS, sl):
        status_color_map[s] = SAFE
    else:
        status_color_map[s] = NEUTRAL


# =====================================================
# PAGE 1: OVERVIEW
# =====================================================

if page == "Overview":

    hero(
        "Is Sindh's drinking water safe?",
        "Explore water samples district by district. Change the filters on the left and every chart updates.",
    )

    c1, c2, c3, c4 = st.columns(4)
    kpi(c1, "Samples tested", f"{total_samples:,}", "in current selection")
    kpi(c2, "Average WQI", f"{average_wqi:.1f}" if pd.notna(average_wqi) else "N/A", wqi_label(average_wqi))
    kpi(c3, "Safe samples", f"{safe_pct:.1f}%", f"{unsafe_pct:.1f}% unsafe")
    kpi(c4, "Districts", f"{filtered_df['District'].nunique()}", "covered")

    st.write("")

    tab1, tab2, tab3 = st.tabs(["Quality gauge", "Breakdown", "Distribution"])

    with tab1:
        left, right = st.columns([1, 1.2])
        with left:
            gauge_max = float(max(200, np.ceil(average_wqi / 50) * 50)) if pd.notna(average_wqi) else 200.0
            gauge = go.Figure(
                go.Indicator(
                    mode="gauge+number",
                    value=float(average_wqi) if pd.notna(average_wqi) else 0,
                    number={"font": {"family": "Cormorant Garamond", "size": 64, "color": INK}},
                    title={"text": f"Average WQI: {wqi_label(average_wqi)}"},
                    gauge={
                        "axis": {"range": [0, gauge_max], "tickcolor": INK},
                        "bar": {"color": INK, "thickness": 0.22},
                        "bgcolor": "rgba(0,0,0,0)",
                        "steps": [
                            {"range": [0, 25], "color": "#9ADBC8"},
                            {"range": [25, 50], "color": "#A9D6EE"},
                            {"range": [50, 75], "color": "#F7DDB0"},
                            {"range": [75, 100], "color": "#F0B8A6"},
                            {"range": [100, gauge_max], "color": "#E79AA7"},
                        ],
                    },
                )
            )
            show(style_chart(gauge, 380))
            st.caption("Colour bands follow the WQI classes used in the dataset: Excellent below 25, Good 25 to 50, Poor 51 to 75, Very poor 76 to 100 and Unsuitable above 100. A lower number means cleaner water.")
        with right:
            ranking = district_summary.sort_values("Average_WQI")
            fig = px.bar(
                ranking, x="Average_WQI", y="District", orientation="h",
                color="Average_WQI", color_continuous_scale=WQI_SCALE, text="Average_WQI",
                hover_data={"Samples": True, "Unsafe_pct": True},
            )
            fig.update_traces(textposition="outside")
            fig.update_coloraxes(showscale=False)
            show(style_chart(fig, 380, "Average WQI by district (cleanest at top)"))

    with tab2:
        left, right = st.columns(2)
        with left:
            fig = px.pie(
                status_counts, names="Status", values="Samples", hole=0.58,
                color="Status", color_discrete_map=status_color_map,
            )
            fig.update_traces(textposition="inside", textinfo="percent+label", pull=[0.03] * len(status_counts))
            show(style_chart(fig, 430, "Drinking water classification"))
        with right:
            fig = px.sunburst(
                filtered_df, path=["District", "Final_drinking_status"],
                color="Final_drinking_status", color_discrete_map=status_color_map,
            )
            fig.update_traces(insidetextorientation="radial")
            show(style_chart(fig, 430, "Click a district to zoom in"))

    with tab3:
        split = st.toggle("Split by drinking status", value=True)
        fig = px.histogram(
            filtered_df, x="WQI", nbins=35, marginal="box",
            color="Final_drinking_status" if split else None,
            color_discrete_map=status_color_map if split else None,
            color_discrete_sequence=None if split else [LAGOON],
            barmode="overlay", opacity=0.8,
        )
        show(style_chart(fig, 460, "How WQI values are spread"))

    st.write("")
    st.subheader("What stands out")

    cleanest = district_summary.loc[district_summary["Average_WQI"].idxmin()]
    dirtiest = district_summary.loc[district_summary["Average_WQI"].idxmax()]
    riskiest = district_summary.loc[district_summary["Unsafe_pct"].idxmax()]

    a, b, c = st.columns(3)
    with a:
        insight(f"<b>Lowest average WQI</b><br>{cleanest['District']} ({cleanest['Average_WQI']:.1f})")
    with b:
        insight(f"<b>Highest average WQI</b><br>{dirtiest['District']} ({dirtiest['Average_WQI']:.1f})", "warn")
    with c:
        insight(f"<b>Most unsafe samples</b><br>{riskiest['District']} ({riskiest['Unsafe_pct']:.1f}% unsafe)", "bad")


# =====================================================
# PAGE 2: MAP & GEOGRAPHY
# =====================================================

elif page == "Map & Geography":

    hero("Where the samples come from", "See which districts are tested most and where water quality is under pressure.")

    lat_col = next((c for c in ["Latitude", "latitude", "Lat", "lat"] if c in filtered_df.columns), None)
    lon_col = next((c for c in ["Longitude", "longitude", "Lon", "Long", "lon"] if c in filtered_df.columns), None)

    map_fn = px.scatter_map if hasattr(px, "scatter_map") else px.scatter_mapbox
    style_key = "map_style" if hasattr(px, "scatter_map") else "mapbox_style"

    def set_map_style(fig):
        fig.update_layout(**{style_key: "carto-positron"})
        return fig

    if lat_col and lon_col:
        map_data = filtered_df.copy()
        map_data[lat_col] = pd.to_numeric(map_data[lat_col], errors="coerce")
        map_data[lon_col] = pd.to_numeric(map_data[lon_col], errors="coerce")
        map_data = map_data.dropna(subset=[lat_col, lon_col])

        if map_data.empty:
            st.info("Coordinate columns exist, but no valid coordinates were found.")
        else:
            color_by = st.radio("Colour points by", ["WQI", "Drinking status"], horizontal=True)
            fig = map_fn(
                map_data, lat=lat_col, lon=lon_col,
                color="WQI" if color_by == "WQI" else "Final_drinking_status",
                color_continuous_scale=WQI_SCALE if color_by == "WQI" else None,
                color_discrete_map=status_color_map if color_by != "WQI" else None,
                hover_name="District", hover_data={"WQI": ":.1f"},
                zoom=5.3, height=600, opacity=0.85,
            )
            set_map_style(fig)
            fig.update_layout(margin=dict(l=0, r=0, t=0, b=0), paper_bgcolor="rgba(0,0,0,0)")
            show(fig)
    else:
        metric = st.radio(
            "Size and colour districts by",
            ["Average WQI", "Unsafe samples (%)", "Number of samples"],
            horizontal=True,
        )
        geo = district_summary.copy()
        coords = geo["District"].apply(lookup_coords)
        geo["lat"] = [c[0] for c in coords]
        geo["lon"] = [c[1] for c in coords]
        placed = geo.dropna(subset=["lat", "lon"])

        col_map = {"Average WQI": "Average_WQI", "Unsafe samples (%)": "Unsafe_pct", "Number of samples": "Samples"}
        value_col = col_map[metric]

        if placed.empty:
            st.info("District names could not be matched to map positions. Add Latitude and Longitude columns to the dataset to draw a map.")
        else:
            fig = map_fn(
                placed, lat="lat", lon="lon", size=value_col, size_max=45,
                color=value_col, color_continuous_scale=WQI_SCALE if value_col != "Samples" else "Teal",
                hover_name="District",
                hover_data={"Samples": True, "Average_WQI": True, "Unsafe_pct": True, "lat": False, "lon": False},
                zoom=5.3, height=600, opacity=0.85,
            )
            set_map_style(fig)
            fig.update_layout(margin=dict(l=0, r=0, t=0, b=0), paper_bgcolor="rgba(0,0,0,0)")
            show(fig)
            st.caption("Dataset has no coordinates, so bubbles sit at approximate district centres, not at sample sites.")
            if len(placed) < len(geo):
                skipped = ", ".join(geo.loc[geo["lat"].isna(), "District"])
                st.caption(f"Not placed on the map (name not recognised): {skipped}")

    st.write("")
    left, right = st.columns([1.1, 1])
    with left:
        counts = district_summary.sort_values("Samples")
        fig = px.bar(counts, x="Samples", y="District", orientation="h", color="Samples",
                     color_continuous_scale="Teal", text="Samples")
        fig.update_coloraxes(showscale=False)
        show(style_chart(fig, 480, "Samples per district"))
    with right:
        st.subheader("District summary")
        st.dataframe(
            district_summary.sort_values("Average_WQI"),
            hide_index=True,
            column_config={
                "Average_WQI": st.column_config.ProgressColumn("Average WQI", min_value=0, max_value=wqi_axis_max, format="%.1f"),
                "Unsafe_pct": st.column_config.NumberColumn("Unsafe %", format="%.1f%%"),
            },
            **stretch(),
        )


# =====================================================
# PAGE 3: WATER PARAMETERS
# =====================================================

elif page == "Water Parameters":

    hero("Inside the water", "Pick a measurement, see how it varies, and test how parameters move together.")

    if not parameters:
        st.warning("No numeric water parameters are available.")
        st.stop()

    selected_parameter = st.selectbox("Water quality parameter", parameters)

    s = filtered_df[selected_parameter].dropna()
    m1, m2, m3, m4 = st.columns(4)
    kpi(m1, "Average", f"{s.mean():.2f}")
    kpi(m2, "Median", f"{s.median():.2f}")
    kpi(m3, "Lowest", f"{s.min():.2f}")
    kpi(m4, "Highest", f"{s.max():.2f}")

    st.write("")
    use_limit = st.toggle("Show a safe-limit line")
    limit = None
    if use_limit:
        limit = st.number_input(
            f"Limit for {selected_parameter}", value=float(round(s.median(), 2)),
            help="Enter a guideline value (for example from WHO or PSQCA).",
        )
        over = (s > limit).mean() * 100
        insight(f"<b>{over:.1f}%</b> of samples are above {limit:g} for {selected_parameter}.", "warn" if over < 50 else "bad")
        st.write("")

    tab1, tab2, tab3, tab4 = st.tabs(["Distribution", "By district", "Relationships", "Correlation"])

    with tab1:
        fig = px.histogram(filtered_df, x=selected_parameter, nbins=35, marginal="violin",
                           color_discrete_sequence=[LAGOON])
        if limit is not None:
            fig.add_vline(x=limit, line_dash="dash", line_color=UNSAFE, annotation_text="Limit")
        show(style_chart(fig, 460, f"{selected_parameter} distribution"))

    with tab2:
        fig = px.box(filtered_df, x="District", y=selected_parameter, color="District",
                     color_discrete_sequence=COLORS, points="outliers")
        if limit is not None:
            fig.add_hline(y=limit, line_dash="dash", line_color=UNSAFE, annotation_text="Limit")
        fig.update_layout(showlegend=False)
        show(style_chart(fig, 460, f"{selected_parameter} by district"))

    with tab3:
        c1, c2, c3 = st.columns(3)
        x_parameter = c1.selectbox("X-axis", parameters, key="px")
        y_parameter = c2.selectbox("Y-axis", parameters, index=1 if len(parameters) > 1 else 0, key="py")
        color_choice = c3.selectbox("Colour by", ["District", "Final_drinking_status", "WQI"])

        if x_parameter == y_parameter:
            st.warning("Select two different parameters to compare.")
        else:
            kwargs = dict(
                x=x_parameter, y=y_parameter, color=color_choice,
                hover_name="District", opacity=0.8,
                marginal_x="histogram", marginal_y="histogram",
            )
            if color_choice == "WQI":
                kwargs["color_continuous_scale"] = WQI_SCALE
            else:
                kwargs["color_discrete_sequence"] = COLORS
            if HAS_STATSMODELS and color_choice != "WQI":
                kwargs["trendline"] = "ols"
            fig = px.scatter(filtered_df, **kwargs)
            show(style_chart(fig, 560, f"{y_parameter} vs {x_parameter}"))
            if not HAS_STATSMODELS:
                st.caption("Install statsmodels (pip install statsmodels) to add trend lines.")

    with tab4:
        corr = filtered_df[parameters + ["WQI"]].corr(numeric_only=True)
        fig = px.imshow(corr, text_auto=".2f", color_continuous_scale=[UNSAFE, "#FFFFFF", LAGOON],
                        zmin=-1, zmax=1, aspect="auto")
        show(style_chart(fig, 640, "Parameter correlation"))
        wqi_corr = corr["WQI"].drop("WQI").dropna().sort_values(key=abs, ascending=False)
        if not wqi_corr.empty:
            top = wqi_corr.index[0]
            insight(f"<b>{top}</b> has the strongest linear link to WQI (r = {wqi_corr.iloc[0]:.2f}). Correlation does not prove cause.")


# =====================================================
# PAGE 4: DISTRICT COMPARISON
# =====================================================

elif page == "District Comparison":

    hero("Side by side", "Rank districts on one measure, or compare several across many parameters at once.")

    tab1, tab2 = st.tabs(["Ranking", "Radar profile"])

    with tab1:
        comparison_parameter = st.selectbox("Measure", ["WQI"] + parameters)
        summary = (
            filtered_df.groupby("District")
            .agg(
                Average=(comparison_parameter, "mean"),
                Minimum=(comparison_parameter, "min"),
                Maximum=(comparison_parameter, "max"),
                Samples=(comparison_parameter, "count"),
            )
            .reset_index().round(2)
        )
        order = st.radio("Order", ["Lowest first", "Highest first"], horizontal=True)
        summary = summary.sort_values("Average", ascending=(order == "Lowest first"))

        fig = px.bar(summary, x="District", y="Average", color="Average",
                     color_continuous_scale=WQI_SCALE, text="Average",
                     error_y=(summary["Maximum"] - summary["Average"]),
                     error_y_minus=(summary["Average"] - summary["Minimum"]))
        fig.update_traces(textposition="outside")
        fig.update_coloraxes(showscale=False)
        show(style_chart(fig, 460, f"Average {comparison_parameter} (whiskers show min to max)"))

        st.dataframe(summary, hide_index=True, **stretch())

        st.subheader("Head to head")
        districts_available = sorted(filtered_df["District"].unique())
        if len(districts_available) >= 2:
            c1, c2 = st.columns(2)
            d1 = c1.selectbox("First district", districts_available, key="d1")
            d2 = c2.selectbox("Second district", districts_available, index=1, key="d2")
            cmp = filtered_df[filtered_df["District"].isin([d1, d2])]
            fig = px.violin(cmp, x="District", y=comparison_parameter, color="District", box=True,
                            points="all", color_discrete_sequence=[LAGOON, BLUSH])
            fig.update_layout(showlegend=False)
            show(style_chart(fig, 440))
        else:
            st.info("Select at least two districts in the sidebar.")

    with tab2:
        if len(parameters) < 3:
            st.info("At least three numeric parameters are needed for a radar chart.")
        else:
            districts_available = sorted(filtered_df["District"].unique())
            chosen_d = st.multiselect("Districts (up to 5)", districts_available,
                                      default=districts_available[:3], max_selections=5)
            chosen_p = st.multiselect("Parameters (3 or more)", parameters, default=parameters[:6])

            if chosen_d and len(chosen_p) >= 3:
                data = filtered_df[["District"] + chosen_p].copy()
                for p in chosen_p:
                    lo, hi = data[p].min(), data[p].max()
                    data[p] = (data[p] - lo) / (hi - lo) if hi > lo else 0.5
                profile = data.groupby("District")[chosen_p].mean().loc[chosen_d]

                fig = go.Figure()
                for i, d in enumerate(profile.index):
                    vals = profile.loc[d].tolist()
                    fig.add_trace(go.Scatterpolar(
                        r=vals + vals[:1], theta=chosen_p + chosen_p[:1], fill="toself",
                        name=d, line=dict(color=COLORS[i % len(COLORS)]), opacity=0.55,
                    ))
                fig.update_layout(polar=dict(
                    bgcolor="rgba(0,0,0,0)",
                    radialaxis=dict(range=[0, 1], gridcolor="rgba(22,50,79,.12)"),
                    angularaxis=dict(gridcolor="rgba(22,50,79,.12)"),
                ))
                show(style_chart(fig, 560, "Parameter profile (0 = lowest in data, 1 = highest)"))
            else:
                st.info("Choose at least one district and three parameters.")


# =====================================================
# PAGE 5: DATA EXPLORER
# =====================================================

elif page == "Data Explorer":

    hero("The raw records", "Browse the samples behind every chart and download what you have filtered.")

    c1, c2, c3 = st.columns(3)
    kpi(c1, "Filtered records", f"{len(filtered_df):,}")
    kpi(c2, "Columns", f"{len(filtered_df.columns) - 1}")
    kpi(c3, "Districts", f"{filtered_df['District'].nunique()}")

    st.write("")
    export_df = filtered_df.drop(columns=["_unsafe"])

    tab1, tab2 = st.tabs(["Records", "Statistics"])
    with tab1:
        search = st.text_input("Search any text in the table", placeholder="e.g. a district or source name")
        view = export_df
        if search:
            mask = export_df.astype(str).apply(lambda col: col.str.contains(search, case=False, na=False, regex=False)).any(axis=1)
            view = export_df[mask]
            st.caption(f"{len(view):,} matching records")
        st.dataframe(view, hide_index=True, **stretch())
    with tab2:
        st.dataframe(export_df.describe().round(2), **stretch())

    st.download_button(
        "Download filtered data (CSV)",
        data=export_df.to_csv(index=False).encode("utf-8"),
        file_name="Sindh_Water_Quality_Filtered.csv",
        mime="text/csv",
    )


# =====================================================
# FOOTER
# =====================================================

st.divider()
st.caption("Sindh Water Quality Intelligence · Environmental Data Visualization Project")