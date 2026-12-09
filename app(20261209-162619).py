from pathlib import Path
from datetime import date
import html
import pandas as pd
import plotly.express as px
import streamlit as st

# Optional backend imports are guarded so a missing/mismatched backend file
# does not prevent the public dashboard and CSV-based modules from loading.
try:
    import database as _database
except Exception as _database_error:
    _database = None
    _DATABASE_IMPORT_ERROR = str(_database_error)
else:
    _DATABASE_IMPORT_ERROR = ""

def _load_local_csvs(root):
    frames = []
    for filename, stage in [("mplads_recommended.csv", "Recommended"),
                            ("mplads_sanctioned.csv", "Sanctioned"),
                            ("mplads_completed.csv", "Completed")]:
        path = root / filename
        if path.exists():
            try:
                frame = pd.read_csv(path, low_memory=False)
                if not frame.empty:
                    frame["_STAGE"] = stage
                    frames.append(frame)
            except Exception:
                pass
    if not frames:
        return pd.DataFrame(), "No source CSV files found beside app.py."
    data = pd.concat(frames, ignore_index=True, sort=False)
    key = "WORK_RECOMMENDATION_DTL_ID"
    if key in data.columns:
        data["_RANK"] = data["_STAGE"].map({"Recommended": 1, "Sanctioned": 2, "Completed": 3}).fillna(0)
        data = data.sort_values("_RANK").replace(r"^\s*$", pd.NA, regex=True)
        data = data.groupby(key, dropna=False, sort=False, as_index=False).last()
        data = data.drop(columns=["_RANK"], errors="ignore")
    return data.reset_index(drop=True), f"Loaded {len(data):,} combined lifecycle records from the supplied CSV files."

def _backend_function(name, fallback):
    return getattr(_database, name, fallback) if _database is not None else fallback

def _no_backend(*args, **kwargs):
    return False, "Backend is unavailable. Ensure database.py is uploaded beside app.py."

def _empty_frame(*args, **kwargs):
    return pd.DataFrame()

supabase_client = _backend_function("supabase_client", lambda: None)
load_source_projects = _backend_function("load_source_projects", _load_local_csvs)
submit_feedback = _backend_function("submit_feedback", _no_backend)
list_feedback = _backend_function("list_feedback", _empty_frame)
list_updates = _backend_function("list_updates", _empty_frame)
add_project = _backend_function("add_project", _no_backend)
add_update = _backend_function("add_update", _no_backend)

try:
    from auth_backend import login_user, logout_user
except Exception as _auth_import_error:
    def login_user(email, password):
        return False, "Login backend unavailable. Upload auth_backend.py and database.py beside app.py."
    def logout_user():
        st.session_state.pop("portal_user", None)

ROOT = Path(__file__).parent
st.set_page_config(page_title="MPLADS INTELLIGENCE", page_icon="🏛️", layout="wide")

FOREST, DARK, GOLD, IVORY, RED, YELLOW = "#173D32", "#102D25", "#B18A42", "#F7F5EE", "#D62828", "#FFCD00"
st.markdown(f"""
<style>
@import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700;800&family=Playfair+Display:wght@600;700;800&display=swap');
:root{{--forest:{FOREST};--gold:{GOLD};--ivory:{IVORY};}}
.stApp{{background:{IVORY};color:#20332B;font-family:'DM Sans',sans-serif}}
[data-testid="stSidebar"]{{background:{DARK}}}
[data-testid="stSidebar"] *{{color:#fff}}
.block-container{{max-width:1500px;padding-top:1.1rem;padding-bottom:2.2rem}}
.govbar{{background:white;border:1px solid #e7dfcf;border-radius:16px;padding:12px 18px;display:flex;align-items:center;justify-content:space-between;gap:15px;margin-bottom:16px}}
.govtitle{{font-weight:900;letter-spacing:1.3px;color:{FOREST};font-size:clamp(13px,2vw,19px)}}
.govsub{{color:#6e7972;font-size:11px;letter-spacing:.8px}}
.seal{{width:54px;height:54px;border-radius:50%;border:3px solid {GOLD};background:linear-gradient(135deg,{YELLOW} 0 50%,{RED} 50%);display:flex;align-items:center;justify-content:center;font-weight:900;color:{FOREST}}}
.hero{{border-radius:18px;padding:32px;background:linear-gradient(90deg,rgba(16,45,37,.96),rgba(23,61,50,.82),rgba(23,61,50,.25)),url('https://images.unsplash.com/photo-1595658658481-d53d3f999875?auto=format&fit=crop&w=1800&q=85');background-size:cover;background-position:center;min-height:245px;color:white;margin:12px 0 20px}}
.hero h1{{font-family:'Playfair Display',serif;color:white;font-size:clamp(28px,4vw,46px);margin:8px 0}}
.hero p{{color:#f2ead9;max-width:720px}}
.kicker{{color:#e4c77e;letter-spacing:2px;font-weight:800;font-size:11px}}
.metric{{background:#fff;border:1px solid #e7dfcf;border-radius:14px;padding:15px;min-height:108px}}
.metric small{{color:#69756e;font-weight:800;letter-spacing:.7px}}
.metric strong{{display:block;color:{FOREST};font-size:clamp(18px,2vw,26px);margin-top:8px}}
.section{{font-family:'Playfair Display',serif;color:{FOREST};font-size:24px;font-weight:800;margin:16px 0 2px}}
.muted{{color:#748078;font-size:13px;margin-bottom:12px}}
div.stButton>button,div.stDownloadButton>button{{background:{FOREST};color:white;border:0;border-radius:9px;font-weight:700}}
div.stButton>button:hover,div.stDownloadButton>button:hover{{background:{DARK};color:white}}
[data-testid="stDataFrame"]{{border:1px solid #e7dfcf;border-radius:10px}}
footer{{visibility:hidden}}
</style>
""", unsafe_allow_html=True)

def section(title, sub=""):
    st.markdown(f'<div class="section">{html.escape(title)}</div><div class="muted">{html.escape(sub)}</div>', unsafe_allow_html=True)

def metric(label, value, note=""):
    st.markdown(f'<div class="metric"><small>{html.escape(label.upper())}</small><strong>{html.escape(str(value))}</strong><span class="muted">{html.escape(note)}</span></div>', unsafe_allow_html=True)

def money(v):
    return f"₹{float(v):,.2f}" if pd.notna(v) else "₹0.00"

# Header: emblem-like mark and Karnataka red/yellow state-colour panel.
st.markdown(f"""
<div class="govbar">
 <div style="display:flex;align-items:center;gap:13px">
  <img src="https://commons.wikimedia.org/wiki/Special:FilePath/Seal_of_Karnataka.svg" alt="Karnataka emblem" style="width:54px;height:54px;object-fit:contain"/>
  <div><div class="govtitle">MPLADS INTELLIGENCE</div>
  <div class="govsub">KARNATAKA DEVELOPMENT & PROJECT MONITORING SYSTEM</div></div>
 </div>
 <div style="text-align:right"><div style="font-weight:900;color:{FOREST}">ಕರ್ನಾಟಕ ಸರ್ಕಾರ</div>
 <div class="govsub">GOVERNMENT-INSPIRED ACADEMIC PROTOTYPE</div></div>
 <div style="width:48px;height:58px;border-radius:8px;border:1px solid #d7c99f;background:linear-gradient(to bottom,{YELLOW} 0 50%,{RED} 50% 100%);clip-path:polygon(25% 0,75% 0,100% 18%,90% 55%,75% 78%,55% 100%,35% 85%,20% 62%,0 40%,12% 15%)"></div>
</div>
""", unsafe_allow_html=True)

# Sidebar and authentication
with st.sidebar:
    st.markdown("## 🏛️ MPLADS INTELLIGENCE")
    st.caption("Karnataka • Project monitoring")
    user = st.session_state.get("portal_user")
    if user:
        st.success(f"Signed in: {user.get('full_name', user.get('email','Portal user'))}")
        st.caption(f"Role: {user.get('role','officer').upper()}")
        if st.button("Sign out", use_container_width=True):
            logout_user()
            st.rerun()
    else:
        st.info("Public viewing mode")
    pages = [
        "Executive Dashboard", "District Monitoring", "Project Explorer",
        "Fund Intelligence", "AI Project Intelligence", "Leadership",
        "Infrastructure Gallery", "Citizen Feedback", "Reports Centre",
        "Officer Workspace", "Administration"
    ]
    page = st.radio("PORTAL MODULES", pages, label_visibility="visible")
    st.divider()
    st.caption("Independent academic prototype • Not an official Government of Karnataka website")

# Load original government-export CSV records. No district/GPS values are fabricated.
projects, source_note = load_source_projects(ROOT)
if projects.empty:
    st.error("No MPLADS source records found. Keep the three mplads_*.csv files beside app.py in the GitHub repository.")
    st.stop()

# Normalize display columns for the uploaded official export schema.
def col(name, default=""):
    return projects[name] if name in projects.columns else pd.Series([default] * len(projects), index=projects.index)

df = projects.copy()
df["Project ID"] = col("WORK_RECOMMENDATION_DTL_ID").astype(str).replace("nan","")
df["Description"] = col("WORK_DESCRIPTION").fillna(col("ACTIVITY_NAME")).fillna("Not provided")
df["MP"] = col("MP_NAME").fillna("Not provided")
df["Constituency"] = col("CONSTITUENCY").fillna("Not provided")
df["District / IDA"] = col("IDA_NAME").fillna("Not specified")
df["Stage"] = col("_STAGE").fillna(col("WORK_STAGE")).fillna("Unclassified")
df["Category"] = col("WORK_CATEGORY").fillna("Not specified")
df["Sanction ₹"] = pd.to_numeric(col("SANCTION_AMOUNT", 0), errors="coerce").fillna(0)
df["Recommended ₹"] = pd.to_numeric(col("RECOMMENDED_AMOUNT", 0), errors="coerce").fillna(0)
df["Completed ₹"] = pd.to_numeric(col("ACTUAL_AMOUNT", 0), errors="coerce").fillna(0)

# Search / filter applied globally.
with st.sidebar:
    st.markdown("### Data filters")
    search = st.text_input("Search description, MP or constituency")
    stages = ["All stages"] + sorted(df["Stage"].dropna().astype(str).unique().tolist())
    selected_stage = st.selectbox("Project stage", stages)
filtered = df.copy()
if search:
    mask = filtered[["Description","MP","Constituency","District / IDA"]].astype(str).apply(
        lambda s: s.str.contains(search, case=False, na=False)).any(axis=1)
    filtered = filtered[mask]
if selected_stage != "All stages":
    filtered = filtered[filtered["Stage"].astype(str) == selected_stage]

total = len(filtered)
sanction = filtered["Sanction ₹"].sum()
recommend = filtered["Recommended ₹"].sum()
completed_amt = filtered["Completed ₹"].sum()

if page == "Executive Dashboard":
    st.markdown("""<div class="hero"><div class="kicker">TRANSPARENT DEVELOPMENT • STRONGER KARNATAKA</div>
    <h1>Public infrastructure intelligence</h1>
    <p>A unified view of MPLADS recommendations, sanctions, completion records, district-level coverage and project monitoring.</p></div>""", unsafe_allow_html=True)
    c = st.columns(4)
    with c[0]: metric("Records in view", f"{total:,}", "After current filters")
    with c[1]: metric("Recommended amount", money(recommend), "₹ • source export")
    with c[2]: metric("Sanctioned amount", money(sanction), "₹ • source export")
    with c[3]: metric("Completed amount", money(completed_amt), "₹ • source export")
    section("Project lifecycle", "Counts are based on the source dataset stage classification.")
    counts = filtered["Stage"].fillna("Unclassified").value_counts().rename_axis("Stage").reset_index(name="Records")
    if not counts.empty:
        fig = px.bar(counts, x="Stage", y="Records", color="Stage", color_discrete_sequence=[FOREST,GOLD,RED,"#6D8D7B"])
        fig.update_layout(showlegend=False, paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="white", height=330)
        st.plotly_chart(fig, use_container_width=True)
    section("Latest source records", source_note)
    st.dataframe(filtered[["Project ID","Description","MP","Constituency","Stage","Sanction ₹"]].head(30), use_container_width=True, hide_index=True)

elif page == "District Monitoring":
    section("Karnataka district monitoring", "The source exports contain IDA / Deputy Commissioner text, not consistently verified district boundaries or GPS coordinates.")
    dist = filtered["District / IDA"].fillna("Not specified").value_counts().head(25).rename_axis("IDA / district source label").reset_index(name="Projects")
    fig = px.bar(dist, x="Projects", y="IDA / district source label", orientation="h", color="Projects", color_continuous_scale=["#d8c89e",FOREST])
    fig.update_layout(height=650, paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="white")
    st.plotly_chart(fig, use_container_width=True)
    st.info("A true Karnataka district choropleth requires verified district names and a matching GeoJSON boundary file. This view does not invent district or GPS data.")

elif page == "Project Explorer":
    section("MPLADS project explorer", "Search and inspect the records imported from the three source exports.")
    show = filtered[["Project ID","Description","MP","Constituency","District / IDA","Category","Stage","Recommended ₹","Sanction ₹","Completed ₹"]]
    st.dataframe(show, use_container_width=True, hide_index=True)
    if not filtered.empty:
        pick = st.selectbox("Select project record", filtered.index.tolist(), format_func=lambda i: str(filtered.loc[i,"Project ID"]))
        row = filtered.loc[pick]
        with st.expander("Selected project details", expanded=True):
            st.write("**Description:**", row["Description"])
            st.write("**MP:**", row["MP"])
            st.write("**Constituency:**", row["Constituency"])
            st.write("**IDA / source district text:**", row["District / IDA"])
            st.write("**Stage:**", row["Stage"])
            st.write("**Sanction amount (₹):**", money(row["Sanction ₹"]))

elif page == "Fund Intelligence":
    section("Financial intelligence", "Amounts are shown in rupees exactly as represented by the MPLADS source exports.")
    c = st.columns(3)
    with c[0]: metric("Recommended ₹", money(recommend))
    with c[1]: metric("Sanctioned ₹", money(sanction))
    with c[2]: metric("Completed actual ₹", money(completed_amt))
    financial = pd.DataFrame({"Type":["Recommended","Sanctioned","Completed actual"],"Amount ₹":[recommend,sanction,completed_amt]})
    fig = px.bar(financial, x="Type", y="Amount ₹", color="Type", color_discrete_sequence=[FOREST,GOLD,RED])
    fig.update_layout(showlegend=False, paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="white")
    st.plotly_chart(fig, use_container_width=True)
    st.caption("Do not treat these totals as audited fund utilisation; they are calculated from the supplied exports.")

elif page == "AI Project Intelligence":
    section("AI project intelligence", "Explainable screening rules based on available stage, date and amount fields. This is not a predictive AI model.")
    risk = filtered.copy()
    def risk_reason(r):
        reasons = []
        stage = str(r.get("Stage","")).lower()
        if any(x in stage for x in ["pending","inspection","hold","delay"]): reasons.append("Stage may require follow-up")
        if pd.isna(r.get("Sanction ₹")) or float(r.get("Sanction ₹",0) or 0) == 0: reasons.append("No sanction amount recorded")
        if not str(r.get("District / IDA","")).strip() or str(r.get("District / IDA","")).lower()=="nan": reasons.append("District / IDA label missing")
        return "; ".join(reasons) if reasons else "No rule-based flag from available fields"
    risk["Screening result"] = risk.apply(risk_reason, axis=1)
    risk["Review priority"] = risk["Screening result"].apply(lambda x: "Review" if x != "No rule-based flag from available fields" else "Routine")
    st.dataframe(risk[["Project ID","Description","Stage","Screening result","Review priority"]], use_container_width=True, hide_index=True)
    st.caption("Flags are triage suggestions only. They do not establish delay, corruption, misuse or wrongdoing.")

elif page == "Leadership":
    section("Leadership & institutional context", "Leadership photographs and titles should be verified against current official government sources before public release.")
    leaders = [
        ("D. K. Shivakumar", "https://commons.wikimedia.org/wiki/Special:FilePath/Dkshivakumar.png"),
        ("Satish Jarkiholi", "https://commons.wikimedia.org/wiki/Special:FilePath/Satish_Jarkiholi,_half_length_portrait.jpg"),
    ]
    a,b = st.columns(2)
    for col, (name, portrait) in zip([a,b], leaders):
        with col:
            st.markdown(f"### {name}")
            try:
                st.image(portrait, width=190)
            except Exception:
                st.info("Portrait unavailable")
            st.caption("Verify current designation and image attribution before publication.")
    st.caption("This independent student prototype is not endorsed by any public officeholder.")

elif page == "Infrastructure Gallery":
    section("Infrastructure gallery", "Illustrative reference photographs only; not verified MPLADS project evidence.")
    gallery = [
        ("Highways & connectivity","https://images.unsplash.com/photo-1519501025264-65ba15a82390?auto=format&fit=crop&w=1000&q=85"),
        ("Road development","https://images.unsplash.com/photo-1500530855697-b586d89ba3ee?auto=format&fit=crop&w=1000&q=85"),
        ("Public buildings","https://images.unsplash.com/photo-1486406146926-c627a92ad1ab?auto=format&fit=crop&w=1000&q=85"),
        ("Education facilities","https://images.unsplash.com/photo-1580582932707-520aed937b7b?auto=format&fit=crop&w=1000&q=85"),
        ("Healthcare facilities","https://images.unsplash.com/photo-1587351021759-3e566b6ebb2f?auto=format&fit=crop&w=1000&q=85"),
        ("Water infrastructure","https://images.unsplash.com/photo-1548839140-29a749e1cf4d?auto=format&fit=crop&w=1000&q=85"),
        ("Urban infrastructure","https://images.unsplash.com/photo-1497366754035-f200968a6e72?auto=format&fit=crop&w=1000&q=85"),
        ("Community spaces","https://images.unsplash.com/photo-1503676260728-1c00da094a0b?auto=format&fit=crop&w=1000&q=85"),
        ("Bridge infrastructure","https://images.unsplash.com/photo-1511818966892-d7d671e672a2?auto=format&fit=crop&w=1000&q=85"),
    ]
    cols = st.columns(3)
    for i,(title,url) in enumerate(gallery):
        with cols[i%3]:
            st.image(url, use_container_width=True)
            st.markdown(f"**{title}**")
            st.caption("Illustrative stock photo")

elif page == "Citizen Feedback":
    section("Citizen feedback", "Submit a public observation. Avoid including sensitive personal information.")
    with st.form("citizen_feedback", clear_on_submit=True):
        category = st.selectbox("Feedback category", ["Project progress","Quality concern","Incomplete work","General suggestion","Other"])
        project_id = st.text_input("MPLADS project ID (optional)")
        name = st.text_input("Name (optional)")
        message = st.text_area("Feedback message")
        submit = st.form_submit_button("Submit feedback")
    if submit:
        if not message.strip():
            st.error("Please enter a feedback message.")
        else:
            ok, msg = submit_feedback(category, message.strip(), name.strip(), project_id.strip())
            (st.success if ok else st.error)(msg)

elif page == "Reports Centre":
    section("Reports & downloads", "Export the filtered project records and stage summaries.")
    st.download_button("Download filtered project records (CSV)", filtered.to_csv(index=False).encode("utf-8-sig"),
                       "mplads_filtered_projects.csv", "text/csv")
    summary = filtered.groupby("Stage", dropna=False).agg(records=("Project ID","count"),
        recommended_amount=("Recommended ₹","sum"), sanctioned_amount=("Sanction ₹","sum"),
        completed_actual=("Completed ₹","sum")).reset_index()
    st.dataframe(summary, use_container_width=True, hide_index=True)
    st.download_button("Download stage summary (CSV)", summary.to_csv(index=False).encode("utf-8-sig"),
                       "mplads_stage_summary.csv", "text/csv")

elif page in ["Officer Workspace","Administration"]:
    role = (st.session_state.get("portal_user") or {}).get("role")
    if not st.session_state.get("portal_user"):
        section("Secure staff sign-in", "Only authorised users created in Supabase Authentication can access staff tools.")
        with st.form("staff_login"):
            email = st.text_input("Email")
            password = st.text_input("Password", type="password")
            go = st.form_submit_button("Sign in")
        if go:
            ok, payload = login_user(email.strip(), password)
            if ok:
                st.session_state["portal_user"] = payload
                st.rerun()
            else:
                st.error(payload)
    elif page == "Administration" and role != "admin":
        st.error("Administrator role required.")
    else:
        section("Administration" if page == "Administration" else "Officer workspace",
                "Authenticated actions are stored in Supabase when configured.")
        if page == "Administration":
            st.markdown("### Add a project record")
            with st.form("new_project"):
                pid = st.text_input("Project ID *")
                description = st.text_area("Project description *")
                district = st.text_input("District / IDA label")
                mp = st.text_input("MP name")
                stage = st.selectbox("Stage", ["Recommended","Sanctioned","In Progress","Completed","Pending","On Hold"])
                amount = st.number_input("Sanction amount (₹)", min_value=0.0, step=10000.0)
                save = st.form_submit_button("Save project")
            if save:
                if not pid.strip() or not description.strip():
                    st.error("Project ID and description are required.")
                else:
                    ok, msg = add_project({"project_id":pid.strip(),"description":description.strip(),
                        "district":district.strip(),"mp_name":mp.strip(),"stage":stage,"sanction_amount":amount})
                    (st.success if ok else st.error)(msg)
        st.markdown("### Record project progress update")
        with st.form("project_update"):
            project_id = st.text_input("Project ID")
            progress = st.slider("Physical progress (%)",0,100,0)
            status = st.selectbox("Updated status", ["In Progress","Completed","Delayed","On Hold","Pending"])
            note = st.text_area("Officer note")
            save_update = st.form_submit_button("Submit progress update")
        if save_update:
            ok, msg = add_update(project_id.strip(), progress, status, note.strip(), st.session_state["portal_user"])
            (st.success if ok else st.error)(msg)
        if page == "Administration":
            section("Citizen feedback inbox")
            fb = list_feedback()
            if fb is None or fb.empty: st.caption("No feedback records available or database not connected.")
            else: st.dataframe(fb, use_container_width=True, hide_index=True)
        section("Recent project updates")
        upd = list_updates()
        if upd is None or upd.empty: st.caption("No progress updates available.")
        else: st.dataframe(upd, use_container_width=True, hide_index=True)

st.divider()
st.caption("MPLADS INTELLIGENCE • Independent academic prototype • Verify source records, officeholder details and images before any public/official use.")
