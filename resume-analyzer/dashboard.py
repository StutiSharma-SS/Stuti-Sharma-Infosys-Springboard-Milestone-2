import streamlit as st
import requests
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
import numpy as np

# ─── Page Config ──────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="AI Resume Analyzer Dashboard",
    page_icon="📄",
    layout="wide"
)

API_BASE = "http://127.0.0.1:5000"

# ─── Custom CSS ───────────────────────────────────────────────────────────────
st.markdown("""
<style>
    .main-header {
        font-size: 2.5rem;
        font-weight: 800;
        background: linear-gradient(90deg, #4f46e5, #7c3aed);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        text-align: center;
        margin-bottom: 0.5rem;
    }
    .sub-header {
        text-align: center;
        color: #6b7280;
        margin-bottom: 2rem;
        font-size: 1rem;
    }
    .metric-card {
        background: white;
        border-radius: 12px;
        padding: 1.5rem;
        border: 1px solid #e5e7eb;
        box-shadow: 0 2px 8px rgba(0,0,0,0.06);
        text-align: center;
    }
    .score-big {
        font-size: 3.5rem;
        font-weight: 900;
        color: #4f46e5;
    }
    .tag {
        display: inline-block;
        background: #ede9fe;
        color: #5b21b6;
        padding: 0.3rem 0.7rem;
        border-radius: 20px;
        font-size: 0.82rem;
        margin: 0.2rem;
        font-weight: 500;
    }
    .strength-item {
        background: #f0fdf4;
        border-left: 4px solid #22c55e;
        padding: 0.6rem 1rem;
        border-radius: 6px;
        margin: 0.3rem 0;
        color: #15803d;
    }
    .weakness-item {
        background: #fff7ed;
        border-left: 4px solid #f97316;
        padding: 0.6rem 1rem;
        border-radius: 6px;
        margin: 0.3rem 0;
        color: #c2410c;
    }
    .suggestion-item {
        background: #eff6ff;
        border-left: 4px solid #3b82f6;
        padding: 0.6rem 1rem;
        border-radius: 6px;
        margin: 0.3rem 0;
        color: #1d4ed8;
    }
    .missing-item {
        background: #fef2f2;
        border-left: 4px solid #ef4444;
        padding: 0.6rem 1rem;
        border-radius: 6px;
        margin: 0.3rem 0;
        color: #b91c1c;
    }
    .section-title {
        font-size: 1.1rem;
        font-weight: 700;
        color: #1f2937;
        margin-bottom: 0.75rem;
        padding-bottom: 0.4rem;
        border-bottom: 2px solid #e5e7eb;
    }
    .info-box {
        background: #f9fafb;
        border-radius: 10px;
        padding: 1rem 1.5rem;
        border: 1px solid #e5e7eb;
        margin-bottom: 0.5rem;
    }
</style>
""", unsafe_allow_html=True)


# ─── Session State ────────────────────────────────────────────────────────────
if "logged_in" not in st.session_state:
    st.session_state.logged_in = False
if "user" not in st.session_state:
    st.session_state.user = None
if "session_cookies" not in st.session_state:
    st.session_state.session_cookies = None
if "current_analysis" not in st.session_state:
    st.session_state.current_analysis = None


# ─── Helper Functions ─────────────────────────────────────────────────────────

def api_post(endpoint, data=None, files=None):
    try:
        kwargs = {"cookies": st.session_state.session_cookies}
        if files:
            resp = requests.post(f"{API_BASE}{endpoint}", files=files, **kwargs, timeout=60)
        else:
            resp = requests.post(f"{API_BASE}{endpoint}", json=data, **kwargs, timeout=30)
        # Save cookies from response
        if resp.cookies:
            st.session_state.session_cookies = resp.cookies
        return resp.json(), resp.status_code
    except requests.exceptions.ConnectionError:
        return {"success": False, "message": "Cannot connect to backend. Make sure Flask is running."}, 503
    except Exception as e:
        return {"success": False, "message": str(e)}, 500


def api_get(endpoint):
    try:
        resp = requests.get(f"{API_BASE}{endpoint}", cookies=st.session_state.session_cookies, timeout=30)
        return resp.json(), resp.status_code
    except requests.exceptions.ConnectionError:
        return {"success": False, "message": "Cannot connect to backend."}, 503
    except Exception as e:
        return {"success": False, "message": str(e)}, 500


def score_color(score):
    if score >= 75:
        return "#22c55e"
    elif score >= 50:
        return "#f59e0b"
    else:
        return "#ef4444"


def score_label(score):
    if score >= 85:
        return "Excellent"
    elif score >= 70:
        return "Good"
    elif score >= 50:
        return "Average"
    else:
        return "Needs Work"


# ─── Login / Register Panel ───────────────────────────────────────────────────

def show_auth():
    st.markdown('<div class="main-header">📄 AI Resume Analyzer</div>', unsafe_allow_html=True)
    st.markdown('<div class="sub-header">Analyze your resume with AI-powered insights</div>', unsafe_allow_html=True)

    tab1, tab2 = st.tabs(["🔑 Login", "📝 Register"])

    with tab1:
        with st.form("login_form"):
            email = st.text_input("Email Address")
            password = st.text_input("Password", type="password")
            submitted = st.form_submit_button("Login", use_container_width=True)
            if submitted:
                if not email or not password:
                    st.error("Please fill in all fields.")
                else:
                    result, status = api_post("/login", {"email": email, "password": password})
                    if result.get("success"):
                        st.session_state.logged_in = True
                        st.session_state.user = result["user"]
                        st.success("Login successful!")
                        st.rerun()
                    else:
                        st.error(result.get("message", "Login failed."))

    with tab2:
        with st.form("register_form"):
            full_name = st.text_input("Full Name")
            reg_email = st.text_input("Email Address", key="reg_email")
            reg_pass = st.text_input("Password", type="password", key="reg_pass")
            reg_confirm = st.text_input("Confirm Password", type="password", key="reg_confirm")
            submitted = st.form_submit_button("Create Account", use_container_width=True)
            if submitted:
                if not full_name or not reg_email or not reg_pass or not reg_confirm:
                    st.error("All fields are required.")
                elif reg_pass != reg_confirm:
                    st.error("Passwords do not match.")
                elif len(reg_pass) < 6:
                    st.error("Password must be at least 6 characters.")
                else:
                    result, status = api_post("/register", {
                        "full_name": full_name,
                        "email": reg_email,
                        "password": reg_pass,
                        "confirm_password": reg_confirm
                    })
                    if result.get("success"):
                        st.success("Account created! Please log in.")
                    else:
                        st.error(result.get("message", "Registration failed."))


# ─── Upload Panel ─────────────────────────────────────────────────────────────

def show_upload():
    st.markdown("### 📤 Upload Resume for Analysis")
    st.markdown("Upload a **.pdf** or **.docx** file to get an AI-powered analysis.")

    uploaded_file = st.file_uploader(
        "Choose your resume",
        type=["pdf", "docx"],
        help="Supported formats: PDF, DOCX"
    )

    if uploaded_file:
        col1, col2 = st.columns([2, 1])
        with col1:
            st.info(f"📎 Selected: **{uploaded_file.name}** ({round(uploaded_file.size / 1024, 1)} KB)")
        with col2:
            if st.button("🚀 Analyze Resume", use_container_width=True, type="primary"):
                with st.spinner("Analyzing your resume with AI... This may take a moment."):
                    files = {"resume": (uploaded_file.name, uploaded_file.getvalue(),
                                        "application/octet-stream")}
                    result, status = api_post("/upload", files=files)
                    if result.get("success"):
                        analysis_id = result["analysis_id"]
                        analysis_result, _ = api_get(f"/analysis/{analysis_id}")
                        if analysis_result.get("success"):
                            st.session_state.current_analysis = analysis_result["analysis"]
                            st.success("✅ Analysis complete! View your results below.")
                            st.rerun()
                        else:
                            st.error("Analysis saved but could not be retrieved.")
                    else:
                        st.error(result.get("message", "Upload failed. Please try again."))


# ─── Charts ───────────────────────────────────────────────────────────────────

def render_skills_bar_chart(skills):
    if not skills:
        st.info("No skills data available.")
        return

    # Create a simple frequency chart (all skills = 1 occurrence)
    display_skills = skills[:12]  # limit for readability
    values = [1] * len(display_skills)

    fig, ax = plt.subplots(figsize=(8, max(4, len(display_skills) * 0.5)))
    colors = plt.cm.Blues(np.linspace(0.4, 0.9, len(display_skills)))
    bars = ax.barh(display_skills, values, color=colors, edgecolor="white", height=0.6)

    ax.set_xlabel("Skill Identified", fontsize=10)
    ax.set_title("Skills Distribution", fontsize=13, fontweight="bold", pad=12)
    ax.set_xlim(0, 1.5)
    ax.set_xticks([])
    ax.invert_yaxis()
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["bottom"].set_visible(False)

    for bar in bars:
        ax.text(bar.get_width() + 0.03, bar.get_y() + bar.get_height() / 2,
                "✓", va="center", fontsize=11, color="#4f46e5")

    plt.tight_layout()
    st.pyplot(fig)
    plt.close()


def render_evaluation_pie_chart(analysis):
    score = analysis.get("score", 0)
    strengths_count = len(analysis.get("strengths", []))
    weaknesses_count = len(analysis.get("weaknesses", []))
    missing_count = len(analysis.get("missing_skills", []))

    total = strengths_count + weaknesses_count + missing_count
    if total == 0:
        total = 3
        strengths_count = weaknesses_count = missing_count = 1

    labels = ["Strengths", "Weaknesses", "Missing Skills"]
    sizes = [strengths_count, weaknesses_count, missing_count]
    colors = ["#22c55e", "#f97316", "#ef4444"]
    explode = (0.05, 0.05, 0.05)

    fig, ax = plt.subplots(figsize=(6, 5))
    wedges, texts, autotexts = ax.pie(
        sizes,
        labels=labels,
        colors=colors,
        explode=explode,
        autopct="%1.0f%%",
        startangle=140,
        textprops={"fontsize": 10}
    )
    for at in autotexts:
        at.set_fontsize(9)
        at.set_color("white")
        at.set_fontweight("bold")

    ax.set_title("Resume Evaluation Breakdown", fontsize=13, fontweight="bold", pad=15)
    plt.tight_layout()
    st.pyplot(fig)
    plt.close()


# ─── Analysis Dashboard ───────────────────────────────────────────────────────

def show_dashboard(analysis):
    score = analysis.get("score", 0)
    skills = analysis.get("skills", [])
    total_possible_skills = len(skills) + len(analysis.get("missing_skills", []))
    skill_match_pct = round((len(skills) / total_possible_skills * 100) if total_possible_skills > 0 else 0)

    # Header
    st.markdown(f"""
    <div style='background: linear-gradient(135deg, #4f46e5, #7c3aed); border-radius: 16px;
         padding: 2rem; color: white; margin-bottom: 1.5rem;'>
        <h1 style='margin:0; font-size:1.8rem;'>📊 Resume Analysis Dashboard</h1>
        <p style='margin:0.5rem 0 0; opacity:0.85;'>
            Candidate: <strong>{analysis.get('candidate_name', 'Unknown')}</strong> &nbsp;|&nbsp;
            File: <em>{analysis.get('filename', '')}</em>
        </p>
    </div>
    """, unsafe_allow_html=True)

    # ── Score Row ──
    col1, col2, col3 = st.columns(3)
    with col1:
        st.markdown(f"""
        <div class='metric-card'>
            <div style='font-size:0.9rem; color:#6b7280; margin-bottom:0.5rem;'>Resume Score</div>
            <div class='score-big' style='color:{score_color(score)};'>{score}</div>
            <div style='font-size:0.85rem; color:#6b7280;'>out of 100 — <strong>{score_label(score)}</strong></div>
        </div>
        """, unsafe_allow_html=True)

    with col2:
        st.markdown(f"""
        <div class='metric-card'>
            <div style='font-size:0.9rem; color:#6b7280; margin-bottom:0.5rem;'>Skill Match</div>
            <div class='score-big' style='color:#7c3aed;'>{skill_match_pct}%</div>
            <div style='font-size:0.85rem; color:#6b7280;'>{len(skills)} of {total_possible_skills} expected skills</div>
        </div>
        """, unsafe_allow_html=True)

    with col3:
        st.markdown(f"""
        <div class='metric-card'>
            <div style='font-size:0.9rem; color:#6b7280; margin-bottom:0.5rem;'>Total Skills</div>
            <div class='score-big' style='color:#0891b2;'>{len(skills)}</div>
            <div style='font-size:0.85rem; color:#6b7280;'>Skills identified in resume</div>
        </div>
        """, unsafe_allow_html=True)

    st.markdown("<br>", unsafe_allow_html=True)

    # ── Progress Bar ──
    st.markdown("#### 📈 Resume Score Progress")
    score_col, _ = st.columns([3, 1])
    with score_col:
        st.progress(score / 100, text=f"Score: {score}/100 — {score_label(score)}")

    st.markdown("<br>", unsafe_allow_html=True)

    # ── Summary Panel ──
    st.markdown("#### 📝 Professional Summary")
    st.markdown(f"""
    <div class='info-box'>
        <p style='color:#374151; line-height:1.7; margin:0;'>{analysis.get('summary', 'No summary available.')}</p>
    </div>
    """, unsafe_allow_html=True)

    # ── Education & Experience ──
    col_edu, col_exp = st.columns(2)
    with col_edu:
        st.markdown("#### 🎓 Education")
        st.markdown(f"""
        <div class='info-box'>
            <p style='color:#374151; line-height:1.6; margin:0;'>{analysis.get('education', 'Not specified.')}</p>
        </div>
        """, unsafe_allow_html=True)

    with col_exp:
        st.markdown("#### 💼 Experience")
        st.markdown(f"""
        <div class='info-box'>
            <p style='color:#374151; line-height:1.6; margin:0;'>{analysis.get('experience', 'Not specified.')}</p>
        </div>
        """, unsafe_allow_html=True)

    st.markdown("<br>", unsafe_allow_html=True)

    # ── Skills ──
    st.markdown("#### 🛠️ Identified Skills")
    if skills:
        skills_html = "".join([f"<span class='tag'>{s}</span>" for s in skills])
        st.markdown(skills_html, unsafe_allow_html=True)
    else:
        st.info("No skills extracted.")

    st.markdown("<br>", unsafe_allow_html=True)

    # ── Charts Row ──
    st.markdown("#### 📊 Visual Analytics")
    chart_col1, chart_col2 = st.columns(2)

    with chart_col1:
        st.markdown("**Skills Distribution**")
        render_skills_bar_chart(skills)

    with chart_col2:
        st.markdown("**Resume Evaluation Breakdown**")
        render_evaluation_pie_chart(analysis)

    st.markdown("<br>", unsafe_allow_html=True)

    # ── Strengths, Weaknesses, Missing Skills ──
    ins_col1, ins_col2, ins_col3 = st.columns(3)

    with ins_col1:
        st.markdown("#### ✅ Strengths")
        strengths = analysis.get("strengths", [])
        if strengths:
            for s in strengths:
                st.markdown(f"<div class='strength-item'>✓ {s}</div>", unsafe_allow_html=True)
        else:
            st.info("No strengths listed.")

    with ins_col2:
        st.markdown("#### ⚠️ Weaknesses")
        weaknesses = analysis.get("weaknesses", [])
        if weaknesses:
            for w in weaknesses:
                st.markdown(f"<div class='weakness-item'>⚠ {w}</div>", unsafe_allow_html=True)
        else:
            st.info("No weaknesses listed.")

    with ins_col3:
        st.markdown("#### 🔴 Missing Skills")
        missing = analysis.get("missing_skills", [])
        if missing:
            for m in missing:
                st.markdown(f"<div class='missing-item'>✗ {m}</div>", unsafe_allow_html=True)
        else:
            st.success("No critical skills missing!")

    st.markdown("<br>", unsafe_allow_html=True)

    # ── Suggestions ──
    st.markdown("#### 💡 Improvement Suggestions")
    suggestions = analysis.get("suggestions", [])
    if suggestions:
        for i, suggestion in enumerate(suggestions, 1):
            st.markdown(f"<div class='suggestion-item'><strong>{i}.</strong> {suggestion}</div>",
                        unsafe_allow_html=True)
    else:
        st.info("No suggestions available.")

    st.markdown("<br>", unsafe_allow_html=True)

    # ── Action Buttons ──
    btn_col1, btn_col2 = st.columns(2)
    with btn_col1:
        if st.button("📤 Analyze Another Resume", use_container_width=True):
            st.session_state.current_analysis = None
            st.rerun()
    with btn_col2:
        if st.button("🚪 Logout", use_container_width=True):
            api_post("/logout")
            st.session_state.logged_in = False
            st.session_state.user = None
            st.session_state.current_analysis = None
            st.session_state.session_cookies = None
            st.rerun()


# ─── History Panel ────────────────────────────────────────────────────────────

def show_history():
    st.markdown("#### 📁 Previous Analyses")
    result, status = api_get("/my-analyses")
    if not result.get("success"):
        st.warning("Could not load previous analyses.")
        return

    analyses = result.get("analyses", [])
    if not analyses:
        st.info("No previous analyses found. Upload a resume to get started.")
        return

    for a in analyses:
        with st.expander(f"📄 {a['filename']} — Score: {a['score']}/100 ({a['created_at'][:10]})"):
            st.markdown(f"**Candidate:** {a.get('candidate_name', 'Unknown')}")
            st.markdown(f"**Score:** {a.get('score', 0)}/100")
            st.markdown(f"**Summary:** {a.get('summary', 'N/A')}")
            if st.button(f"View Full Analysis", key=f"view_{a['id']}"):
                st.session_state.current_analysis = a
                st.rerun()


# ─── Main App ─────────────────────────────────────────────────────────────────

def main():
    if not st.session_state.logged_in:
        show_auth()
        return

    user = st.session_state.user
    st.sidebar.markdown(f"### 👤 {user['full_name']}")
    st.sidebar.markdown(f"📧 {user['email']}")
    st.sidebar.markdown("---")

    nav = st.sidebar.radio(
        "Navigation",
        ["🏠 Dashboard", "📤 Upload Resume", "📁 History"],
        label_visibility="collapsed"
    )

    if st.sidebar.button("🚪 Logout", use_container_width=True):
        api_post("/logout")
        st.session_state.logged_in = False
        st.session_state.user = None
        st.session_state.current_analysis = None
        st.session_state.session_cookies = None
        st.rerun()

    st.sidebar.markdown("---")
    st.sidebar.markdown("**AI Resume Analyzer**")
    st.sidebar.markdown("*Powered by OpenAI GPT*")

    if st.session_state.current_analysis:
        show_dashboard(st.session_state.current_analysis)
    elif "Upload" in nav:
        show_upload()
    elif "History" in nav:
        show_history()
    else:
        if st.session_state.current_analysis:
            show_dashboard(st.session_state.current_analysis)
        else:
            st.markdown(f"""
            <div style='text-align:center; padding: 3rem;'>
                <h1>Welcome, {user['full_name']}! 👋</h1>
                <p style='color:#6b7280; font-size:1.1rem;'>
                    Upload your resume to get an AI-powered analysis with detailed insights,
                    scoring, and personalized recommendations.
                </p>
            </div>
            """, unsafe_allow_html=True)

            st.markdown("---")
            feat_col1, feat_col2, feat_col3 = st.columns(3)
            with feat_col1:
                st.markdown("""
                <div class='metric-card'>
                    <div style='font-size:2rem;'>🤖</div>
                    <h4>AI-Powered Analysis</h4>
                    <p style='color:#6b7280;'>OpenAI GPT extracts and evaluates every aspect of your resume</p>
                </div>
                """, unsafe_allow_html=True)
            with feat_col2:
                st.markdown("""
                <div class='metric-card'>
                    <div style='font-size:2rem;'>📊</div>
                    <h4>Visual Insights</h4>
                    <p style='color:#6b7280;'>Interactive charts and progress bars for easy understanding</p>
                </div>
                """, unsafe_allow_html=True)
            with feat_col3:
                st.markdown("""
                <div class='metric-card'>
                    <div style='font-size:2rem;'>💡</div>
                    <h4>Actionable Tips</h4>
                    <p style='color:#6b7280;'>Personalized suggestions to improve your resume score</p>
                </div>
                """, unsafe_allow_html=True)

            st.markdown("<br>", unsafe_allow_html=True)
            if st.button("📤 Upload Resume Now", use_container_width=False, type="primary"):
                st.session_state["nav_override"] = "upload"
                st.rerun()


if __name__ == "__main__":
    main()
