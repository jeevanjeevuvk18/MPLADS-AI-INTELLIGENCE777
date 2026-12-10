# ================================================================
# MPLADS INTELLIGENCE
# Karnataka Infrastructure Development & Monitoring Portal
# Complete single-file Streamlit application
# ================================================================

from pathlib import Path
from datetime import datetime, date
import sqlite3
import io
import re
import base64
import html

import pandas as pd
import streamlit as st

# --------------------------- PATHS -------------------------------

BASE = Path(__file__).resolve().parent
ASSETS = BASE / "assets"
DB_PATH = BASE / "mplads_intelligence.db"
ASSETS.mkdir(exist_ok=True)

st.set_page_config(
    page_title="MPLADS INTELLIGENCE | Karnataka",
    page_icon="🏛️",
    layout="wide",
    initial_sidebar_state="expanded"
)

# --------------------------- THEME -------------------------------

GREEN = "#173D32"
DARK = "#102D25"
GOLD = "#B18A42"
IVORY = "#F7F5EE"
RED = "#D62828"
YELLOW = "#FFCD00"
MUTED = "#66766F"

st.markdown(f"""
<style>
@import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700&family=Manrope:wght@500;600;700;800&display=swap');

.stApp {{
    background:{IVORY};
    color:#20352d;
    font-family:'DM Sans',sans-serif;
}}
h1,h2,h3,h4 {{
    color:{GREEN};
    font-family:'Manrope',sans-serif;
}}
.block-container {{
    max-width:1500px;
    padding-top:1.2rem;
    padding-bottom:3rem;
}}
[data-testid="stSidebar"] {{
    background:linear-gradient(180deg,{DARK},{GREEN});
}}
[data-testid="stSidebar"] * {{
    color:white !important;
}}
[data-testid="stMetric"] {{
    background:white;
    border:1px solid #e6e2d6;
    border-top:4px solid {GOLD};
    border-radius:13px;
    padding:15px;
    box-shadow:0 4px 15px #102d2510;
}}
[data-testid="stMetricLabel"] p {{
    color:{MUTED} !important;
    font-weight:600;
}}
[data-testid="stMetricValue"] {{
    color:{GREEN} !important;
    font-weight:800;
}}
.stButton>button {{
    background:{GREEN};
    color:white;
    border:1px solid {GOLD};
    border-radius:9px;
    font-weight:700;
}}
.stButton>button:hover {{
    background:#245744;
    color:white;
}}
.stDownloadButton>button {{
    border-radius:9px;
}}
hr {{
    border-color:#ded9ca;
}}
.eyebrow {{
    color:#E4C77F;
    font-size:11px;
    font-weight:800;
    letter-spacing:2px;
}}
.hero {{
    border-radius:18px;
    min-height:310px;
    padding:35px;
    margin:8px 0 22px;
    color:white;
    display:flex;
    flex-direction:column;
    justify-content:center;
    background:
      linear-gradient(90deg,rgba(10,35,28,.96),rgba(10,35,28,.62)),
      #173D32;
    background-position:center;
    background-size:cover;
    border-bottom:5px solid {GOLD};
    box-shadow:0 12px 30px #102d2520;
}}
.hero h1 {{
    color:white !important;
    font-size:clamp(30px,4vw,48px);
    margin:10px 0;
}}
.hero p {{
    color:#f5f1e7;
    font-size:15px;
    max-width:720px;
}}
.kicker {{
    color:{GOLD};
    font-size:11px;
    font-weight:800;
    letter-spacing:2px;
    text-transform:uppercase;
}}
.panel {{
    background:white;
    border:1px solid #e8e4d9;
    border-radius:14px;
    padding:18px;
}}
.person-card {{
    background:white;
    border:1px solid #e7e2d6;
    border-radius:14px;
    padding:12px;
}}
.person-card img {{
    width:100%;
    height:250px;
    object-fit:cover;
    border-radius:10px;
}}
.small-note {{
    color:{MUTED};
    font-size:12px;
}}
</style>
""", unsafe_allow_html=True)

# --------------------------- DATABASE ----------------------------

def get_db():
    con = sqlite3.connect(DB_PATH, check_same_thread=False)
    con.row_factory = sqlite3.Row

    con.execute("""
    CREATE TABLE IF NOT EXISTS feedback(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT,
        district TEXT,
        category TEXT,
        message TEXT,
        status TEXT DEFAULT 'Open',
        created_at TEXT
    )""")

    con.execute("""
    CREATE TABLE IF NOT EXISTS contractors(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        company TEXT,
        contact TEXT,
        phone TEXT,
        district TEXT,
        notes TEXT,
        created_at TEXT
    )""")

    con.execute("""
    CREATE TABLE IF NOT EXISTS approvals(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        project TEXT,
        officer TEXT,
        stage TEXT,
        status TEXT,
        remarks TEXT,
        created_at TEXT
    )""")

    con.execute("""
    CREATE TABLE IF NOT EXISTS milestones(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        project TEXT,
        milestone TEXT,
        due_date TEXT,
        status TEXT,
        notes TEXT,
        created_at TEXT
    )""")

    con.execute("""
    CREATE TABLE IF NOT EXISTS activity(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        actor TEXT,
        action TEXT,
        details TEXT,
        created_at TEXT
    )""")

    con.commit()
    return con


DB = get_db()


def log_event(action, details=""):
    DB.execute(
        "INSERT INTO activity(actor,action,details,created_at) VALUES(?,?,?,?)",
        (
            st.session_state.get("role", "Viewer"),
            action,
            str(details),
            datetime.now().isoformat(timespec="seconds")
        )
    )
    DB.commit()


def get_rows(table):
    return pd.read_sql_query(
        f"SELECT * FROM {table} ORDER BY id DESC", DB
    )


# --------------------------- CSV DATA -----------------------------

FILES = {
    "Recommended": "mplads_recommended.csv",
    "Sanctioned": "mplads_sanctioned.csv",
    "Completed": "mplads_completed.csv",
    "Monitoring": "mplads_monitoring.csv"
}


def clean_columns(df):
    df.columns = [
        re.sub(r"[^A-Z0-9]+", "_", str(c).strip().upper()).strip("_")
        for c in df.columns
    ]
    return df


def read_csv_file(filename):
    path = BASE / filename
    if not path.exists():
        return pd.DataFrame()

    try:
        return clean_columns(
            pd.read_csv(path, encoding="utf-8-sig", low_memory=False)
        )
    except Exception as exc:
        st.warning(f"Could not load {filename}: {exc}")
        return pd.DataFrame()


SOURCES = {
    stage: read_csv_file(filename)
    for stage, filename in FILES.items()
}

REC = SOURCES["Recommended"]
SAN = SOURCES["Sanctioned"]
COM = SOURCES["Completed"]
MON = SOURCES["Monitoring"]

SOURCE_COUNTS = {
    stage: len(df)
    for stage, df in SOURCES.items()
    if not df.empty
}

ID = "WORK_RECOMMENDATION_DTL_ID"


def number_series(df, column):
    if df.empty or column not in df.columns:
        return pd.Series(dtype=float)
    return pd.to_numeric(
        df[column].astype(str).str.replace(
            r"[^0-9.\-]", "", regex=True
        ),
        errors="coerce"
    ).fillna(0)


def text_value(row, column, default="Not specified"):
    value = row.get(column, default)
    if pd.isna(value) or str(value).strip() == "":
        return default
    return str(value).strip()


def unique_register(df):
    if df.empty:
        return df.copy()
    if ID in df.columns:
        df = df.dropna(subset=[ID]).copy()
        df[ID] = df[ID].astype(str)
        return df.drop_duplicates(subset=[ID], keep="last")
    return df.drop_duplicates().copy()


REC_U = unique_register(REC)
SAN_U = unique_register(SAN)
COM_U = unique_register(COM)
MON_U = unique_register(MON)

REC_IDS = set(REC_U[ID]) if ID in REC_U.columns else set()
SAN_IDS = set(SAN_U[ID]) if ID in SAN_U.columns else set()
COM_IDS = set(COM_U[ID]) if ID in COM_U.columns else set()

# Use the recommended register as the master register.
# If it is missing, use the next available source.
if not REC_U.empty:
    DATA = REC_U.copy()
elif not SAN_U.empty:
    DATA = SAN_U.copy()
elif not COM_U.empty:
    DATA = COM_U.copy()
elif not MON_U.empty:
    DATA = MON_U.copy()
else:
    DATA = pd.DataFrame()

if not DATA.empty:
    if ID in DATA.columns:
        DATA[ID] = DATA[ID].astype(str)
        DATA = DATA.drop_duplicates(subset=[ID], keep="last")
        DATA["_KEY"] = DATA[ID]
    else:
        DATA["_KEY"] = DATA.index.astype(str)

    # Attach sanctioned amount by project ID.
    if not SAN_U.empty and ID in SAN_U.columns:
        s = SAN_U[[ID]].copy()
        s["_SANCTION_VALUE"] = (
            number_series(SAN_U, "SANCTION_AMOUNT").values
            if "SANCTION_AMOUNT" in SAN_U else 0
        )
        DATA = DATA.merge(
            s.drop_duplicates(ID),
            left_on="_KEY",
            right_on=ID,
            how="left",
            suffixes=("", "_SAN")
        )
    else:
        DATA["_SANCTION_VALUE"] = 0

    # Attach completed expenditure by project ID.
    if not COM_U.empty and ID in COM_U.columns:
        c = COM_U[[ID]].copy()
        c["_ACTUAL_VALUE"] = (
            number_series(COM_U, "ACTUAL_AMOUNT").values
            if "ACTUAL_AMOUNT" in COM_U else 0
        )
        DATA = DATA.merge(
            c.drop_duplicates(ID),
            left_on="_KEY",
            right_on=ID,
            how="left",
            suffixes=("", "_COM")
        )
    else:
        DATA["_ACTUAL_VALUE"] = 0

    recommended_amount = number_series(DATA, "RECOMMENDED_AMOUNT")
    original_sanction = number_series(DATA, "SANCTION_AMOUNT")
    attached_sanction = number_series(DATA, "_SANCTION_VALUE")
    attached_actual = number_series(DATA, "_ACTUAL_VALUE")

    DATA["RECOMMENDED_VALUE"] = recommended_amount
    DATA["SANCTION_VALUE"] = attached_sanction.where(
        attached_sanction > 0, original_sanction
    )
    DATA["SPENT_VALUE"] = attached_actual
    DATA["BALANCE_VALUE"] = (
        DATA["SANCTION_VALUE"] - DATA["SPENT_VALUE"]
    ).clip(lower=0)

    # The source data contains IDA_NAME, not necessarily a verified district.
    location_col = (
        "DISTRICT_NAME" if "DISTRICT_NAME" in DATA.columns
        else "DISTRICT" if "DISTRICT" in DATA.columns
        else "IDA_NAME" if "IDA_NAME" in DATA.columns
        else None
    )

    DATA["DISPLAY_DISTRICT"] = (
        DATA[location_col].fillna("Not specified").astype(str)
        if location_col else "Not specified"
    )

    DATA["DISPLAY_WORK"] = (
        DATA["WORK_DESCRIPTION"].fillna("Description unavailable").astype(str)
        if "WORK_DESCRIPTION" in DATA.columns
        else "Description unavailable"
    )

    DATA["DISPLAY_CONSTITUENCY"] = (
        DATA["CONSTITUENCY"].fillna("Not specified").astype(str)
        if "CONSTITUENCY" in DATA.columns
        else "Not specified"
    )

    DATA["DISPLAY_MP"] = (
        DATA["MP_NAME"].fillna("Not specified").astype(str)
        if "MP_NAME" in DATA.columns
        else "Not specified"
    )

    def get_stage(key, original):
        if key in COM_IDS:
            return "Completed"
        if key in SAN_IDS:
            return "Sanctioned"
        if key in REC_IDS:
            return "Recommended"
        return original

    DATA["DISPLAY_STAGE"] = DATA.apply(
        lambda r: get_stage(
            str(r["_KEY"]),
            text_value(r, "WORK_STAGE", "Monitoring / Other")
        ),
        axis=1
    )

else:
    for col in [
        "DISPLAY_DISTRICT", "DISPLAY_WORK", "DISPLAY_CONSTITUENCY",
        "DISPLAY_MP", "DISPLAY_STAGE", "SANCTION_VALUE",
        "SPENT_VALUE", "BALANCE_VALUE", "RECOMMENDED_VALUE"
    ]:
        DATA[col] = pd.Series(dtype=object)


# --------------------------- FORMATTING ----------------------------

def money(value):
    try:
        value = float(value)
    except Exception:
        value = 0

    if abs(value) >= 10000000:
        return f"₹{value / 10000000:,.2f} Cr"
    if abs(value) >= 100000:
        return f"₹{value / 100000:,.2f} L"
    return f"₹{value:,.0f}"


def section(title, subtitle):
    st.markdown(
        f'<div class="kicker">MPLADS INTELLIGENCE / KARNATAKA</div>'
        f'<h1 style="margin:5px 0">{html.escape(title)}</h1>'
        f'<p style="color:{MUTED};margin-top:0">'
        f'{html.escape(subtitle)}</p>',
        unsafe_allow_html=True
    )


def karnataka_shape():
    return """
    <svg width="78" height="84" viewBox="0 0 100 110"
         xmlns="http://www.w3.org/2000/svg">
      <defs>
       <clipPath id="ka">
        <path d="M48 4 L64 11 L72 25 L89 31 L83 44
        L94 56 L78 66 L75 82 L60 89 L52 105 L39 96
        L29 83 L18 77 L22 62 L8 52 L18 39 L13 25
        L30 21 L35 9 Z"/>
       </clipPath>
      </defs>
      <g clip-path="url(#ka)">
       <rect width="100" height="55" fill="#FFCD00"/>
       <rect y="55" width="100" height="55" fill="#D62828"/>
      </g>
      <path d="M48 4 L64 11 L72 25 L89 31 L83 44
      L94 56 L78 66 L75 82 L60 89 L52 105 L39 96
      L29 83 L18 77 L22 62 L8 52 L18 39 L13 25
      L30 21 L35 9 Z" fill="none" stroke="#8C6B2E"
      stroke-width="2.5"/>
    </svg>
    """


def hero():
    photo = ASSETS / "vidhana_soudha.jpg"
    emblem = ASSETS / "karnataka_emblem.png"

    background = ""
    if photo.exists():
        encoded = base64.b64encode(photo.read_bytes()).decode("utf-8")
        background = f"data:image/jpeg;base64,{encoded}"

    left, right = st.columns([5, 1.25], vertical_alignment="center")

    with left:
        style = (
            f"background-image:linear-gradient(90deg,"
            f"rgba(10,35,28,.96),rgba(10,35,28,.55)),"
            f"url('{background}');"
            if background else
            f"background:linear-gradient(120deg,{DARK},{GREEN});"
        )

        st.markdown(f"""
        <div class="hero" style="{style}">
          <div class="eyebrow">
            GOVERNMENT OF KARNATAKA • DEVELOPMENT INTELLIGENCE
          </div>
          <h1>MPLADS INTELLIGENCE</h1>
          <p>Karnataka Infrastructure Development &amp;
          Project Monitoring Portal</p>
          <p>Project transparency • Financial monitoring •
          District insights • Citizen participation</p>
        </div>
        """, unsafe_allow_html=True)

    with right:
        st.markdown(
            f'<div class="panel" style="text-align:center">'
            f'{karnataka_shape()}<br/>'
            f'<b style="color:{GREEN}">KARNATAKA</b><br/>'
            f'<small>ಕರ್ನಾಟಕ</small></div>',
            unsafe_allow_html=True
        )
        if emblem.exists():
            st.image(str(emblem), use_container_width=True)
        else:
            st.caption("Upload karnataka_emblem.png")


def image_panel(filename, caption, height=220):
    path = ASSETS / filename
    if path.exists():
        st.image(str(path), caption=caption, use_container_width=True)
    else:
        st.markdown(f"""
        <div class="panel" style="height:{height}px;
        display:flex;align-items:center;justify-content:center;
        text-align:center;background:#eeeade">
          <div>
            <div style="font-size:36px">🏛️</div>
            <b style="color:{GREEN}">{html.escape(caption)}</b>
            <p class="small-note">Upload {html.escape(filename)}
            into the assets folder</p>
          </div>
        </div>
        """, unsafe_allow_html=True)


def show_lifecycle():
    cols = st.columns(4)
    cols[0].metric("Recommended records", f"{len(REC_U):,}")
    cols[1].metric("Sanctioned records", f"{len(SAN_U):,}")
    cols[2].metric("Completed records", f"{len(COM_U):,}")
    cols[3].metric("Monitoring records", f"{len(MON_U):,}")


def show_finance(df):
    if df.empty:
        st.info("No financial records are available.")
        return

    sanctioned = df["SANCTION_VALUE"].sum()
    spent = df["SPENT_VALUE"].sum()
    balance = max(sanctioned - spent, 0)
    recommended = df["RECOMMENDED_VALUE"].sum()

    a, b, c, d = st.columns(4)
    a.metric("Recommended amount", money(recommended))
    b.metric("Sanctioned amount", money(sanctioned))
    c.metric("Reported expenditure", money(spent))
    d.metric("Remaining balance", money(balance))

    if sanctioned > 0:
        rate = spent / sanctioned
        st.progress(
            min(max(rate, 0), 1),
            text=f"Reported utilisation: {rate:.1%}"
        )
    else:
        st.caption("No sanctioned amount was detected for this selection.")


def project_table(df):
    if df.empty:
        st.warning("No matching project records.")
        return

    cols = [
        "DISPLAY_WORK", "DISPLAY_DISTRICT",
        "DISPLAY_CONSTITUENCY", "DISPLAY_MP",
        "DISPLAY_STAGE", "RECOMMENDED_VALUE",
        "SANCTION_VALUE", "SPENT_VALUE", "BALANCE_VALUE"
    ]
    cols = [c for c in cols if c in df.columns]

    view = df[cols].rename(columns={
        "DISPLAY_WORK": "Project / Work",
        "DISPLAY_DISTRICT": "District / IDA",
        "DISPLAY_CONSTITUENCY": "Constituency",
        "DISPLAY_MP": "MP Name",
        "DISPLAY_STAGE": "Project Stage",
        "RECOMMENDED_VALUE": "Recommended Amount (₹)",
        "SANCTION_VALUE": "Sanctioned Amount (₹)",
        "SPENT_VALUE": "Actual Amount (₹)",
        "BALANCE_VALUE": "Balance (₹)"
    })

    st.dataframe(view, use_container_width=True, hide_index=True)


def filters(df):
    if df.empty:
        return df

    a, b, c = st.columns(3)
    district_values = sorted(
        df["DISPLAY_DISTRICT"].dropna().astype(str).unique()
    )
    stage_values = sorted(
        df["DISPLAY_STAGE"].dropna().astype(str).unique()
    )

    with a:
        chosen_districts = st.multiselect("District / IDA", district_values)
    with b:
        chosen_stages = st.multiselect("Project stage", stage_values)
    with c:
        keyword = st.text_input("Search work / MP / constituency")

    out = df.copy()

    if chosen_districts:
        out = out[out["DISPLAY_DISTRICT"].isin(chosen_districts)]
    if chosen_stages:
        out = out[out["DISPLAY_STAGE"].isin(chosen_stages)]
    if keyword:
        mask = (
            out["DISPLAY_WORK"].str.contains(keyword, case=False, na=False)
            | out["DISPLAY_MP"].str.contains(keyword, case=False, na=False)
            | out["DISPLAY_CONSTITUENCY"].str.contains(
                keyword, case=False, na=False
            )
        )
        out = out[mask]

    return out


# --------------------------- NAVIGATION ----------------------------

PAGES = [
    "Government Dashboard",
    "Leadership Information",
    "Karnataka District Monitoring",
    "MPLADS Project Management",
    "Fund Management",
    "Infrastructure Gallery",
    "AI Project Intelligence",
    "Citizen Feedback",
    "Reports & Analytics",
    "Administration",
    "Advanced Project Search and Filters",
    "Project Progress Timeline",
    "Contractor Management",
    "Work Approval Tracking",
    "Budget Utilization Analysis",
    "Delayed Project Alerts",
    "District Comparison",
    "Citizen Grievance Tracking",
    "Excel and PDF Exports",
    "Activity and Audit Logs",
    "Data Quality Monitoring",
    "Project Transparency Portal"
]

if "role" not in st.session_state:
    st.session_state.role = "Viewer"

with st.sidebar:
    st.markdown("## 🏛️ MPLADS")
    st.markdown("### INTELLIGENCE")
    st.caption("Karnataka Development Monitoring")
    st.divider()

    with st.expander("Admin / Officer Login"):
        username = st.text_input("Username")
        password = st.text_input("Password", type="password")

        if st.button("Sign in"):
            try:
                admin_user = st.secrets["ADMIN_USERNAME"]
                admin_pass = st.secrets["ADMIN_PASSWORD"]
                officer_user = st.secrets["OFFICER_USERNAME"]
                officer_pass = st.secrets["OFFICER_PASSWORD"]
            except Exception:
                admin_user = admin_pass = ""
                officer_user = officer_pass = ""

            if username == admin_user and password == admin_pass and admin_user:
                st.session_state.role = "Admin"
                log_event("Login", "Admin login")
                st.success("Admin login successful.")
            elif username == officer_user and password == officer_pass and officer_user:
                st.session_state.role = "Officer"
                log_event("Login", "Officer login")
                st.success("Officer login successful.")
            else:
                st.error("Invalid login. Configure credentials in Streamlit Secrets.")

    st.caption(f"Access mode: {st.session_state.role}")

    if st.button("Sign out"):
        st.session_state.role = "Viewer"
        st.rerun()

    st.divider()
    page = st.radio("NAVIGATION", PAGES)

    st.divider()
    st.markdown("**Loaded datasets**")
    for name, count in SOURCE_COUNTS.items():
        st.caption(f"{name}: {count:,} rows")

    if not SOURCE_COUNTS:
        st.warning("No MPLADS CSV files detected.")


# --------------------------- DASHBOARD ----------------------------

if page == "Government Dashboard":
    hero()
    section(
        "Government Dashboard",
        "A consolidated view of MPLADS projects, fund utilisation and development progress."
    )

    show_lifecycle()
    st.markdown("### Financial overview")
    show_finance(DATA)

    if not DATA.empty:
        left, right = st.columns(2)

        with left:
            st.markdown("### Project stage distribution")
            st.bar_chart(DATA["DISPLAY_STAGE"].value_counts())

        with right:
            st.markdown("### Project records by district / IDA")
            st.bar_chart(
                DATA["DISPLAY_DISTRICT"].value_counts().head(15)
            )

        st.markdown("### Recommended / sanctioned / completed comparison")
        comparison = pd.DataFrame({
            "Unique project records": [
                len(REC_U), len(SAN_U), len(COM_U), len(MON_U)
            ]
        }, index=[
            "Recommended", "Sanctioned", "Completed", "Monitoring"
        ])
        st.bar_chart(comparison)

        st.markdown("### Latest project records")
        project_table(DATA.head(15))
    else:
        st.warning("Upload the four MPLADS CSV files beside app.py.")


# --------------------------- LEADERSHIP ----------------------------

elif page == "Leadership Information":
    hero()
    section(
        "Leadership & Institutional Overview",
        "Leadership photographs and institutional context."
    )

    c1, c2 = st.columns(2)

    with c1:
        image_panel("cm_photo.jpg", "Shri D. K. Shivakumar")
        st.markdown("### Shri D. K. Shivakumar")
        st.markdown("**Hon’ble Chief Minister of Karnataka**")

    with c2:
        image_panel("minister_photo.jpg", "Shri Satish Jarkiholi")
        st.markdown("### Shri Satish Jarkiholi")
        st.markdown("**Public Works Minister**")

    st.divider()
    st.markdown("### Vidhana Soudha – Bengaluru")
    image_panel("vidhana_soudha.jpg", "Vidhana Soudha at night", 300)

    st.caption(
        "Use authentic photographs for public officials and ensure "
        "you have permission or a suitable reuse licence."
    )


# --------------------------- DISTRICTS -----------------------------

elif page == "Karnataka District Monitoring":
    section(
        "Karnataka District Monitoring",
        "Compare project records and financial values by the location field in your CSV."
    )
    show_lifecycle()

    if not DATA.empty:
        district = DATA.groupby("DISPLAY_DISTRICT").agg(
            Projects=("DISPLAY_WORK", "count"),
            Sanctioned=("SANCTION_VALUE", "sum"),
            Expenditure=("SPENT_VALUE", "sum")
        ).sort_values("Projects", ascending=False)

        st.bar_chart(district["Projects"].head(20))
        st.bar_chart(district[["Sanctioned", "Expenditure"]].head(20))
        st.dataframe(district.reset_index(), use_container_width=True)
    else:
        st.info("District data is not available.")


# --------------------------- PROJECTS ------------------------------

elif page in [
    "MPLADS Project Management",
    "Advanced Project Search and Filters",
    "Project Transparency Portal"
]:
    section(
        page,
        "Search and inspect project records from the uploaded MPLADS registers."
    )
    selected = filters(DATA)
    st.metric("Matching project records", f"{len(selected):,}")
    project_table(selected)

    if page == "Project Transparency Portal":
        st.caption(
            "Public view is based only on uploaded CSV fields. "
            "Remove confidential or personal information before publication."
        )


# --------------------------- FUND MANAGEMENT -----------------------

elif page in [
    "Fund Management",
    "Budget Utilization Analysis"
]:
    section(
        page,
        "Sanctioned amount, actual expenditure and remaining balance."
    )
    show_finance(DATA)

    if not DATA.empty:
        st.markdown("### Financial comparison by district / IDA")
        funds = DATA.groupby("DISPLAY_DISTRICT")[
            ["SANCTION_VALUE", "SPENT_VALUE", "BALANCE_VALUE"]
        ].sum().sort_values("SANCTION_VALUE", ascending=False).head(20)

        st.bar_chart(funds)
        st.dataframe(funds.reset_index(), use_container_width=True)


# --------------------------- GALLERY --------------------------------

elif page == "Infrastructure Gallery":
    section(
        "Infrastructure Gallery",
        "Public infrastructure and development works."
    )

    gallery = [
        ("road.jpg", "Road Development"),
        ("bridge.jpg", "Bridge Infrastructure"),
        ("building.jpg", "Public Buildings"),
        ("water.jpg", "Water Supply"),
        ("school.jpg", "Education Infrastructure"),
        ("health.jpg", "Healthcare Facilities"),
        ("highway.jpg", "Highway Development"),
        ("construction.jpg", "Construction Works"),
        ("community.jpg", "Community Assets")
    ]

    for start in range(0, len(gallery), 3):
        cols = st.columns(3)
        for col, (filename, caption) in zip(
            cols, gallery[start:start + 3]
        ):
            with col:
                image_panel(filename, caption, 190)


# --------------------------- AI INTELLIGENCE -----------------------

elif page == "AI Project Intelligence":
    section(
        "AI Project Intelligence",
        "Rule-based data checks and indicators from available records."
    )

    if not DATA.empty:
        over = DATA[
            DATA["SPENT_VALUE"] > DATA["SANCTION_VALUE"]
        ]

        a, b, c = st.columns(3)
        a.metric("Total records", f"{len(DATA):,}")
        b.metric("Potential excess expenditure", f"{len(over):,}")
        c.metric(
            "Different stage labels",
            f"{DATA['DISPLAY_STAGE'].nunique():,}"
        )

        if not over.empty:
            st.warning(
                "Some records show expenditure greater than the "
                "sanction amount. Verify the source records."
            )
            project_table(over)
        else:
            st.success(
                "No expenditure-above-sanction records were detected."
            )

        st.markdown("### Project stage insights")
        st.bar_chart(DATA["DISPLAY_STAGE"].value_counts())

        st.info(
            "This is a rule-based intelligence module, not a trained "
            "machine-learning model."
        )
    else:
        st.info("Upload datasets to generate project insights.")


# --------------------------- CITIZEN FEEDBACK ----------------------

elif page in ["Citizen Feedback", "Citizen Grievance Tracking"]:
    section(
        page,
        "Submit observations about public works and track their status."
    )

    with st.form("feedback_form", clear_on_submit=True):
        name = st.text_input("Name")
        district = st.text_input("District")
        category = st.selectbox(
            "Category",
            [
                "Project quality", "Work delay",
                "Fund transparency", "Public safety", "Other"
            ]
        )
        message = st.text_area("Feedback / grievance details")
        submitted = st.form_submit_button("Submit")

    if submitted:
        if not message.strip():
            st.error("Please enter the feedback details.")
        else:
            DB.execute("""
                INSERT INTO feedback
                (name,district,category,message,status,created_at)
                VALUES(?,?,?,?,?,?)
            """, (
                name, district, category, message, "Open",
                datetime.now().isoformat(timespec="seconds")
            ))
            DB.commit()
            log_event("Feedback submitted", category)
            st.success("Feedback recorded.")

    fb = get_rows("feedback")
    st.markdown("### Submitted feedback")
    if not fb.empty:
        st.dataframe(fb, use_container_width=True, hide_index=True)

    if st.session_state.role in ["Admin", "Officer"] and not fb.empty:
        st.markdown("### Update grievance status")
        fid = st.selectbox("Feedback ID", fb["id"].tolist())
        new_status = st.selectbox(
            "Status", ["Open", "Under Review", "Resolved", "Closed"]
        )

        if st.button("Update feedback status"):
            DB.execute(
                "UPDATE feedback SET status=? WHERE id=?",
                (new_status, int(fid))
            )
            DB.commit()
            log_event("Feedback status updated", f"{fid}: {new_status}")
            st.success("Status updated.")
            st.rerun()


# --------------------------- REPORTS --------------------------------

elif page == "Reports & Analytics":
    section(
        "Reports & Analytics",
        "Project lifecycle, financial and location-based reporting."
    )
    show_lifecycle()
    show_finance(DATA)

    if not DATA.empty:
        st.markdown("### Project stages")
        st.bar_chart(DATA["DISPLAY_STAGE"].value_counts())

        st.markdown("### District / IDA financial comparison")
        district = DATA.groupby("DISPLAY_DISTRICT")[
            ["SANCTION_VALUE", "SPENT_VALUE"]
        ].sum().sort_values("SANCTION_VALUE", ascending=False).head(20)
        st.bar_chart(district)
        project_table(DATA)


# --------------------------- ADMINISTRATION ------------------------

elif page == "Administration":
    section(
        "Administration",
        "Application access and local record administration."
    )
    st.write("Current role:", st.session_state.role)

    st.markdown("### Local application database")
    st.caption(DB_PATH.name)
    st.metric("Feedback records", len(get_rows("feedback")))
    st.metric("Contractor records", len(get_rows("contractors")))
    st.metric("Approval records", len(get_rows("approvals")))
    st.metric("Milestone records", len(get_rows("milestones")))

    st.warning(
        "Configure ADMIN_USERNAME, ADMIN_PASSWORD, OFFICER_USERNAME "
        "and OFFICER_PASSWORD in Streamlit Cloud Secrets before use."
    )


# --------------------------- TIMELINE ------------------------------

elif page == "Project Progress Timeline":
    section(
        "Project Progress Timeline",
        "Record milestones and monitor project progress."
    )

    with st.form("milestone_form", clear_on_submit=True):
        project = st.text_input("Project name / reference")
        milestone = st.selectbox(
            "Milestone",
            [
                "Administrative approval", "Technical sanction",
                "Tendering", "Work commenced",
                "Mid-stage inspection", "Work completed"
            ]
        )
        due = st.date_input("Target date", value=date.today())
        status = st.selectbox(
            "Status", ["Not started", "In progress", "Completed", "Delayed"]
        )
        notes = st.text_area("Notes")
        save = st.form_submit_button("Save milestone")

    if save and project.strip():
        DB.execute("""
            INSERT INTO milestones
            (project,milestone,due_date,status,notes,created_at)
            VALUES(?,?,?,?,?,?)
        """, (
            project, milestone, str(due), status, notes,
            datetime.now().isoformat(timespec="seconds")
        ))
        DB.commit()
        log_event("Milestone added", project)
        st.success("Milestone saved.")

    st.dataframe(
        get_rows("milestones"),
        use_container_width=True,
        hide_index=True
    )


# --------------------------- CONTRACTORS ---------------------------

elif page == "Contractor Management":
    section(
        "Contractor Management",
        "Maintain a contractor register for project administration."
    )

    if st.session_state.role not in ["Admin", "Officer"]:
        st.warning("Sign in as Admin or Officer to add contractor records.")
    else:
        with st.form("contractor_form", clear_on_submit=True):
            company = st.text_input("Company / contractor")
            contact = st.text_input("Contact person")
            phone = st.text_input("Phone")
            district = st.text_input("District")
            notes = st.text_area("Notes")
            save = st.form_submit_button("Save contractor")

        if save and company.strip():
            DB.execute("""
                INSERT INTO contractors
                (company,contact,phone,district,notes,created_at)
                VALUES(?,?,?,?,?,?)
            """, (
                company, contact, phone, district, notes,
                datetime.now().isoformat(timespec="seconds")
            ))
            DB.commit()
            log_event("Contractor added", company)
            st.success("Contractor saved.")

    st.dataframe(
        get_rows("contractors"),
        use_container_width=True,
        hide_index=True
    )


# --------------------------- APPROVALS -----------------------------

elif page == "Work Approval Tracking":
    section(
        "Work Approval Tracking",
        "Record review stages and approval decisions."
    )

    if st.session_state.role not in ["Admin", "Officer"]:
        st.warning("Sign in as Admin or Officer to record approvals.")
    else:
        with st.form("approval_form", clear_on_submit=True):
            project = st.text_input("Project / work reference")
            officer = st.text_input("Reviewing officer")
            stage = st.selectbox(
                "Approval stage",
                ["Administrative", "Technical", "Tender", "Inspection", "Completion"]
            )
            status = st.selectbox(
                "Decision",
                ["Pending", "Approved", "Returned for correction", "Rejected"]
            )
            remarks = st.text_area("Remarks")
            save = st.form_submit_button("Save approval")

        if save and project.strip():
            DB.execute("""
                INSERT INTO approvals
                (project,officer,stage,status,remarks,created_at)
                VALUES(?,?,?,?,?,?)
            """, (
                project, officer, stage, status, remarks,
                datetime.now().isoformat(timespec="seconds")
            ))
            DB.commit()
            log_event("Approval saved", f"{project}: {status}")
            st.success("Approval record saved.")

    st.dataframe(
        get_rows("approvals"),
        use_container_width=True,
        hide_index=True
    )


# --------------------------- DELAY ALERTS --------------------------

elif page == "Delayed Project Alerts":
    section(
        "Delayed Project Alerts",
        "Identify records whose source status contains delay-related terms."
    )

    if not DATA.empty:
        mask = DATA["DISPLAY_STAGE"].str.contains(
            "delay|overdue|pending|stuck|not started",
            case=False, na=False
        )
        delayed = DATA[mask]
        st.metric("Potential delay / pending records", f"{len(delayed):,}")
        if not delayed.empty:
            project_table(delayed)
        else:
            st.info(
                "No delay-related status words were found. "
                "This does not confirm that all projects are on schedule."
            )
    else:
        st.info("Upload monitoring records to check status labels.")


# --------------------------- DISTRICT COMPARISON -------------------

elif page == "District Comparison":
    section(
        "District Comparison",
        "Compare project counts, sanctioned amounts and expenditure."
    )

    if not DATA.empty:
        summary = DATA.groupby("DISPLAY_DISTRICT").agg(
            Projects=("DISPLAY_WORK", "count"),
            Sanctioned=("SANCTION_VALUE", "sum"),
            Expenditure=("SPENT_VALUE", "sum")
        ).sort_values("Projects", ascending=False)

        st.bar_chart(summary["Projects"].head(20))
        st.bar_chart(summary[["Sanctioned", "Expenditure"]].head(20))
        st.dataframe(summary.reset_index(), use_container_width=True)
    else:
        st.info("No district records available.")


# --------------------------- EXPORTS --------------------------------

elif page == "Excel and PDF Exports":
    section(
        "Excel & CSV Exports",
        "Download project registers and application records."
    )

    if not DATA.empty:
        csv_data = DATA.to_csv(index=False).encode("utf-8-sig")
        st.download_button(
            "Download project data CSV",
            csv_data,
            "mplads_projects.csv",
            "text/csv"
        )

        buffer = io.BytesIO()
        try:
            with pd.ExcelWriter(buffer, engine="openpyxl") as writer:
                DATA.to_excel(writer, sheet_name="Projects", index=False)
                get_rows("feedback").to_excel(
                    writer, sheet_name="Feedback", index=False
                )
                get_rows("approvals").to_excel(
                    writer, sheet_name="Approvals", index=False
                )
                get_rows("contractors").to_excel(
                    writer, sheet_name="Contractors", index=False
                )

            st.download_button(
                "Download Excel workbook",
                buffer.getvalue(),
                "mplads_intelligence_report.xlsx",
                "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
            )
        except Exception as exc:
            st.error(f"Excel export error: {exc}")
    else:
        st.info("No project records available for export.")

    st.caption(
        "Excel and CSV exports are included. PDF generation is not "
        "included in this lightweight version."
    )


# --------------------------- AUDIT LOGS -----------------------------

elif page == "Activity and Audit Logs":
    section(
        "Activity & Audit Logs",
        "Review activity recorded by the application."
    )
    st.dataframe(
        get_rows("activity"),
        use_container_width=True,
        hide_index=True
    )


# --------------------------- DATA QUALITY --------------------------

elif page == "Data Quality Monitoring":
    section(
        "Data Quality Monitoring",
        "Review missing fields and available source registers."
    )

    if not DATA.empty:
        quality = pd.DataFrame({
            "Field": [
                "Work description", "District / IDA",
                "Constituency", "Project stage",
                "Sanction amount", "Actual amount"
            ],
            "Missing / blank records": [
                int(DATA["DISPLAY_WORK"].isin(
                    ["", "Description unavailable"]
                ).sum()),
                int(DATA["DISPLAY_DISTRICT"].isin(
                    ["", "Not specified"]
                ).sum()),
                int(DATA["DISPLAY_CONSTITUENCY"].isin(
                    ["", "Not specified"]
                ).sum()),
                int(DATA["DISPLAY_STAGE"].isin(
                    ["", "Not specified"]
                ).sum()),
                int((DATA["SANCTION_VALUE"] == 0).sum()),
                int((DATA["SPENT_VALUE"] == 0).sum())
            ]
        })

        st.dataframe(quality, use_container_width=True, hide_index=True)
        st.markdown("### Source register record counts")
        st.bar_chart(pd.Series(SOURCE_COUNTS))
    else:
        st.info("Upload datasets to run data quality checks.")


# --------------------------- FOOTER --------------------------------

st.divider()
st.markdown(
    f"""
    <div style="text-align:center;color:{MUTED};font-size:12px;padding:10px">
      <b style="color:{GREEN}">MPLADS INTELLIGENCE</b><br/>
      Karnataka Infrastructure Development &amp; Project Monitoring Portal
      <br/>Figures are based on uploaded records. Verify official values
      before administrative decisions.
      <br/>© {datetime.now().year}
    </div>
    """,
    unsafe_allow_html=True
)
