# MPLADS INTELLIGENCE — Karnataka AI-Powered Development & Project Monitoring
# Complete single-file Streamlit replacement.
# Data files supported: mplads_completed.csv, mplads_monitoring.csv,
# mplads_recommended.csv, mplads_sanctioned.csv

from pathlib import Path
from datetime import datetime, date
import sqlite3
import hashlib
import io
import re
import html

import pandas as pd
import streamlit as st

BASE = Path(__file__).resolve().parent
ASSETS = BASE / "assets"
DB_PATH = BASE / "mplads_intelligence.db"
ASSETS.mkdir(exist_ok=True)

st.set_page_config(
    page_title="MPLADS INTELLIGENCE | Karnataka",
    page_icon="🏛️",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ---------------------------- DESIGN SYSTEM ----------------------------
GREEN = "#173D32"
DARK = "#102D25"
GOLD = "#B18A42"
IVORY = "#F7F5EE"
MUTED = "#66766F"
RED = "#D62828"
YELLOW = "#FFCD00"

st.markdown(f"""
<style>
@import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700&family=Manrope:wght@400;500;600;700;800&display=swap');
:root {{ --green:{GREEN}; --dark:{DARK}; --gold:{GOLD}; --ivory:{IVORY}; }}
html, body, [class*="css"] {{ font-family:'DM Sans',sans-serif; }}
.stApp {{ background:var(--ivory); color:#20352d; }}
[data-testid="stSidebar"] {{ background:linear-gradient(180deg,#102D25 0%,#173D32 100%); }}
[data-testid="stSidebar"] * {{ color:#F7F5EE !important; }}
[data-testid="stSidebar"] [data-testid="stRadio"] label {{ padding:7px 9px; border-radius:8px; }}
h1,h2,h3,h4 {{ font-family:'Manrope',sans-serif !important; color:#173D32; letter-spacing:-.45px; }}
h1 {{ font-weight:800 !important; }}
.block-container {{ padding-top:1.2rem; padding-bottom:3rem; max-width:1500px; }}
div[data-testid="stMetric"] {{ background:white; border:1px solid #e6e4da; border-top:3px solid #B18A42; padding:15px 17px; border-radius:13px; box-shadow:0 5px 18px rgba(16,45,37,.05); }}
div[data-testid="stMetricLabel"] p {{ color:#66766F !important; font-weight:600; }}
div[data-testid="stMetricValue"] {{ color:#173D32 !important; font-family:'Manrope',sans-serif; font-weight:800; }}
.stButton>button {{ border-radius:9px; border:1px solid #B18A42; background:#173D32; color:white; font-weight:700; }}
.stButton>button:hover {{ background:#245744; border-color:#D6B56D; color:white; }}
.stDownloadButton>button {{ border-radius:9px; }}
div[data-testid="stDataFrame"] {{ border:1px solid #e6e4da; border-radius:12px; overflow:hidden; }}
hr {{ border-color:#ddd9ca; }}
.eyebrow {{ color:#B18A42; font-size:11px; font-weight:800; letter-spacing:2px; text-transform:uppercase; }}
.hero {{ border-radius:18px; min-height:300px; padding:34px 38px; color:white; background:
linear-gradient(90deg,rgba(16,45,37,.96) 0%,rgba(16,45,37,.78) 53%,rgba(16,45,37,.25) 100%),
url('https://commons.wikimedia.org/wiki/Special:FilePath/Vidhana%20Soudha%2C%20Bengaluru.jpg?width=1800') center 48%/cover no-repeat;
box-shadow:0 12px 30px rgba(16,45,37,.16); margin:8px 0 22px; display:flex; flex-direction:column; justify-content:center; }}
.hero h1 {{ color:white !important; font-size:clamp(30px,4vw,49px) !important; margin:8px 0 5px; }}
.hero p {{ color:#f2eee2; font-size:15px; max-width:650px; line-height:1.65; }}
.hero .eyebrow {{ color:#E4C77F; }}
.section-kicker {{ color:#B18A42; font-size:11px; letter-spacing:1.8px; font-weight:800; text-transform:uppercase; }}
.panel {{ background:white; border:1px solid #e8e5db; border-radius:14px; padding:18px 20px; box-shadow:0 4px 15px rgba(16,45,37,.04); }}
.person-card {{ background:white; border:1px solid #e8e5db; border-radius:14px; overflow:hidden; }}
.person-card img {{ width:100%; height:220px; object-fit:cover; }}
.person-meta {{ padding:15px 17px; }}
.person-meta strong {{ color:#173D32; font-family:'Manrope',sans-serif; font-size:17px; }}
.person-meta small {{ color:#66766F; }}
.karnataka-badge {{ display:flex; align-items:center; justify-content:center; gap:10px; background:white; border:1px solid #e5dfcd; border-radius:14px; padding:8px 12px; }}
.karnataka-badge span {{ color:#173D32; font-weight:800; font-size:12px; letter-spacing:1px; }}
.small-note {{ color:#66766F; font-size:12px; }}
</style>
""", unsafe_allow_html=True)

# ---------------------------- STORAGE ----------------------------
def db():
    con = sqlite3.connect(DB_PATH, check_same_thread=False)
    con.row_factory = sqlite3.Row
    con.execute("""CREATE TABLE IF NOT EXISTS feedback(
        id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT, district TEXT,
        category TEXT, message TEXT, status TEXT DEFAULT 'Open',
        created_at TEXT)""")
    con.execute("""CREATE TABLE IF NOT EXISTS contractors(
        id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT, company TEXT,
        phone TEXT, district TEXT, notes TEXT, created_at TEXT)""")
    con.execute("""CREATE TABLE IF NOT EXISTS approvals(
        id INTEGER PRIMARY KEY AUTOINCREMENT, project TEXT, officer TEXT,
        stage TEXT, remarks TEXT, status TEXT, created_at TEXT)""")
    con.execute("""CREATE TABLE IF NOT EXISTS activity(
        id INTEGER PRIMARY KEY AUTOINCREMENT, actor TEXT, action TEXT,
        details TEXT, created_at TEXT)""")
    con.execute("""CREATE TABLE IF NOT EXISTS milestones(
        id INTEGER PRIMARY KEY AUTOINCREMENT, project TEXT, milestone TEXT,
        due_date TEXT, status TEXT, notes TEXT, created_at TEXT)""")
    con.commit()
    return con

CON = db()

def log_action(action, details=""):
    CON.execute("INSERT INTO activity(actor,action,details,created_at) VALUES(?,?,?,?)",
                (st.session_state.get("user_role","Viewer"), action, str(details), datetime.now().isoformat(timespec="seconds")))
    CON.commit()

def rows(table):
    return pd.read_sql_query(f"SELECT * FROM {table} ORDER BY id DESC", CON)

# ---------------------------- DATA INGESTION ----------------------------
FILES = {
    "Completed": ["mplads_completed.csv", "MPLADS_Completed.csv"],
    "Monitoring": ["mplads_monitoring.csv", "MPLADS_Monitoring.csv"],
    "Recommended": ["mplads_recommended.csv", "MPLADS_Recommended.csv"],
    "Sanctioned": ["mplads_sanctioned.csv", "MPLADS_Sanctioned.csv"],
}

def norm_col(c):
    return re.sub(r"[^A-Z0-9]+", "_", str(c).strip().upper()).strip("_")

def load_datasets():
    """Load lifecycle exports and merge them by WORK_RECOMMENDATION_DTL_ID.

    Recommended, sanctioned and completed are lifecycle snapshots of the same
    works. They must not be added as separate project counts. The highest
    available lifecycle snapshot supplies the latest non-empty field values.
    Monitoring is optional and is loaded when its CSV is present.
    """
    frames = []
    source_counts = {}
    for stage, names in FILES.items():
        found = next((BASE / n for n in names if (BASE / n).exists()), None)
        if not found:
            continue
        try:
            frame = pd.read_csv(found, encoding="utf-8-sig", low_memory=False)
            frame.columns = [norm_col(c) for c in frame.columns]
            frame["SOURCE_STAGE"] = stage
            frame["SOURCE_FILE"] = found.name
            frames.append(frame)
            source_counts[stage] = len(frame)
        except Exception as exc:
            st.warning(f"Could not read {found.name}: {exc}")

    if not frames:
        return pd.DataFrame(), source_counts

    data = pd.concat(frames, ignore_index=True, sort=False)
    id_col = find_col(data, ["WORK_RECOMMENDATION_DTL_ID", "WORK_RECOMMENDATION_ID", "PROJECT_ID", "WORK_ID"])

    if id_col:
        # Canonicalise numeric-looking IDs so 12345 and 12345.0 match.
        ids = data[id_col].astype("string").str.strip()
        numeric_ids = pd.to_numeric(ids, errors="coerce")
        canonical = ids.copy()
        valid_numeric = numeric_ids.notna()
        canonical.loc[valid_numeric] = numeric_ids.loc[valid_numeric].map(lambda v: str(int(v)) if float(v).is_integer() else str(v))
        data = data.copy()
        data["_MERGE_ID"] = canonical
        data["_STAGE_RANK"] = data["SOURCE_STAGE"].map({
            "Recommended": 1, "Sanctioned": 2, "Completed": 3, "Monitoring": 4
        }).fillna(0)

        with_id = data[data["_MERGE_ID"].notna() & data["_MERGE_ID"].ne("")].copy()
        without_id = data[data["_MERGE_ID"].isna() | data["_MERGE_ID"].eq("")].copy()

        if not with_id.empty:
            # groupby.last keeps the latest non-null value in each column.
            with_id = with_id.replace(r"^\s*$", pd.NA, regex=True)
            with_id = with_id.sort_values("_STAGE_RANK").groupby(
                "_MERGE_ID", as_index=False, sort=False, dropna=False
            ).last()
            with_id = with_id.drop(columns=["_MERGE_ID", "_STAGE_RANK"], errors="ignore")
        without_id = without_id.drop(columns=["_MERGE_ID", "_STAGE_RANK"], errors="ignore")
        data = pd.concat([with_id, without_id], ignore_index=True, sort=False)
    else:
        st.warning("Project ID column was not found. Lifecycle files cannot be safely merged; exact duplicate rows only will be removed.")

    data = data.drop_duplicates().reset_index(drop=True)
    return data, source_counts

DATA, SOURCE_COUNTS = load_datasets()

def find_col(df, candidates):
    for c in candidates:
        if c in df.columns:
            return c
    return None

def num_series(df, candidates):
    c = find_col(df, candidates)
    if not c:
        return pd.Series([0.0] * len(df), index=df.index), None
    s = pd.to_numeric(df[c].astype(str).str.replace(r"[^0-9.\-]", "", regex=True), errors="coerce").fillna(0)
    return s, c

def text_series(df, candidates, default="Not specified"):
    c = find_col(df, candidates)
    if not c:
        return pd.Series([default] * len(df), index=df.index), None
    return df[c].fillna(default).astype(str).str.strip(), c

def money(v):
    try:
        v = float(v)
    except Exception:
        v = 0
    if abs(v) >= 1e7: return f"₹{v/1e7:,.2f} Cr"
    if abs(v) >= 1e5: return f"₹{v/1e5:,.2f} L"
    return f"₹{v:,.0f}"

if not DATA.empty:
    WORK, WORK_COL = text_series(DATA, ["WORK_DESCRIPTION","WORK_NAME","PROJECT_NAME","NAME_OF_WORK","DESCRIPTION","WORK"])
    DISTRICT, DISTRICT_COL = text_series(DATA, ["DISTRICT","DISTRICT_NAME","IDA_NAME"])
    CONSTITUENCY, CONSTITUENCY_COL = text_series(DATA, ["CONSTITUENCY","PARLIAMENTARY_CONSTITUENCY","MP_CONSTITUENCY"])
    STAGE, STAGE_COL = text_series(DATA, ["WORK_STAGE","STATUS","STAGE","SOURCE_STAGE"], "Unclassified")
    # The completed export is the strongest lifecycle evidence for completion.
    if "SOURCE_STAGE" in DATA.columns:
        STAGE = STAGE.where(DATA["SOURCE_STAGE"].ne("Completed"), "Completed")
    SANCTION, SANCTION_COL = num_series(DATA, ["SANCTION_AMOUNT","SANCTIONED_AMOUNT","APPROVED_AMOUNT","SANCTIONED_COST","AMOUNT_SANCTIONED"])
    SPENT, SPENT_COL = num_series(DATA, ["ACTUAL_AMOUNT","EXPENDITURE","EXPENDITURE_AMOUNT","AMOUNT_SPENT","UTILISED_AMOUNT"])
    DATA = DATA.copy()
    DATA["DISPLAY_WORK"] = WORK
    DATA["DISPLAY_DISTRICT"] = DISTRICT
    DATA["DISPLAY_CONSTITUENCY"] = CONSTITUENCY
    DATA["DISPLAY_STAGE"] = STAGE
    DATA["SANCTION_VALUE"] = SANCTION
    DATA["SPENT_VALUE"] = SPENT
    DATA["BALANCE_VALUE"] = (SANCTION - SPENT).clip(lower=0)
else:
    WORK_COL = DISTRICT_COL = CONSTITUENCY_COL = STAGE_COL = SANCTION_COL = SPENT_COL = None

# ---------------------------- BRAND / HEADER ----------------------------
def karnataka_svg():
    # Stylised state silhouette in Karnataka flag colours; emblem is decorative, not an official seal.
    return """<svg width="58" height="62" viewBox="0 0 100 110" xmlns="http://www.w3.org/2000/svg">
    <defs><clipPath id="ka"><path d="M48 4 L64 11 L72 25 L89 31 L83 44 L94 56 L78 66 L75 82 L60 89 L52 105 L39 96 L29 83 L18 77 L22 62 L8 52 L18 39 L13 25 L30 21 L35 9 Z"/></clipPath></defs>
    <g clip-path="url(#ka)"><rect width="100" height="55" fill="#FFCD00"/><rect y="55" width="100" height="55" fill="#D62828"/></g>
    <path d="M48 4 L64 11 L72 25 L89 31 L83 44 L94 56 L78 66 L75 82 L60 89 L52 105 L39 96 L29 83 L18 77 L22 62 L8 52 L18 39 L13 25 L30 21 L35 9 Z" fill="none" stroke="#8C6B2E" stroke-width="2.5"/>
    </svg>"""

def hero():
    left, right = st.columns([5,1.2], vertical_alignment="center")
    with left:
        st.markdown("""<div class="hero">
        <div class="eyebrow">Government of Karnataka • Development Intelligence</div>
        <h1>MPLADS INTELLIGENCE</h1>
        <p>Karnataka AI-Powered Development &amp; Project Monitoring System</p>
        <p>Transparent project oversight • District-level insights • Fund utilisation • Citizen participation</p>
        </div>""", unsafe_allow_html=True)
    with right:
        st.markdown(f"""<div class="karnataka-badge">{karnataka_svg()}<span>KARNATAKA<br/>ಕರ್ನಾಟಕ</span></div>""", unsafe_allow_html=True)
        st.caption("State identity • Red & yellow")

def section_title(title, subtitle):
    st.markdown(f'<div class="section-kicker">MPLADS INTELLIGENCE / GOVERNANCE PLATFORM</div><h1 style="margin:4px 0 2px">{html.escape(title)}</h1><p style="color:#66766F;margin-top:0">{html.escape(subtitle)}</p>', unsafe_allow_html=True)

# ---------------------------- SIDEBAR / LOGIN ----------------------------
PAGES = [
"Government Dashboard","Leadership Information","Karnataka District Monitoring",
"MPLADS Project Management","Fund Management","Infrastructure Gallery",
"AI Project Intelligence","Citizen Feedback","Reports & Analytics",
"Administration","Advanced Project Search and Filters","Project Progress Timeline",
"Contractor Management","Work Approval Tracking","Budget Utilization Analysis",
"Delayed Project Alerts","District Comparison","Citizen Grievance Tracking",
"Excel and PDF Exports","Activity and Audit Logs","Data Quality Monitoring",
"Project Transparency Portal"
]

with st.sidebar:
    st.markdown("## 🏛️ MPLADS")
    st.markdown("**INTELLIGENCE**")
    st.caption("Karnataka Development Monitoring")
    st.divider()
    if "user_role" not in st.session_state:
        st.session_state.user_role = "Viewer"
    with st.expander("Officer / Admin access", expanded=False):
        u = st.text_input("Username", key="login_user")
        p = st.text_input("Password", type="password", key="login_pass")
        if st.button("Sign in", use_container_width=True):
            try:
                secrets = st.secrets
                admin_u = secrets.get("ADMIN_USERNAME", "admin")
                admin_p = secrets.get("ADMIN_PASSWORD", "change-this-password")
                officer_u = secrets.get("OFFICER_USERNAME", "officer")
                officer_p = secrets.get("OFFICER_PASSWORD", "change-this-password")
            except Exception:
                admin_u, admin_p = "admin", "change-this-password"
                officer_u, officer_p = "officer", "change-this-password"
            if u == admin_u and p == admin_p:
                st.session_state.user_role = "Admin"
                st.success("Admin session started.")
                log_action("Login","Admin login")
            elif u == officer_u and p == officer_p:
                st.session_state.user_role = "Officer"
                st.success("Officer session started.")
                log_action("Login","Officer login")
            else:
                st.error("Incorrect login details.")
    st.caption(f"Access mode: {st.session_state.user_role}")
    if st.button("Sign out", use_container_width=True):
        st.session_state.user_role = "Viewer"
        st.rerun()
    st.divider()
    page = st.radio("NAVIGATION", PAGES, label_visibility="visible")
    st.divider()
    st.caption("Data sources")
    if SOURCE_COUNTS:
        for k,v in SOURCE_COUNTS.items(): st.caption(f"• {k}: {v:,} rows")
    else:
        st.caption("No MPLADS CSV files detected.")
    st.caption("Required: recommended, sanctioned and completed CSV files. Monitoring CSV is optional.")

# ---------------------------- COMMON DATA VIEWS ----------------------------
def show_kpis(df):
    if df.empty:
        cols = st.columns(4)
        for c, label in zip(cols, ["Projects","Sanctioned value","Reported expenditure","Districts"]):
            c.metric(label, "—")
        return
    sanctioned = df["SANCTION_VALUE"].sum()
    spent = df["SPENT_VALUE"].sum()
    district_count = df["DISPLAY_DISTRICT"].replace("Not specified","").nunique()
    cols = st.columns(4)
    cols[0].metric("Project records", f"{len(df):,}")
    cols[1].metric("Sanctioned value", money(sanctioned))
    cols[2].metric("Reported expenditure", money(spent))
    cols[3].metric("Districts represented", f"{district_count:,}")
    if sanctioned > 0:
        st.progress(min(max(spent/sanctioned,0),1), text=f"Reported expenditure against sanctioned amount: {spent/sanctioned:.1%}")
    else:
        st.info("Sanctioned amount fields were not detected in the uploaded dataset.")

def filtered_projects(df):
    if df.empty: return df
    a,b,c = st.columns(3)
    districts = sorted(df["DISPLAY_DISTRICT"].dropna().unique().tolist())
    stages = sorted(df["DISPLAY_STAGE"].dropna().unique().tolist())
    with a: d = st.multiselect("District", districts, default=[])
    with b: s = st.multiselect("Project stage", stages, default=[])
    with c: q = st.text_input("Search project / constituency")
    out = df.copy()
    if d: out = out[out["DISPLAY_DISTRICT"].isin(d)]
    if s: out = out[out["DISPLAY_STAGE"].isin(s)]
    if q:
        mask = out["DISPLAY_WORK"].str.contains(q, case=False, na=False) | out["DISPLAY_CONSTITUENCY"].str.contains(q, case=False, na=False)
        out = out[mask]
    return out

def project_table(df):
    if df.empty:
        st.warning("No project data is available. Upload the four MPLADS CSV files to your GitHub repository.")
        return
    cols = [c for c in ["DISPLAY_WORK","DISPLAY_DISTRICT","DISPLAY_CONSTITUENCY","DISPLAY_STAGE","SANCTION_VALUE","SPENT_VALUE","BALANCE_VALUE","SOURCE_FILE"] if c in df.columns]
    st.dataframe(df[cols].rename(columns={
        "DISPLAY_WORK":"Project / Work","DISPLAY_DISTRICT":"District","DISPLAY_CONSTITUENCY":"Constituency",
        "DISPLAY_STAGE":"Stage","SANCTION_VALUE":"Sanctioned (₹)","SPENT_VALUE":"Reported expenditure (₹)",
        "BALANCE_VALUE":"Balance (₹)","SOURCE_FILE":"Source file"}), use_container_width=True, hide_index=True)

def bar_chart(series, title, xname="Category", yname="Records"):
    st.markdown(f"**{title}**")
    if series.empty:
        st.info("No matching data to chart.")
    else:
        st.bar_chart(series, height=300)

def image_panel(path, caption, height=230):
    if path.exists():
        st.image(str(path), caption=caption, use_container_width=True)
    else:
        st.markdown(f"""<div class="panel" style="height:{height}px;display:flex;align-items:center;justify-content:center;text-align:center;background:linear-gradient(135deg,#e8e3d3,#f9f7f0)">
        <div><div style="font-size:36px">🏛️</div><b style="color:#173D32">{html.escape(caption)}</b><br/><small style="color:#66766F">Add the image file in the assets folder</small></div></div>""", unsafe_allow_html=True)

# ---------------------------- PAGES ----------------------------
if page == "Government Dashboard":
    hero()
    section_title("Government Dashboard","A consolidated view of MPLADS project records, financial progress and district coverage.")
    show_kpis(DATA)
    if SOURCE_COUNTS:
        st.markdown("### Lifecycle source records")
        sc1, sc2, sc3 = st.columns(3)
        sc1.metric("Recommended source records", f"{SOURCE_COUNTS.get('Recommended', 0):,}")
        sc2.metric("Sanctioned source records", f"{SOURCE_COUNTS.get('Sanctioned', 0):,}")
        sc3.metric("Completed source records", f"{SOURCE_COUNTS.get('Completed', 0):,}")
        st.caption("These are counts from each source export. The same project can appear in more than one lifecycle file; the consolidated project register merges matching project IDs and does not add overlapping records together.")
    if not DATA.empty:
        x,y = st.columns(2)
        with x:
            stage_counts = DATA["DISPLAY_STAGE"].value_counts().head(10)
            bar_chart(stage_counts, "Project records by stage")
        with y:
            district_counts = DATA["DISPLAY_DISTRICT"].value_counts().head(12)
            bar_chart(district_counts, "Top districts by project records")
        st.markdown("### Latest project records")
        project_table(DATA.head(12))
    else:
        st.info("Add mplads_recommended.csv, mplads_sanctioned.csv and mplads_completed.csv beside app.py. mplads_monitoring.csv is optional.")

elif page == "Leadership Information":
    hero()
    section_title("Leadership & Institutional Overview","Leadership information shown for public-facing project context.")
    c1,c2 = st.columns(2)
    with c1:
        image_panel(ASSETS/"cm_photo.jpg","Shri D. K. Shivakumar")
        st.markdown("### Shri D. K. Shivakumar")
        st.markdown("**Hon’ble Chief Minister of Karnataka**")
        st.caption("Leadership profile • Government of Karnataka")
    with c2:
        image_panel(ASSETS/"minister_photo.jpg","Shri Satish Jarkiholi")
        st.markdown("### Shri Satish Jarkiholi")
        st.markdown("**Hon’ble Minister, Public Works Department**")
        st.caption("Public Works Department • Government of Karnataka")
    st.info("For authentic portraits, place the official photographs in assets/cm_photo.jpg and assets/minister_photo.jpg. The app does not fabricate or AI-generate photographs of public officials.")
    st.markdown("### Institutional setting")
    image_panel(ASSETS/"vidhana_soudha.jpg","Vidhana Soudha, Bengaluru",height=190)
    st.caption("The hero banner uses a Wikimedia Commons photograph of Vidhana Soudha. You may replace it with your preferred licensed image at assets/vidhana_soudha.jpg.")

elif page == "Karnataka District Monitoring":
    section_title("Karnataka District Monitoring","Explore the district distribution of project records. District totals are based only on uploaded records.")
    show_kpis(DATA)
    if not DATA.empty:
        district_summary = DATA.groupby("DISPLAY_DISTRICT").agg(
            Projects=("DISPLAY_WORK","count"), Sanctioned=("SANCTION_VALUE","sum"),
            Expenditure=("SPENT_VALUE","sum")).sort_values("Projects",ascending=False).reset_index()
        st.bar_chart(district_summary.set_index("DISPLAY_DISTRICT")[["Projects"]], height=360)
        st.dataframe(district_summary, use_container_width=True, hide_index=True)
    else: st.warning("District monitoring requires district names in your CSV files.")

elif page == "MPLADS Project Management":
    section_title("MPLADS Project Management","Review, search and inspect the consolidated project register.")
    selected = filtered_projects(DATA)
    st.caption(f"{len(selected):,} records match the current filters.")
    project_table(selected)

elif page == "Fund Management":
    section_title("Fund Management","Sanctioned amounts, reported expenditure and remaining balances.")
    show_kpis(DATA)
    if not DATA.empty:
        fund = DATA.groupby("DISPLAY_DISTRICT")[["SANCTION_VALUE","SPENT_VALUE","BALANCE_VALUE"]].sum().sort_values("SANCTION_VALUE",ascending=False).head(15)
        st.bar_chart(fund, height=360)
        st.dataframe(fund.reset_index(), use_container_width=True, hide_index=True)
    else: st.warning("No financial fields detected.")

elif page == "Infrastructure Gallery":
    section_title("Infrastructure Gallery","A visual showcase of public infrastructure and development works.")
    gallery = [
        ("road.jpg","Road development"),("bridge.jpg","Bridge infrastructure"),
        ("building.jpg","Public buildings"),("water.jpg","Water supply"),
        ("school.jpg","Education infrastructure"),("health.jpg","Healthcare facilities"),
        ("highway.jpg","Highway development"),("construction.jpg","Construction works"),
        ("community.jpg","Community assets")]
    for i in range(0,len(gallery),3):
        cols = st.columns(3)
        for col,(fname,cap) in zip(cols,gallery[i:i+3]):
            with col: image_panel(ASSETS/fname,cap,height=190)

elif page == "AI Project Intelligence":
    section_title("AI Project Intelligence","Rule-based indicators derived from available project records. This is not a trained AI model.")
    if not DATA.empty:
        total = len(DATA)
        missing = DATA[["DISPLAY_WORK","DISPLAY_DISTRICT","DISPLAY_STAGE"]].isna().sum().sum()
        high_spend = DATA[DATA["SPENT_VALUE"] > DATA["SANCTION_VALUE"]]
        st.metric("Records with expenditure above sanction", f"{len(high_spend):,}")
        st.metric("Records with missing key fields", f"{missing:,}")
        if len(high_spend):
            st.warning("Potential over-sanction expenditure detected. Verify the source records before taking action.")
            project_table(high_spend)
        else: st.success("No records show expenditure above sanctioned amount in the loaded dataset.")
        st.markdown("### Data-driven observations")
        st.write(f"• {total:,} consolidated project records are available.")
        st.write(f"• {DATA['DISPLAY_DISTRICT'].nunique():,} distinct district labels are present.")
        st.write(f"• {DATA['DISPLAY_STAGE'].nunique():,} distinct stage/status labels are present.")
    else: st.info("Upload the MPLADS datasets to generate project intelligence.")

elif page in ["Citizen Feedback","Citizen Grievance Tracking"]:
    is_grievance = page == "Citizen Grievance Tracking"
    section_title(page,"Submit citizen observations and track the recorded status.")
    with st.form("feedback_form",clear_on_submit=True):
        name = st.text_input("Name")
        district = st.text_input("District")
        category = st.selectbox("Category",["Project quality","Work delay","Fund transparency","Public safety","Other"])
        message = st.text_area("Feedback / grievance details")
        submitted = st.form_submit_button("Submit feedback")
    if submitted:
        if not message.strip(): st.error("Please enter the feedback details.")
        else:
            CON.execute("INSERT INTO feedback(name,district,category,message,status,created_at) VALUES(?,?,?,?,?,?)",
                (name,district,category,message,"Open",datetime.now().isoformat(timespec="seconds")))
            CON.commit(); log_action("Citizen feedback submitted",category); st.success("Your feedback has been recorded.")
    fb = rows("feedback")
    st.markdown("### Recorded submissions")
    if not fb.empty: st.dataframe(fb, use_container_width=True, hide_index=True)
    else: st.caption("No submissions have been recorded yet.")
    if st.session_state.user_role in ["Admin","Officer"] and not fb.empty:
        st.markdown("### Update grievance status")
        fid = st.selectbox("Submission ID",fb["id"].tolist())
        status = st.selectbox("New status",["Open","Under Review","Resolved","Closed"])
        if st.button("Update status"):
            CON.execute("UPDATE feedback SET status=? WHERE id=?",(status,int(fid))); CON.commit()
            log_action("Feedback status updated",f"ID {fid}: {status}"); st.success("Status updated."); st.rerun()

elif page == "Reports & Analytics":
    section_title("Reports & Analytics","Visual summaries and downloadable project records.")
    show_kpis(DATA)
    if not DATA.empty:
        st.bar_chart(DATA["DISPLAY_STAGE"].value_counts(),height=300)
        st.bar_chart(DATA.groupby("DISPLAY_DISTRICT")["SANCTION_VALUE"].sum().sort_values(ascending=False).head(15),height=300)
        project_table(DATA)
    else: st.info("Upload project datasets to create reports.")

elif page == "Administration":
    section_title("Administration","Manage local application records and review access configuration.")
    st.markdown("### Access")
    st.write(f"Current session role: **{st.session_state.user_role}**")
    st.caption("For deployment, set ADMIN_USERNAME, ADMIN_PASSWORD, OFFICER_USERNAME and OFFICER_PASSWORD in Streamlit Secrets. Change the default credentials before publishing.")
    st.markdown("### Local database")
    st.write(f"Database file: `{DB_PATH.name}`")
    st.metric("Feedback submissions",len(rows("feedback")))
    st.metric("Contractor records",len(rows("contractors")))
    st.metric("Approval records",len(rows("approvals")))
    if st.session_state.user_role == "Admin":
        if st.button("Record administration audit event"):
            log_action("Administration check","Admin reviewed application settings"); st.success("Audit event recorded.")

elif page == "Advanced Project Search and Filters":
    section_title("Advanced Project Search & Filters","Combine district, stage and keyword filters to locate project records.")
    selected = filtered_projects(DATA)
    st.metric("Matching records",f"{len(selected):,}")
    project_table(selected)

elif page == "Project Progress Timeline":
    section_title("Project Progress Timeline","Record and monitor project milestones.")
    with st.form("milestone_form",clear_on_submit=True):
        project = st.text_input("Project name / ID")
        milestone = st.selectbox("Milestone",["Administrative approval","Technical sanction","Tendering","Work commenced","Mid-stage inspection","Work completed"])
        due = st.date_input("Target date",value=date.today())
        status = st.selectbox("Status",["Not started","In progress","Completed","Delayed"])
        notes = st.text_area("Notes")
        ok = st.form_submit_button("Add milestone")
    if ok and project.strip():
        CON.execute("INSERT INTO milestones(project,milestone,due_date,status,notes,created_at) VALUES(?,?,?,?,?,?)",
                    (project,milestone,str(due),status,notes,datetime.now().isoformat(timespec="seconds")))
        CON.commit(); log_action("Milestone added",project); st.success("Milestone saved.")
    m = rows("milestones")
    if not m.empty: st.dataframe(m,use_container_width=True,hide_index=True)
    else: st.caption("No milestones recorded yet.")

elif page == "Contractor Management":
    section_title("Contractor Management","Maintain a local register of contractors associated with development works.")
    if st.session_state.user_role not in ["Admin","Officer"]: st.warning("Sign in as an Officer or Admin to add contractor records.")
    else:
        with st.form("contractor_form",clear_on_submit=True):
            name = st.text_input("Contact person")
            company = st.text_input("Company / contractor name")
            phone = st.text_input("Phone")
            district = st.text_input("District")
            notes = st.text_area("Notes")
            ok = st.form_submit_button("Save contractor")
        if ok and company.strip():
            CON.execute("INSERT INTO contractors(name,company,phone,district,notes,created_at) VALUES(?,?,?,?,?,?)",
                (name,company,phone,district,notes,datetime.now().isoformat(timespec="seconds")))
            CON.commit(); log_action("Contractor added",company); st.success("Contractor saved.")
    cdata = rows("contractors")
    if not cdata.empty: st.dataframe(cdata,use_container_width=True,hide_index=True)

elif page == "Work Approval Tracking":
    section_title("Work Approval Tracking","Record administrative review and approval decisions.")
    if st.session_state.user_role not in ["Admin","Officer"]: st.warning("Sign in as an Officer or Admin to record approvals.")
    else:
        with st.form("approval_form",clear_on_submit=True):
            project = st.text_input("Project / work reference")
            officer = st.text_input("Reviewing officer")
            stage = st.selectbox("Approval stage",["Administrative","Technical","Tender","Inspection","Completion"])
            status = st.selectbox("Decision",["Pending","Approved","Returned for correction","Rejected"])
            remarks = st.text_area("Remarks")
            ok = st.form_submit_button("Save approval record")
        if ok and project.strip():
            CON.execute("INSERT INTO approvals(project,officer,stage,remarks,status,created_at) VALUES(?,?,?,?,?,?)",
                (project,officer,stage,remarks,status,datetime.now().isoformat(timespec="seconds")))
            CON.commit(); log_action("Approval record saved",f"{project}: {status}"); st.success("Approval record saved.")
    ad = rows("approvals")
    if not ad.empty: st.dataframe(ad,use_container_width=True,hide_index=True)

elif page == "Budget Utilization Analysis":
    section_title("Budget Utilization Analysis","Compare sanctioned values, expenditure and available balances.")
    if not DATA.empty:
        total_s = DATA["SANCTION_VALUE"].sum(); total_e = DATA["SPENT_VALUE"].sum()
        a,b,c = st.columns(3)
        a.metric("Sanctioned",money(total_s)); b.metric("Reported expenditure",money(total_e)); c.metric("Unspent balance",money(max(total_s-total_e,0)))
        if total_s > 0: st.metric("Utilisation rate",f"{total_e/total_s:.1%}")
        district = DATA.groupby("DISPLAY_DISTRICT")[["SANCTION_VALUE","SPENT_VALUE"]].sum()
        st.bar_chart(district.head(20),height=360)
    else: st.info("No financial data available.")

elif page == "Delayed Project Alerts":
    section_title("Delayed Project Alerts","A preliminary exception view based on status labels in the source data.")
    if not DATA.empty:
        mask = DATA["DISPLAY_STAGE"].str.contains("delay|overdue|stuck|pending|not started",case=False,na=False)
        delayed = DATA[mask]
        st.metric("Records with delay/pending keywords",f"{len(delayed):,}")
        if len(delayed): project_table(delayed)
        else: st.success("No delay-related status keywords were found. This does not prove that every project is on schedule.")
    else: st.info("Upload monitoring data to identify delay-related records.")

elif page == "District Comparison":
    section_title("District Comparison","Compare project counts and financial values across districts.")
    if not DATA.empty:
        d = DATA.groupby("DISPLAY_DISTRICT").agg(Projects=("DISPLAY_WORK","count"),Sanctioned=("SANCTION_VALUE","sum"),Expenditure=("SPENT_VALUE","sum")).sort_values("Projects",ascending=False)
        st.bar_chart(d[["Projects"]],height=330)
        st.bar_chart(d[["Sanctioned","Expenditure"]],height=330)
        st.dataframe(d.reset_index(),use_container_width=True,hide_index=True)
    else: st.info("District comparison needs project records.")

elif page == "Excel and PDF Exports":
    section_title("Excel & CSV Exports","Download the currently loaded MPLADS records and application registers.")
    if not DATA.empty:
        csv_bytes = DATA.to_csv(index=False).encode("utf-8-sig")
        st.download_button("Download project data (CSV)",csv_bytes,"mplads_projects_export.csv","text/csv")
        buffer = io.BytesIO()
        try:
            with pd.ExcelWriter(buffer,engine="openpyxl") as writer:
                DATA.to_excel(writer,index=False,sheet_name="Projects")
                rows("feedback").to_excel(writer,index=False,sheet_name="Feedback")
                rows("approvals").to_excel(writer,index=False,sheet_name="Approvals")
            st.download_button("Download workbook (Excel)",buffer.getvalue(),"mplads_intelligence_report.xlsx",
                               "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")
        except Exception as exc: st.warning(f"Excel export unavailable: {exc}")
    else: st.info("No project dataset to export.")
    st.caption("PDF export is not included in this lightweight build; use the Excel export for complete tabular reporting.")

elif page == "Activity and Audit Logs":
    section_title("Activity & Audit Logs","Review actions recorded by this application on its local database.")
    audit = rows("activity")
    if not audit.empty: st.dataframe(audit,use_container_width=True,hide_index=True)
    else: st.caption("No audit events recorded yet.")

elif page == "Data Quality Monitoring":
    section_title("Data Quality Monitoring","Review missing fields, duplicate rows and dataset completeness.")
    if not DATA.empty:
        quality = pd.DataFrame({
            "Field":["Project description","District","Constituency","Stage","Sanction amount","Expenditure"],
            "Detected source column":[WORK_COL,DISTRICT_COL,CONSTITUENCY_COL,STAGE_COL,SANCTION_COL,SPENT_COL],
            "Missing / blank records":[
                int(DATA["DISPLAY_WORK"].isin(["","Not specified"]).sum()),
                int(DATA["DISPLAY_DISTRICT"].isin(["","Not specified"]).sum()),
                int(DATA["DISPLAY_CONSTITUENCY"].isin(["","Not specified"]).sum()),
                int(DATA["DISPLAY_STAGE"].isin(["","Not specified"]).sum()),
                int((DATA["SANCTION_VALUE"]==0).sum()),
                int((DATA["SPENT_VALUE"]==0).sum())]})
        st.dataframe(quality,use_container_width=True,hide_index=True)
        st.metric("Consolidated records",f"{len(DATA):,}")
        st.metric("Exact duplicate rows removed", "See source data before consolidation")
    else: st.info("Upload datasets to run data-quality checks.")

elif page == "Project Transparency Portal":
    section_title("Project Transparency Portal","A public-facing, read-only view of project records available in the uploaded dataset.")
    if not DATA.empty:
        selected = filtered_projects(DATA)
        st.metric("Publicly viewable records",f"{len(selected):,}")
        project_table(selected)
        st.caption("Only fields present in the uploaded source files can be displayed. Personal or confidential fields should be removed from source CSVs before publication.")
    else: st.info("No project records have been uploaded.")

# ---------------------------- FOOTER ----------------------------
st.divider()
st.markdown(
    f"<div style='text-align:center;color:#66766F;font-size:12px;padding:8px'>"
    f"<b style='color:#173D32'>MPLADS INTELLIGENCE</b> · Karnataka AI-Powered Development & Project Monitoring System"
    f"<br/>Data shown is based on uploaded records. Verify official figures before administrative decisions. "
    f"© {datetime.now().year}</div>", unsafe_allow_html=True
)
