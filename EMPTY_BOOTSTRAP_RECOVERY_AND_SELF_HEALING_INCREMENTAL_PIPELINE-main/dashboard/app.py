
import streamlit as st
import sys
import hashlib
import hmac
from pathlib import Path

# --------------------------------------------------
# PROJECT PATH
# --------------------------------------------------

PROJECT_ROOT = Path(__file__).resolve().parent.parent

if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))


# --------------------------------------------------
# DASHBOARD SERVICES
# --------------------------------------------------

from dashboard.services.pipeline_service import run_health_check

from dashboard.services.operation_service import (
    run_full_pipeline,
    run_failure_simulation,
    run_incremental,
    run_recovery
)

from dashboard.services.data_service import (
    get_source_records,
    get_source_record_count,
    search_source_records
)

from dashboard.services.checkpoint_service import (
    get_checkpoint_history,
    get_checkpoint_count
)

from dashboard.services.recovery_service import (
    get_recovery_logs,
    get_recovery_count
)

from dashboard.services.recovery_analytics_service import (
    get_recovery_analytics
)

from dashboard.services.testing_service import run_unit_tests

from dashboard.services.execution_service import (
    get_execution_history,
    get_execution_count
)

from dashboard.services.analytics_service import (
    get_performance_summary,
    get_daily_performance
)


# --------------------------------------------------
# PAGE CONFIGURATION
# --------------------------------------------------

st.set_page_config(
    page_title="Self-Healing Pipeline Dashboard",
    page_icon="⚡",
    layout="wide",
    initial_sidebar_state="expanded"
)


# --------------------------------------------------
# ADMIN AUTHENTICATION
# --------------------------------------------------

def verify_admin_credentials(username, password):
    """Verify a username/password against salted PBKDF2 hashes in Streamlit secrets."""
    try:
        admin_users = st.secrets["admin_users"]
    except Exception:
        return False, "Admin credentials are not configured. Run setup_admin_credentials.py first."

    for account in admin_users:
        if account.get("username", "").casefold() == username.strip().casefold():
            try:
                salt = bytes.fromhex(account["salt"])
                expected_hash = account["password_hash"]
                actual_hash = hashlib.pbkdf2_hmac(
                    "sha256",
                    password.encode("utf-8"),
                    salt,
                    310000
                ).hex()

                if hmac.compare_digest(actual_hash, expected_hash):
                    return True, None
            except (KeyError, ValueError, TypeError):
                return False, "Admin credential configuration is invalid."

    return False, "Invalid User ID or password."


if "authenticated" not in st.session_state:
    st.session_state.authenticated = False

if "admin_username" not in st.session_state:
    st.session_state.admin_username = ""

if not st.session_state.authenticated:

    st.markdown(
        """
        <style>
        .stApp,
        [data-testid="stAppViewContainer"],
        [data-testid="stMain"],
        [data-testid="stHeader"] {
            background:
                radial-gradient(circle at 12% 18%, rgba(45, 105, 190, .28), transparent 34%),
                radial-gradient(circle at 85% 82%, rgba(31, 190, 173, .16), transparent 32%),
                linear-gradient(135deg, #071426 0%, #0B1930 48%, #101D36 100%) !important;
        }
        [data-testid="stHeader"] { background: transparent !important; }
        [data-testid="stSidebar"] { display: none; }
        .block-container { max-width: 1120px; padding-top: 4rem; padding-bottom: 3rem; }
        .login-eyebrow {
            color: #7DD3FC; font-size: 12px; font-weight: 800;
            letter-spacing: 3px; text-transform: uppercase;
        }
        .login-title {
            color: #F8FAFC; font-size: clamp(34px, 5vw, 54px);
            line-height: 1.08; font-weight: 800; letter-spacing: -1.8px;
            margin: 18px 0 16px 0;
        }
        .login-copy { color: #B7C6DA; font-size: 16px; line-height: 1.8; max-width: 510px; }
        .login-feature {
            color: #D8E6F7; font-size: 14px; padding: 10px 0;
            border-bottom: 1px solid rgba(148, 163, 184, .16);
        }
        [data-testid="stVerticalBlockBorderWrapper"] {
            background: rgba(255,255,255,.97); border: 1px solid rgba(255,255,255,.45);
            border-radius: 22px; padding: 20px 24px 14px 24px;
            box-shadow: 0 24px 80px rgba(0,0,0,.28);
        }
        [data-testid="stForm"] {
            background: transparent; border: 0; padding: 0;
        }
        [data-testid="stTextInput"] label { color: #23344D !important; font-weight: 650; }
        [data-testid="stTextInput"] input {
            background: #F7FAFE !important; color: #15243A !important;
            border: 1px solid #D8E1ED !important; border-radius: 10px !important;
            min-height: 46px;
        }
        [data-testid="stTextInput"] input::placeholder { color: #8291A5 !important; }
        [data-testid="stFormSubmitButton"] button {
            width: 100%; min-height: 46px; border: 0 !important;
            border-radius: 10px !important; color: white !important;
            background: linear-gradient(90deg, #2563EB, #0F9F9A) !important;
            font-weight: 750 !important;
        }
        [data-testid="stFormSubmitButton"] button p { color: white !important; }
        .login-footnote { color: #8291A5; font-size: 12px; text-align: center; margin-top: 12px; }
        </style>
        """,
        unsafe_allow_html=True
    )

    st.write("")
    left, right = st.columns([1.15, 0.85], gap="large")

    with left:
        st.markdown(
            """
            <div style="padding: 34px 12px 20px 0;">
                <div class="login-eyebrow">DATA ENGINEERING · OPERATIONS</div>
                <div class="login-title">Self-Healing<br>Pipeline Platform</div>
                <div class="login-copy">
                    A unified workspace to monitor pipeline health, manage incremental
                    processing, inspect checkpoints and recover from failures.
                </div>
                <div style="height:26px"></div>
                <div class="login-feature">◈ &nbsp; Real-time pipeline health monitoring</div>
                <div class="login-feature">↻ &nbsp; Incremental processing and recovery controls</div>
                <div class="login-feature">▥ &nbsp; Execution history and performance analytics</div>
                <div class="login-feature">⌁ &nbsp; Checkpoint-aware recovery visibility</div>
                <div style="margin-top:28px;color:#8297B4;font-size:12px;letter-spacing:1px;">
                    INTERNAL ADMIN CONSOLE &nbsp; · &nbsp; AUTHORIZED ACCESS ONLY
                </div>
            </div>
            """,
            unsafe_allow_html=True
        )

    with right:
        st.write("")
        st.write("")
        with st.container(border=True):
            st.markdown(
                """
                <div style="color:#2563EB;font-size:12px;font-weight:800;letter-spacing:2px;">
                    SECURE SIGN IN
                </div>
                <h2 style="color:#14243A;margin:8px 0 4px 0;">Welcome back</h2>
                <p style="color:#718096;font-size:14px;margin-top:0;">
                    Sign in with your authorized admin credentials.
                </p>
                """,
                unsafe_allow_html=True
            )

            with st.form("admin_login_form", clear_on_submit=False):
                login_username = st.text_input("User ID", placeholder="Enter your User ID")
                login_password = st.text_input(
                    "Password",
                    type="password",
                    placeholder="Enter your password"
                )
                login_submitted = st.form_submit_button("Sign in to dashboard")

            if login_submitted:
                if not login_username.strip() or not login_password:
                    st.error("Enter both User ID and password.")
                else:
                    valid, message = verify_admin_credentials(login_username, login_password)
                    if valid:
                        st.session_state.authenticated = True
                        st.session_state.admin_username = login_username.strip()
                        st.session_state.selected_page = "Overview"
                        st.rerun()
                    else:
                        st.error(message)

            st.markdown(
                '<div class="login-footnote">Protected workspace · Admin access only</div>',
                unsafe_allow_html=True
            )

    st.stop()



# --------------------------------------------------
# SESSION STATE
# --------------------------------------------------

if "dark_mode" not in st.session_state:
    st.session_state.dark_mode = True

if "selected_page" not in st.session_state:
    st.session_state.selected_page = "Overview"

if "health_result" not in st.session_state:
    st.session_state.health_result = None

if "operation_result" not in st.session_state:
    st.session_state.operation_result = None

if "explorer_records" not in st.session_state:
    st.session_state.explorer_records = None

if "explorer_search" not in st.session_state:
    st.session_state.explorer_search = ""

if "checkpoint_records" not in st.session_state:
    st.session_state.checkpoint_records = None

if "recovery_records" not in st.session_state:
    st.session_state.recovery_records = None

if "test_result" not in st.session_state:
    st.session_state.test_result = None


# --------------------------------------------------
# THEME
# --------------------------------------------------

if st.session_state.dark_mode:

    background = "#0E1117"
    card = "#1B2332"
    text = "#F1F5F9"
    muted = "#A0AEC0"
    border = "#303B4D"

else:

    background = "#F5F7FB"
    card = "#FFFFFF"
    text = "#172033"
    muted = "#64748B"
    border = "#E2E8F0"


st.markdown(
    f"""
    <style>
    /* Overall surfaces */
    .stApp,
    [data-testid="stAppViewContainer"],
    [data-testid="stMain"],
    [data-testid="stHeader"] {{
        background: {background} !important;
        color: {text} !important;
    }}

    [data-testid="stSidebar"],
    [data-testid="stSidebar"] > div:first-child {{
        background: {card} !important;
    }}

    /* Text */
    .stApp h1, .stApp h2, .stApp h3, .stApp h4,
    .stApp h5, .stApp h6, .stApp p, .stApp li,
    .stApp label, .stApp [data-testid="stMarkdownContainer"],
    [data-testid="stSidebar"] h1, [data-testid="stSidebar"] h2,
    [data-testid="stSidebar"] h3, [data-testid="stSidebar"] h4,
    [data-testid="stSidebar"] p, [data-testid="stSidebar"] label {{
        color: {text} !important;
    }}

    .stApp [data-testid="stCaptionContainer"],
    [data-testid="stSidebar"] [data-testid="stCaptionContainer"] {{
        color: {muted} !important;
    }}

    .main-title {{
        font-size: 30px;
        font-weight: 750;
        color: {text} !important;
    }}

    .subtitle, .metric-label {{
        color: {muted} !important;
    }}

    .metric-card {{
        background: {card};
        border: 1px solid {border};
        padding: 20px;
        border-radius: 12px;
        min-height: 110px;
    }}

    .metric-value {{
        color: {text} !important;
        font-size: 27px;
        font-weight: 700;
        margin-top: 8px;
    }}

    /* Metrics */
    [data-testid="stMetricLabel"],
    [data-testid="stMetricValue"],
    [data-testid="stMetricDelta"] {{
        color: {text} !important;
    }}

    /* Buttons */
    .stApp [data-testid="stButton"] button,
    .stApp [data-testid="stDownloadButton"] button {{
        background: {card} !important;
        color: {text} !important;
        border: 1px solid {border} !important;
    }}

    .stApp [data-testid="stButton"] button *,
    .stApp [data-testid="stDownloadButton"] button * {{
        color: {text} !important;
    }}

    /* Inputs and selection controls */
    .stApp input, .stApp textarea,
    .stApp [data-baseweb="select"] > div,
    .stApp [data-baseweb="input"] > div {{
        background: {card} !important;
        color: {text} !important;
        border-color: {border} !important;
    }}

    .stApp input::placeholder,
    .stApp textarea::placeholder {{
        color: {muted} !important;
    }}

    .stApp [data-baseweb="select"] *,
    .stApp [data-testid="stRadio"] label,
    .stApp [data-testid="stCheckbox"] label,
    .stApp [data-testid="stToggle"] label {{
        color: {text} !important;
    }}

    /* Expanders, tabs and tables */
    .stApp [data-testid="stExpander"],
    .stApp [data-testid="stExpander"] details,
    .stApp [data-testid="stTabs"] button {{
        color: {text} !important;
        border-color: {border} !important;
    }}

    [data-testid="stDataFrame"],
    [data-testid="stTable"] {{
        color: {text} !important;
    }}

    /* Status messages: choose readable colors in either theme */
    .stApp [data-testid="stAlert"] {{
        background: {"#123B2D" if st.session_state.dark_mode else "#E5F5EC"} !important;
        border: 1px solid {"#246B4A" if st.session_state.dark_mode else "#9AD3B2"} !important;
        border-radius: 10px !important;
        box-sizing: border-box !important;
        margin-top: 12px !important;
        margin-bottom: 16px !important;
        padding: 10px 14px !important;
        min-height: 42px !important;
        overflow: visible !important;
    }}

    .stApp [data-testid="stAlert"] *,
    .stApp [data-testid="stAlert"] p {{
        color: {"#D7FBE8" if st.session_state.dark_mode else "#14532D"} !important;
    }}


    /* Dashboard polish */
    .block-container {{
        padding-top: 1.8rem;
        padding-bottom: 2.5rem;
        max-width: 1500px;
    }}

    [data-testid="stSidebar"] {{
        border-right: 1px solid {border};
    }}

    [data-testid="stSidebar"] [data-testid="stRadio"] > div {{
        gap: 5px;
    }}

    [data-testid="stSidebar"] [data-testid="stRadio"] label {{
        padding: 7px 9px;
        border-radius: 9px;
        transition: background .18s ease;
    }}

    [data-testid="stSidebar"] [data-testid="stRadio"] label:hover {{
        background: {"#26364D" if st.session_state.dark_mode else "#E8F0FA"};
    }}

    [data-testid="stMetric"] {{
        background: {card};
        border: 1px solid {border};
        border-radius: 13px;
        padding: 14px 16px;
    }}

    [data-testid="stExpander"] {{
        border-radius: 11px;
    }}

    .stButton button {{
        border-radius: 10px;
        font-weight: 650;
        min-height: 40px;
    }}

    /* Links */
    .stApp a {{
        color: {"#7CB7FF" if st.session_state.dark_mode else "#1558A6"} !important;
    }}

    /* Premium interface layer */
    .block-container {{
        max-width: 1580px;
        padding-left: clamp(1.2rem, 3vw, 3rem);
        padding-right: clamp(1.2rem, 3vw, 3rem);
        padding-top: 2.1rem;
    }}
    [data-testid="stSidebar"] {{
        box-shadow: 8px 0 30px rgba(0,0,0,.08);
        border-right: 1px solid {border};
    }}
    [data-testid="stSidebar"] [data-testid="stRadio"] label {{
        padding: 10px 12px;
        margin: 2px 0;
        border: 1px solid transparent;
        border-radius: 11px;
        transition: all .18s ease;
    }}
    [data-testid="stSidebar"] [data-testid="stRadio"] label:hover {{
        transform: translateX(3px);
        border-color: {border};
    }}
    [data-testid="stMetric"] {{
        background: linear-gradient(145deg, {card}, {background});
        border: 1px solid {border};
        border-radius: 16px;
        padding: 17px 18px;
        box-shadow: 0 8px 24px rgba(0,0,0,.06);
        transition: transform .18s ease, box-shadow .18s ease;
    }}
    [data-testid="stMetric"]:hover {{
        transform: translateY(-3px);
        box-shadow: 0 13px 28px rgba(0,0,0,.11);
    }}
    .metric-card {{
        background: linear-gradient(145deg, {card}, {background});
        border: 1px solid {border};
        padding: 21px;
        border-radius: 17px;
        min-height: 118px;
        box-shadow: 0 8px 24px rgba(0,0,0,.06);
        transition: transform .2s ease, border-color .2s ease;
    }}
    .metric-card:hover {{ transform: translateY(-4px); border-color: #38BDF8; }}
    .metric-label {{ font-size: 11px; font-weight: 750; letter-spacing: 1.1px; text-transform: uppercase; }}
    .metric-value {{ font-size: clamp(23px, 2vw, 31px); font-weight: 800; letter-spacing: -.7px; }}
    .stApp [data-testid="stButton"] button,
    .stApp [data-testid="stDownloadButton"] button {{
        border-radius: 11px;
        min-height: 43px;
        font-weight: 650;
        transition: transform .16s ease, box-shadow .16s ease;
    }}
    .stApp [data-testid="stButton"] button:hover {{
        transform: translateY(-2px);
        box-shadow: 0 7px 18px rgba(14,165,233,.14);
        border-color: #38BDF8 !important;
    }}
    .stApp [data-testid="stTabs"] button {{ font-weight: 650; }}
    .stApp [data-testid="stExpander"] {{ border-radius: 13px; overflow: hidden; }}
    .stApp [data-testid="stDataFrame"] {{ border: 1px solid {border}; border-radius: 13px; overflow: hidden; }}
    .workspace-hero {{
        position: relative; overflow: hidden;
        padding: 27px 30px; border-radius: 20px; margin: 2px 0 22px 0;
        background: radial-gradient(circle at 88% 12%, rgba(45,212,191,.30), transparent 27%),
                    radial-gradient(circle at 8% 110%, rgba(59,130,246,.32), transparent 34%),
                    linear-gradient(118deg,#0B1930 0%,#123B59 55%,#087E83 100%);
        border: 1px solid rgba(125,211,252,.22);
        box-shadow: 0 15px 38px rgba(2,8,23,.18);
    }}
    .workspace-kicker {{ color:#8DE3F5; font-size:10px; font-weight:850; letter-spacing:2.1px; }}
    .workspace-title {{ color:#FFFFFF; font-size:clamp(27px,3vw,37px); line-height:1.12; font-weight:850; letter-spacing:-1.1px; margin-top:9px; }}
    .workspace-copy {{ color:#D4E8F4; font-size:14px; margin-top:9px; max-width:680px; line-height:1.65; }}
    .hero-chip {{ display:inline-block; margin-top:17px; padding:7px 11px; border-radius:999px; color:#E6FFFB; background:rgba(255,255,255,.10); border:1px solid rgba(255,255,255,.22); font-size:10px; font-weight:750; letter-spacing:1px; }}
    .section-heading {{ font-size:19px; font-weight:800; letter-spacing:-.35px; margin: 4px 0 3px 0; }}
    .section-note {{ color:{muted}; font-size:12px; margin-bottom:13px; }}
    .stApp hr {{ border-color:{border}; }}
    @media (max-width: 800px) {{ .workspace-hero {{ padding:22px; }} }}
    </style>
    """,
    unsafe_allow_html=True
)


# --------------------------------------------------
# SIDEBAR
# --------------------------------------------------

with st.sidebar:

    st.markdown(
        """
        <div style="padding:8px 2px 14px 2px;">
            <div style="font-size:12px;font-weight:800;letter-spacing:2px;color:#60A5FA;">
                PIPELINE CONTROL
            </div>
            <div style="font-size:21px;font-weight:800;margin-top:8px;">
                Operations Hub
            </div>
            <div style="font-size:12px;opacity:.72;margin-top:4px;">
                Self-Healing Data Engineering
            </div>
        </div>
        """,
        unsafe_allow_html=True
    )

    st.markdown(
        f"""
        <div style="padding:11px 12px;border:1px solid {border};
                    border-radius:12px;margin:4px 0 16px 0;
                    background:{background};">
            <div style="font-size:10px;letter-spacing:1.5px;color:{muted};font-weight:800;">
                SIGNED IN AS
            </div>
            <div style="font-size:14px;font-weight:750;color:{text};margin-top:4px;">
                {st.session_state.admin_username}
            </div>
            <div style="font-size:11px;color:#10B981;margin-top:3px;">
                ● ADMIN ACCESS
            </div>
        </div>
        """,
        unsafe_allow_html=True
    )

    if st.button("↪  Sign out", use_container_width=True):
        st.session_state.authenticated = False
        st.session_state.admin_username = ""
        st.session_state.selected_page = "Overview"
        st.rerun()

    st.divider()

    st.toggle(
        "🌙 Dark Mode",
        key="dark_mode"
    )

    st.markdown(
        f'<div style="font-size:10px;letter-spacing:1.5px;font-weight:800;'
        f'color:{muted};margin:14px 0 7px 0;">WORKSPACE NAVIGATION</div>',
        unsafe_allow_html=True
    )

    pages = [
        "Overview",
        "Bootstrap Recovery",
        "Pipeline Operations",
        "Health Monitoring",
        "Failure Simulation",
        "Data Explorer",
        "Checkpoint History",
        "Recovery Logs",
        "Recovery Analytics",
        "Testing Center",
        "Execution History",
        "Performance Analytics"
    ]

    page_icons = {
        "Overview": "⌂  Overview",
        "Bootstrap Recovery": "↻  Bootstrap Recovery",
        "Pipeline Operations": "▶  Pipeline Operations",
        "Health Monitoring": "◉  Health Monitoring",
        "Failure Simulation": "⚠  Failure Simulation",
        "Data Explorer": "▤  Data Explorer",
        "Checkpoint History": "◷  Checkpoint History",
        "Recovery Logs": "↻  Recovery Logs",
        "Recovery Analytics": "▥  Recovery Analytics",
        "Testing Center": "✓  Testing Center",
        "Execution History": "☷  Execution History",
        "Performance Analytics": "▧  Performance Analytics"
    }

    st.radio(
        "NAVIGATION",
        pages,
        key="selected_page",
        format_func=lambda page: page_icons.get(page, page),
        label_visibility="collapsed"
    )

    st.divider()

    st.markdown(
        f'<div style="font-size:10px;color:{muted};line-height:1.7;">'
        'INTERNAL DATA PLATFORM<br>Authorized administrator session</div>',
        unsafe_allow_html=True
    )


# Run health check automatically when dashboard starts
if st.session_state.health_result is None:
    st.session_state.health_result = run_health_check()

if st.session_state.health_result:

    result = st.session_state.health_result

    if result["success"]:

        health = result["result"]
        pipeline_state = health.get("pipeline_state", "UNKNOWN")

        if pipeline_state == "HEALTHY":
            st.success("● HEALTHY")

        elif pipeline_state == "NEW_DATA_AVAILABLE":
            st.warning("● NEW DATA AVAILABLE")

        elif pipeline_state == "EMPTY_BOOTSTRAP":
            st.info("● EMPTY BOOTSTRAP — WAITING FOR SOURCE DATA")

        else:
            st.error(f"● {pipeline_state}")

    else:
        st.error("● HEALTH CHECK FAILED")


# --------------------------------------------------
# HEADER
# --------------------------------------------------

st.markdown(
    f"""
    <div style="
        padding:22px 26px;
        border-radius:18px;
        margin:2px 0 22px 0;
        background:linear-gradient(115deg, #102746 0%, #174A68 58%, #087E83 100%);
        border:1px solid rgba(125,211,252,.18);
        box-shadow:0 12px 34px rgba(0,0,0,.12);
    ">
        <div style="display:flex;justify-content:space-between;align-items:center;gap:18px;flex-wrap:wrap;">
            <div>
                <div style="font-size:10px;font-weight:800;letter-spacing:2px;color:#93DDF4;">
                    INTERNAL DATA OPERATIONS PLATFORM
                </div>
                <div style="font-size:27px;font-weight:800;color:#FFFFFF;margin-top:7px;">
                    Self-Healing Pipeline
                </div>
                <div style="font-size:13px;color:#D3E7F3;margin-top:5px;">
                    Monitor, manage and recover your incremental data workflows.
                </div>
            </div>
            <div style="
                padding:9px 13px;border-radius:999px;
                border:1px solid rgba(255,255,255,.24);
                background:rgba(255,255,255,.10);
                color:#E6F7FF;font-size:11px;font-weight:750;letter-spacing:1px;">
                ● ADMIN WORKSPACE
            </div>
        </div>
    </div>
    """,
    unsafe_allow_html=True
)


# --------------------------------------------------
# HEALTH CHECK FUNCTION
# --------------------------------------------------

def display_health_check():

    with st.spinner("Checking actual pipeline health..."):

        result = run_health_check()

    st.session_state.health_result = result

    return result


# --------------------------------------------------
# PIPELINE OPERATION FUNCTION
# --------------------------------------------------

def display_operation(operation_function):

    with st.spinner("Pipeline operation in progress..."):

        result = operation_function()

    st.session_state.operation_result = result

    return result


def show_operation_result():

    result = st.session_state.operation_result

    if not result:
        return

    st.divider()

    st.subheader("Execution Result")

    if result.get("busy"):

        st.warning(result["error"])

    elif result["success"]:

        st.success("Operation executed successfully.")

        st.write("Operation:", result["operation"])
        st.write("Result:", result["result"])

    else:

        st.error("Operation failed.")

        st.write("Error:", result["error"])

    with st.expander("View Detailed Execution Logs", expanded=True):

        st.code(
            result["logs"] or "No execution logs available."
        )


# --------------------------------------------------
# OVERVIEW PAGE
# --------------------------------------------------

if st.session_state.selected_page == "Overview":

    st.markdown(
        f"""
        <div class="workspace-hero">
            <div class="workspace-kicker">CONTROL CENTER &nbsp; / &nbsp; OVERVIEW</div>
            <div class="workspace-title">Welcome to your<br>Pipeline Operations Hub</div>
            <div class="workspace-copy">
                Your command center for incremental data processing, system health,
                checkpoint integrity and self-healing recovery.
            </div>
            <div class="hero-chip">● ADMIN SESSION ACTIVE &nbsp; · &nbsp; {st.session_state.admin_username}</div>
        </div>
        """,
        unsafe_allow_html=True
    )

    st.markdown('<div class="section-heading">Workspace at a glance</div>', unsafe_allow_html=True)
    st.markdown('<div class="section-note">Live operational indicators from your MySQL source and checkpoint state.</div>', unsafe_allow_html=True)

    quick1, quick2, quick3, quick4 = st.columns(4)
    with quick1:
        if st.button("⚙  Pipeline Operations", use_container_width=True):
            st.session_state.selected_page = "Pipeline Operations"
            st.rerun()
    with quick2:
        if st.button("◉  Health Monitoring", use_container_width=True):
            st.session_state.selected_page = "Health Monitoring"
            st.rerun()
    with quick3:
        if st.button("▤  Explore Data", use_container_width=True):
            st.session_state.selected_page = "Data Explorer"
            st.rerun()
    with quick4:
        if st.button("▥  Analytics", use_container_width=True):
            st.session_state.selected_page = "Performance Analytics"
            st.rerun()

    if st.button(
        "↻  Refresh live pipeline status",
        use_container_width=True,
        type="primary"
    ):

        display_health_check()

    result = st.session_state.health_result

    if result and result["success"]:

        health = result["result"]

        col1, col2, col3, col4 = st.columns(4)

        metrics = [
            (col1, "MySQL Source Records", health["source_records"]),
            (col2, "Latest Source ID", health["latest_source_id"]),
            (col3, "Latest Checkpoint", health["last_record_id"]),
            (col4, "Pipeline Status", health["pipeline_state"])
        ]

        for column, label, value in metrics:

            with column:

                st.markdown(
                    f"""
                    <div class="metric-card">
                        <div class="metric-label">{label}</div>
                        <div class="metric-value">{value}</div>
                    </div>
                    """,
                    unsafe_allow_html=True
                )

        st.write("")

        left, right = st.columns(2)

        with left:

            st.markdown('<div class="section-heading">Checkpoint Information</div>', unsafe_allow_html=True)
            st.markdown('<div class="section-note">Current recovery watermark and validation state.</div>', unsafe_allow_html=True)

            st.write("Checkpoint ID:", health["checkpoint_id"])
            st.write("Last Processed ID:", health["last_record_id"])
            st.write("Checkpoint Status:", health["checkpoint_status"])

        with right:

            st.markdown('<div class="section-heading">Pipeline Health</div>', unsafe_allow_html=True)
            st.markdown('<div class="section-note">Overall readiness of the incremental workflow.</div>', unsafe_allow_html=True)

            state = health["pipeline_state"]

            if state == "HEALTHY":

                st.success("Pipeline is healthy.")

            elif state == "NEW_DATA_AVAILABLE":

                st.warning("New records are waiting to be processed.")

            elif state == "EMPTY_BOOTSTRAP":

                st.info("Source database is empty.")

            else:

                st.error(f"Pipeline state: {state}")

        st.divider()

        st.subheader("Latest Pipeline Execution")

        try:
            latest_executions = get_execution_history(1)

            if latest_executions:
                latest_execution = latest_executions[0]

                execution_col1, execution_col2, execution_col3, execution_col4 = st.columns(4)

                execution_col1.metric(
                    "Operation",
                    latest_execution["operation_name"]
                )

                execution_col2.metric(
                    "Execution Status",
                    latest_execution["execution_status"]
                )

                execution_col3.metric(
                    "Records Processed",
                    latest_execution["records_processed"]
                )

                execution_col4.metric(
                    "Duration",
                    f'{float(latest_execution["duration_seconds"] or 0):.3f} sec'
                )

                st.caption(
                    f'Last execution started: {latest_execution["start_time"]}'
                )

            else:
                st.info(
                    "No pipeline executions have been recorded yet. "
                    "Run an operation from Pipeline Operations to populate this summary."
                )

        except Exception as error:
            st.warning(f"Unable to load the latest execution summary: {error}")

        st.divider()
        st.subheader("Pipeline Activity Summary")

        try:
            activity = get_performance_summary()

            activity_col1, activity_col2, activity_col3, activity_col4 = st.columns(4)

            activity_col1.metric(
                "Total Executions",
                int(activity["total_executions"] or 0)
            )

            activity_col2.metric(
                "Successful",
                int(activity["successful"] or 0)
            )

            activity_col3.metric(
                "Failed",
                int(activity["failed"] or 0)
            )

            activity_col4.metric(
                "Total Records Processed",
                int(activity["total_records"] or 0)
            )

            st.caption(
                "Summary is calculated from all entries in the existing execution history, "
                "including test executions."
            )

            st.divider()
            st.subheader("Pipeline Activity Trend")

            daily_records = get_daily_performance()

            if daily_records:
                import pandas as pd

                daily_data = [
                    {
                        "Execution Date": str(row["execution_date"]),
                        "Successful": int(row["successful"] or 0),
                        "Failed": int(row["failed"] or 0),
                        "Records Processed": int(row["records_processed"] or 0)
                    }
                    for row in daily_records
                ]

                daily_df = pd.DataFrame(daily_data).set_index("Execution Date")

                st.markdown("**Daily execution outcomes**")
                st.line_chart(daily_df[["Successful", "Failed"]])

                st.markdown("**Daily records processed**")
                st.bar_chart(daily_df[["Records Processed"]])

                if len(daily_data) == 1:
                    st.caption(
                        "Only one execution date is currently recorded. "
                        "The trend will become more informative as executions accumulate."
                    )

            else:
                st.info(
                    "No daily activity is available yet. Run pipeline operations "
                    "to populate the activity trend."
                )

        except Exception as error:
            st.warning(f"Unable to load the pipeline activity summary or trend: {error}")

        with st.expander("View Detailed Health Logs"):

            st.code(result["logs"] or "No logs available.")

    elif result:

        st.error(result["error"])

        with st.expander("View error logs"):

            st.code(result["logs"] or "No logs available.")

    else:

        st.info(
            "Click Refresh Pipeline Health to retrieve live database information."
        )


# --------------------------------------------------
# EMPTY BOOTSTRAP RECOVERY PAGE
# --------------------------------------------------

elif st.session_state.selected_page == "Bootstrap Recovery":

    st.markdown(
        """
        <div class="workspace-hero">
            <div class="workspace-kicker">PIPELINE LIFECYCLE / INITIALIZATION</div>
            <div class="workspace-title">Empty Bootstrap Recovery</div>
            <div class="workspace-copy">
                Detect an empty source, show why initialization is waiting,
                and monitor the initial bootstrap and checkpoint state.
            </div>
            <div class="hero-chip">SOURCE DETECTION · BOOTSTRAP READINESS · CHECKPOINT</div>
        </div>
        """,
        unsafe_allow_html=True
    )

    st.write(
        "This page reads the current pipeline health state. It does not insert "
        "source data or automatically launch bootstrap."
    )

    refresh_col, note_col = st.columns([1, 2])

    with refresh_col:
        if st.button(
            "↻ Refresh Bootstrap Status",
            type="primary",
            use_container_width=True
        ):
            display_health_check()

    with note_col:
        st.caption(
            "Refresh after source records are added or after an initial bootstrap run."
        )

    result = st.session_state.health_result

    if result and result.get("success"):

        health = result.get("result", {})

        source_count = int(health.get("source_records") or 0)
        latest_source_id = int(health.get("latest_source_id") or 0)
        checkpoint_id = health.get("checkpoint_id")
        last_record_id = int(health.get("last_record_id") or 0)
        checkpoint_status = health.get("checkpoint_status") or "UNKNOWN"
        pipeline_state = health.get("pipeline_state") or "UNKNOWN"

        st.divider()
        st.markdown("### Live Bootstrap Indicators")

        metric1, metric2, metric3, metric4 = st.columns(4)
        metric1.metric("Source Records", source_count)
        metric2.metric("Latest Source ID", latest_source_id)
        metric3.metric(
            "Checkpoint ID",
            checkpoint_id if checkpoint_id is not None else "Not created"
        )
        metric4.metric("Last Processed ID", last_record_id)

        st.divider()
        st.markdown("### Current Bootstrap State")

        if pipeline_state == "EMPTY_BOOTSTRAP" or source_count == 0:

            st.warning("EMPTY BOOTSTRAP DETECTED")

            st.info(
                "The source database currently contains no records. "
                "Initial bootstrap is waiting for source data."
            )

            state_col1, state_col2 = st.columns(2)
            state_col1.metric("Bootstrap Status", "WAITING")
            state_col2.metric("Checkpoint Status", checkpoint_status)

            st.markdown("**Actions confirmed by the current health check**")
            st.markdown(
                "- Source table was checked.\n"
                "- No source records are currently available.\n"
                "- Initial data loading cannot proceed with an empty source."
            )

            st.caption(
                "The current implementation reports EMPTY_BOOTSTRAP. "
                "It does not continuously poll for new records."
            )

        elif checkpoint_id is None or last_record_id == 0:

            st.warning("SOURCE DATA AVAILABLE — INITIAL BOOTSTRAP REQUIRED")

            st.write(f"Available source records: **{source_count}**")
            st.write(f"Latest source record ID: **{latest_source_id}**")

            st.info(
                "Records exist, but this health response does not show an "
                "initialized checkpoint. Run the project's bootstrap operation "
                "through its supported backend workflow."
            )

        elif checkpoint_status == "VALID":

            st.success("INITIAL BOOTSTRAP IS ALREADY INITIALIZED")

            state_col1, state_col2 = st.columns(2)
            state_col1.metric("Checkpoint Status", checkpoint_status)
            state_col2.metric("Pipeline State", pipeline_state)

            st.markdown(
                "- Source records are present.\n"
                "- A checkpoint exists and is marked VALID.\n"
                "- The pipeline has an initialized processing watermark."
            )

        else:

            st.error("BOOTSTRAP / CHECKPOINT REQUIRES ATTENTION")
            st.write("Pipeline state:", pipeline_state)
            st.write("Checkpoint status:", checkpoint_status)

        st.divider()
        st.markdown("### Bootstrap Lifecycle")

        lifecycle = [
            ("1. Inspect source", "Read the source table and count available records."),
            ("2. Detect empty source", "If the source count is zero, report EMPTY_BOOTSTRAP."),
            ("3. Wait for source data", "Do not attempt initial loading while the source is empty."),
            ("4. Load initial records", "When data is available, run the initial bootstrap workflow."),
            ("5. Verify Delta records", "Confirm that the incoming records are present in Delta Lake."),
            ("6. Create checkpoint", "Persist the initial processing watermark.")
        ]

        for title, description in lifecycle:
            with st.container(border=True):
                st.markdown(f"**{title}**")
                st.caption(description)

        with st.expander("View complete health response"):
            st.json(health)

        with st.expander("View health-check logs"):
            st.code(result.get("logs") or "No health-check logs available.")

    elif result:

        st.error(result.get("error", "Bootstrap health check failed."))

        with st.expander("View diagnostic logs"):
            st.code(result.get("logs") or "No logs available.")

    else:

        st.info(
            "Run Refresh Bootstrap Status to retrieve the current source "
            "and checkpoint information."
        )


# --------------------------------------------------
# PIPELINE OPERATIONS PAGE
# --------------------------------------------------

elif st.session_state.selected_page == "Pipeline Operations":

    st.subheader("Pipeline Operations")

    st.write(
        "Execute and manage the self-healing incremental data pipeline."
    )

    st.warning(
        "Only one pipeline operation can run at a time. "
        "Wait for the current operation to finish before starting another."
    )

    st.divider()

    st.markdown("### Available Operations")

    col1, col2 = st.columns(2)

    with col1:

        if st.button(
            "▶ Run Full Pipeline",
            use_container_width=True
        ):

            display_operation(run_full_pipeline)

        if st.button(
            "⚙ Run Incremental Processing",
            use_container_width=True
        ):

            display_operation(run_incremental)

    with col2:

        if st.button(
            "🔄 Run Manual Recovery",
            use_container_width=True
        ):

            display_operation(run_recovery)

        st.info(
            "Initial Bootstrap is disabled because your database "
            "already has a valid checkpoint and initialized Delta data."
        )

    show_operation_result()


# --------------------------------------------------
# HEALTH MONITORING PAGE
# --------------------------------------------------

elif st.session_state.selected_page == "Health Monitoring":

    st.subheader("Live Pipeline Health Monitoring")

    st.write(
        "Monitor source database connectivity, incoming data, checkpoint validity "
        "and the overall state of the incremental pipeline."
    )

    if st.button(
        "🔍 Run Health Check",
        use_container_width=True
    ):
        display_health_check()

    result = st.session_state.health_result

    if result:

        if result["success"]:

            health = result["result"]
            pipeline_state = health.get("pipeline_state", "UNKNOWN")
            checkpoint_status = health.get("checkpoint_status", "UNKNOWN")

            st.divider()
            st.subheader("System Status")

            status_col1, status_col2, status_col3 = st.columns(3)

            with status_col1:
                st.metric("MySQL Connection", "CONNECTED")
                st.success("Health check retrieved live database information.")

            with status_col2:
                st.metric("Checkpoint", checkpoint_status)
                if checkpoint_status == "VALID":
                    st.success("Checkpoint is valid.")
                else:
                    st.warning(f"Checkpoint status: {checkpoint_status}")

            with status_col3:
                st.metric("Pipeline State", pipeline_state)
                if pipeline_state == "HEALTHY":
                    st.success("Pipeline is healthy.")
                elif pipeline_state == "NEW_DATA_AVAILABLE":
                    st.warning("New source records are waiting to be processed.")
                else:
                    st.warning(f"Pipeline requires attention: {pipeline_state}")

            st.divider()
            st.subheader("Source Database")

            source_col1, source_col2 = st.columns(2)
            source_col1.metric(
                "Total Source Records",
                health.get("source_records", 0)
            )
            source_col2.metric(
                "Latest Source Record ID",
                health.get("latest_source_id", 0)
            )

            st.divider()
            st.subheader("Checkpoint Information")

            checkpoint_col1, checkpoint_col2 = st.columns(2)
            checkpoint_col1.metric(
                "Checkpoint ID",
                health.get("checkpoint_id", 0)
            )
            checkpoint_col2.metric(
                "Last Processed Record ID",
                health.get("last_record_id", 0)
            )

            if pipeline_state == "HEALTHY" and checkpoint_status == "VALID":
                st.success(
                    "All reported health indicators are normal. "
                    "The pipeline is ready for its next incremental run."
                )
            elif pipeline_state == "NEW_DATA_AVAILABLE":
                st.info(
                    "The source contains records beyond the current checkpoint. "
                    "Run incremental processing when ready."
                )
            else:
                st.warning(
                    "Review the status indicators and detailed logs before "
                    "starting another pipeline operation."
                )

            with st.expander("Detailed Health Check Logs"):
                st.code(result.get("logs") or "No logs available.")

        else:

            st.error("Health check failed.")
            st.error(result.get("error", "Unknown health-check error."))

            st.metric("MySQL Connection", "NOT CONFIRMED")

            with st.expander("Health Check Error Logs"):
                st.code(result.get("logs") or "No logs available.")

    else:
        st.info(
            "Click Run Health Check to retrieve live source, checkpoint "
            "and pipeline status from MySQL."
        )


# --------------------------------------------------
# FAILURE SIMULATION PAGE
# --------------------------------------------------

elif st.session_state.selected_page == "Failure Simulation":

    st.subheader("Failure Simulation")

    st.write(
        "Test the self-healing mechanism by deliberately simulating "
        "a pipeline failure."
    )

    st.warning(
        "This test requires new source records beyond the latest checkpoint. "
        "It will intentionally trigger a failure and then attempt recovery."
    )

    if st.button(
        "🔍 Check Simulation Readiness",
        use_container_width=True
    ):

        display_health_check()

    health = st.session_state.health_result

    if health and health["success"]:

        state = health["result"]["pipeline_state"]

        if state == "NEW_DATA_AVAILABLE":

            st.success(
                "New source records are available. Failure simulation can run."
            )

        elif state == "HEALTHY":

            st.info(
                "The pipeline is healthy, but there are no new records to process. "
                "Add new source records before testing failure recovery."
            )

        else:

            st.warning(
                f"Current pipeline state: {state}. "
                "Check pipeline health before running the simulation."
            )

    st.divider()

    confirm_failure = st.checkbox(
        "I understand that this will intentionally simulate a pipeline failure."
    )

    if st.button(
        "⚠️ Start Failure Simulation",
        disabled=not confirm_failure,
        use_container_width=True
    ):

        if (
            health
            and health["success"]
            and health["result"]["pipeline_state"] == "NEW_DATA_AVAILABLE"
        ):

            display_operation(run_failure_simulation)

        else:

            st.error(
                "Please check readiness first. New source records must be "
                "available before failure simulation."
            )

    show_operation_result()


# --------------------------------------------------
# DATA EXPLORER PAGE
# --------------------------------------------------

elif st.session_state.selected_page == "Data Explorer":

    st.subheader("MySQL Data Explorer")

    st.write(
        "Explore and search records stored in your MySQL source database."
    )

    try:

        total_records = get_source_record_count()

        col1, col2 = st.columns(2)

        col1.metric("Total Source Records", total_records)

        col2.metric("Database", "self_healing_pipeline")

        st.divider()

        st.markdown("### Search Records")

        search_term = st.text_input(
            "Search by ID, Record ID or Data Value",
            placeholder="Example: R049 or Recovery Test Data"
        )

        search_col, refresh_col = st.columns(2)

        with search_col:

            search_clicked = st.button(
                "🔍 Search",
                use_container_width=True
            )

        with refresh_col:

            refresh_clicked = st.button(
                "🔄 Load / Refresh Records",
                use_container_width=True
            )

        if search_clicked:

            if search_term.strip():

                with st.spinner("Searching MySQL records..."):

                    st.session_state.explorer_records = (
                        search_source_records(search_term.strip())
                    )

                st.session_state.explorer_search = search_term.strip()

            else:

                st.warning("Enter a search term first.")

        if refresh_clicked:

            with st.spinner("Loading source records..."):

                st.session_state.explorer_records = get_source_records(500)

            st.session_state.explorer_search = ""

        st.divider()

        records = st.session_state.explorer_records

        if records is None:

            st.info(
                "Click Load / Refresh Records to display records from MySQL."
            )

        elif records:

            if st.session_state.explorer_search:

                st.markdown(
                    f"### Search Results for: {st.session_state.explorer_search}"
                )

            else:

                st.markdown("### Source Records")

            st.caption(
                f"Displaying {len(records)} record(s). "
                "Maximum results per query: 500."
            )

            sort_order = st.selectbox(
                "Sort records",
                ["Latest First", "Oldest First"]
            )

            if sort_order == "Oldest First":

                records = sorted(
                    records,
                    key=lambda record: record["id"]
                )

            else:

                records = sorted(
                    records,
                    key=lambda record: record["id"],
                    reverse=True
                )

            st.dataframe(
                records,
                use_container_width=True,
                hide_index=True
            )

        else:

            st.warning("No matching records found.")

    except Exception as error:

        st.error(f"Unable to load MySQL records: {error}")


# --------------------------------------------------
# CHECKPOINT HISTORY PAGE
# --------------------------------------------------

elif st.session_state.selected_page == "Checkpoint History":

    st.subheader("Checkpoint History")

    st.write(
        "Monitor checkpoint creation, processing progress and checkpoint validity."
    )

    try:

        total_checkpoints = get_checkpoint_count()

        col1, col2 = st.columns(2)

        col1.metric("Total Checkpoints", total_checkpoints)

        if st.button(
            "🔄 Refresh Checkpoint History",
            use_container_width=True
        ):

            with st.spinner("Loading checkpoint history..."):

                st.session_state.checkpoint_records = (
                    get_checkpoint_history(500)
                )

        records = st.session_state.checkpoint_records

        if records is None:

            with st.spinner("Loading checkpoint history..."):

                records = get_checkpoint_history(500)

                st.session_state.checkpoint_records = records

        if records:

            latest = records[0]

            col2.metric(
                "Latest Checkpoint ID",
                latest["checkpoint_id"]
            )

            st.divider()

            st.markdown("### Latest Checkpoint")

            detail1, detail2, detail3 = st.columns(3)

            detail1.metric("Checkpoint ID", latest["checkpoint_id"])
            detail2.metric("Last Processed Record ID", latest["last_record_id"])
            detail3.metric("Status", latest["status"])

            st.write(
                "Checkpoint Time:",
                latest["checkpoint_time"].strftime("%d-%m-%Y %H:%M:%S")
            )

            if latest["status"] == "VALID":

                st.success("Latest checkpoint is valid.")

            else:

                st.error("Latest checkpoint requires attention.")

            st.divider()

            st.markdown("### Complete Checkpoint History")

            st.caption(
                f"Displaying {len(records)} checkpoint record(s)."
            )

            st.dataframe(
                records,
                use_container_width=True,
                hide_index=True
            )

        else:

            st.info("No checkpoint records found.")

    except Exception as error:

        st.error(
            f"Unable to load checkpoint history: {error}"
        )


# --------------------------------------------------
# RECOVERY LOGS PAGE
# --------------------------------------------------

elif st.session_state.selected_page == "Recovery Logs":

    st.subheader("Recovery Logs")

    st.write(
        "Monitor pipeline failures, recovery attempts and records reprocessed."
    )

    try:

        total_recoveries = get_recovery_count()

        col1, col2 = st.columns(2)

        col1.metric(
            "Total Recovery Entries",
            total_recoveries
        )

        if st.button(
            "🔄 Refresh Recovery Logs",
            use_container_width=True
        ):

            with st.spinner("Loading recovery logs..."):

                st.session_state.recovery_records = (
                    get_recovery_logs(500)
                )

        records = st.session_state.recovery_records

        if records is None:

            with st.spinner("Loading recovery logs..."):

                records = get_recovery_logs(500)

                st.session_state.recovery_records = records

        if records:

            recovered_count = sum(
                1 for record in records
                if record["recovery_status"] == "RECOVERED"
            )

            no_records_count = sum(
                1 for record in records
                if record["recovery_status"] == "NO_RECORDS"
            )

            failed_count = sum(
                1 for record in records
                if record["recovery_status"] not in (
                    "RECOVERED",
                    "NO_RECORDS"
                )
            )

            col2.metric(
                "Successful Recoveries",
                recovered_count
            )

            st.divider()

            st.markdown("### Recovery Summary")

            summary1, summary2, summary3 = st.columns(3)

            summary1.metric("RECOVERED", recovered_count)
            summary2.metric("NO RECORDS", no_records_count)
            summary3.metric("Other Statuses", failed_count)

            st.divider()

            st.markdown("### Detailed Recovery History")

            st.caption(
                f"Displaying {len(records)} recovery record(s)."
            )

            st.dataframe(
                records,
                use_container_width=True,
                hide_index=True
            )

            latest = records[0]

            st.divider()

            st.markdown("### Latest Recovery Details")

            detail1, detail2, detail3 = st.columns(3)

            detail1.metric("Recovery ID", latest["recovery_id"])
            detail2.metric("Recovery Status", latest["recovery_status"])
            detail3.metric("Records Reprocessed", latest["records_reprocessed"])

            st.write("Failure Type:", latest["failure_type"])

            st.write(
                "Recovered From Checkpoint:",
                latest["recovered_from_checkpoint"]
            )

            st.write(
                "Failure Time:",
                latest["failure_time"].strftime("%d-%m-%Y %H:%M:%S")
            )

            if latest["recovery_status"] == "RECOVERED":

                st.success("Latest recovery completed successfully.")

            elif latest["recovery_status"] == "NO_RECORDS":

                st.info("Latest recovery check found no pending records.")

            else:

                st.error(
                    f"Latest recovery status: {latest['recovery_status']}"
                )

        else:

            st.info("No recovery logs found.")

    except Exception as error:

        st.error(
            f"Unable to load recovery logs: {error}"
        )


# --------------------------------------------------
# RECOVERY ANALYTICS PAGE
# --------------------------------------------------

elif st.session_state.selected_page == "Recovery Analytics":

    st.subheader("Recovery Analytics")
    st.write(
        "Analyze recovery outcomes, recovery attempts and the number of "
        "records reprocessed using the existing MySQL recovery log."
    )

    if st.button(
        "🔄 Refresh Recovery Analytics",
        use_container_width=True
    ):
        st.rerun()

    try:
        with st.spinner("Calculating recovery analytics from MySQL..."):
            analytics = get_recovery_analytics()

        total_attempts = analytics["total_attempts"]
        successful = analytics["successful"]
        failed = analytics["failed"]
        no_records = analytics["no_records"]
        total_reprocessed = analytics["total_reprocessed"]
        success_rate = analytics["success_rate"]
        records = analytics["records"]

        st.divider()
        st.markdown("### Recovery Summary")

        metric1, metric2, metric3 = st.columns(3)
        metric1.metric("Total Recovery Attempts", total_attempts)
        metric2.metric("Successful Recoveries", successful)
        metric3.metric("Failed Recoveries", failed)

        metric4, metric5, metric6 = st.columns(3)
        metric4.metric("No-Record Attempts", no_records)
        metric5.metric("Records Reprocessed", total_reprocessed)
        metric6.metric("Recovery Success Rate", f"{success_rate:.2f}%")

        st.divider()
        st.markdown("### Recovery Status Distribution")

        import pandas as pd

        status_data = pd.DataFrame({
            "Recovery Status": ["RECOVERED", "FAILED", "NO_RECORDS"],
            "Count": [successful, failed, no_records]
        }).set_index("Recovery Status")

        if total_attempts:
            st.bar_chart(status_data)
        else:
            st.info("No recovery attempts are available to visualize yet.")

        st.divider()
        st.markdown("### Recovery History")

        if records:
            recovery_rows = [
                {
                    "Recovery ID": record["recovery_id"],
                    "Failure Type": record["failure_type"],
                    "Failure Time": record["failure_time"],
                    "Status": record["recovery_status"],
                    "Recovered From Checkpoint": record["recovered_from_checkpoint"],
                    "Records Reprocessed": record["records_reprocessed"]
                }
                for record in records
            ]

            st.dataframe(
                recovery_rows,
                use_container_width=True,
                hide_index=True
            )

            latest = records[0]

            with st.expander("Latest Recovery Details"):
                st.write("Recovery ID:", latest["recovery_id"])
                st.write("Failure Type:", latest["failure_type"])
                st.write("Failure Time:", latest["failure_time"])
                st.write("Recovery Status:", latest["recovery_status"])
                st.write(
                    "Recovered From Checkpoint:",
                    latest["recovered_from_checkpoint"]
                )
                st.write(
                    "Records Reprocessed:",
                    latest["records_reprocessed"]
                )
        else:
            st.info("No recovery history is available yet.")

    except Exception as error:
        st.error(f"Unable to load recovery analytics: {error}")


# --------------------------------------------------
# TESTING CENTER PAGE
# --------------------------------------------------

elif st.session_state.selected_page == "Testing Center":

    st.subheader("Pipeline Testing Center")

    st.write(
        "Run the existing automated unit tests for the self-healing pipeline."
    )

    st.info(
        "These six unit tests use mocks to validate pipeline behavior. "
        "They do not modify your actual MySQL or Delta Lake data."
    )

    if st.button(
        "🧪 Run All Unit Tests",
        use_container_width=True
    ):

        with st.spinner("Executing pipeline unit tests..."):

            st.session_state.test_result = run_unit_tests()

    test_result = st.session_state.test_result

    if test_result:

        st.divider()

        if test_result.get("error"):

            st.error(test_result["error"])

        col1, col2, col3 = st.columns(3)

        col1.metric(
            "Total Tests",
            test_result["total"]
        )

        col2.metric(
            "Passed",
            test_result["passed"]
        )

        col3.metric(
            "Failed",
            test_result["failed"]
        )

        st.divider()

        if test_result["success"]:

            st.success(
                f"All {test_result['passed']} unit tests passed successfully!"
            )

        else:

            st.error(
                "Some unit tests failed. Review the execution logs below."
            )

        st.markdown("### Test Execution Details")

        with st.expander("View Complete Test Logs", expanded=True):

            st.code(
                test_result["logs"] or "No test output available."
            )

    else:

        st.info(
            "Click Run All Unit Tests to execute the six pipeline tests."
        )


# --------------------------------------------------
# EXECUTION HISTORY PAGE
# --------------------------------------------------

elif st.session_state.selected_page == "Execution History":

    st.subheader("Execution History")

    st.write(
        "Review permanently stored pipeline operations and their execution results."
    )

    refresh_col, info_col = st.columns([1, 3])

    with refresh_col:
        refresh_history = st.button(
            "🔄 Refresh Execution History",
            use_container_width=True
        )

    if refresh_history or "execution_records" not in st.session_state:
        try:
            with st.spinner("Loading execution history from MySQL..."):
                st.session_state.execution_records = get_execution_history(500)
                st.session_state.execution_total = get_execution_count()
        except Exception as error:
            st.error(f"Unable to load execution history: {error}")
            st.session_state.execution_records = None
            st.session_state.execution_total = 0

    records = st.session_state.get("execution_records")

    if records is not None:
        total_executions = st.session_state.get("execution_total", len(records))
        success_count = sum(
            1 for record in records
            if record["execution_status"] == "SUCCESS"
        )
        failed_count = sum(
            1 for record in records
            if record["execution_status"] == "FAILED"
        )
        running_count = sum(
            1 for record in records
            if record["execution_status"] == "RUNNING"
        )

        st.divider()
        st.markdown("### Execution Summary")

        metric1, metric2, metric3, metric4 = st.columns(4)
        metric1.metric("Total Executions", total_executions)
        metric2.metric("Successful", success_count)
        metric3.metric("Failed", failed_count)
        metric4.metric("Running", running_count)

        st.divider()
        st.markdown("### Recorded Executions")

        if records:
            operation_options = ["All"] + sorted({
                record["operation_name"] for record in records
            })
            status_options = ["All"] + sorted({
                record["execution_status"] for record in records
            })

            filter1, filter2 = st.columns(2)
            with filter1:
                selected_operation = st.selectbox(
                    "Filter by operation",
                    operation_options
                )
            with filter2:
                selected_status = st.selectbox(
                    "Filter by status",
                    status_options
                )

            filtered_records = records

            if selected_operation != "All":
                filtered_records = [
                    record for record in filtered_records
                    if record["operation_name"] == selected_operation
                ]

            if selected_status != "All":
                filtered_records = [
                    record for record in filtered_records
                    if record["execution_status"] == selected_status
                ]

            st.caption(
                f"Showing {len(filtered_records)} of {len(records)} loaded records. "
                "Maximum displayed records: 500."
            )

            if filtered_records:
                st.dataframe(
                    filtered_records,
                    use_container_width=True,
                    hide_index=True
                )

                selected_id = st.selectbox(
                    "View execution details",
                    options=[record["execution_id"] for record in filtered_records],
                    format_func=lambda execution_id: f"Execution #{execution_id}"
                )
                selected_record = next(
                    record for record in filtered_records
                    if record["execution_id"] == selected_id
                )

                with st.expander("Selected Execution Details"):
                    st.write("Execution ID:", selected_record["execution_id"])
                    st.write("Operation:", selected_record["operation_name"])
                    st.write("Status:", selected_record["execution_status"])
                    st.write("Start Time:", selected_record["start_time"])
                    st.write("End Time:", selected_record["end_time"])
                    st.write("Records Processed:", selected_record["records_processed"])
                    st.write("Duration (seconds):", selected_record["duration_seconds"])
                    st.write("Error Details:", selected_record["error_details"] or "None")
            else:
                st.info("No executions match the selected filters.")
        else:
            st.info("No pipeline executions have been recorded yet.")


# --------------------------------------------------
# PIPELINE PERFORMANCE ANALYTICS PAGE
# --------------------------------------------------

elif st.session_state.selected_page == "Performance Analytics":

    st.subheader("Pipeline Performance Analytics")
    st.write(
        "Analyze execution outcomes, processing volume, and execution duration "
        "using the records stored in MySQL."
    )

    if st.button("🔄 Refresh Performance Analytics"):
        st.rerun()

    try:
        with st.spinner("Calculating pipeline performance..."):
            summary = get_performance_summary()
            daily_records = get_daily_performance()

        total = int(summary["total_executions"] or 0)
        successful = int(summary["successful"] or 0)
        failed = int(summary["failed"] or 0)
        running = int(summary["running"] or 0)
        total_records = int(summary["total_records"] or 0)
        average_duration = float(summary["average_duration"] or 0)

        success_rate = (successful / total * 100) if total else 0
        failure_rate = (failed / total * 100) if total else 0

        st.markdown("### Overall Performance")
        metric1, metric2, metric3 = st.columns(3)
        metric1.metric("Total Executions", total)
        metric2.metric("Success Rate", f"{success_rate:.1f}%")
        metric3.metric("Failure Rate", f"{failure_rate:.1f}%")

        metric4, metric5, metric6 = st.columns(3)
        metric4.metric("Successful", successful)
        metric5.metric("Failed", failed)
        metric6.metric("Currently Running", running)

        st.divider()
        st.markdown("### Processing Performance")
        metric7, metric8 = st.columns(2)
        metric7.metric("Total Records Processed", total_records)
        metric8.metric("Average Execution Duration", f"{average_duration:.3f} sec")

        st.divider()
        st.markdown("### Daily Execution Trends")

        if daily_records:
            daily_data = [
                {
                    "Execution Date": str(row["execution_date"]),
                    "Successful": int(row["successful"] or 0),
                    "Failed": int(row["failed"] or 0),
                    "Records Processed": int(row["records_processed"] or 0),
                    "Average Duration (sec)": float(row["average_duration"] or 0)
                }
                for row in daily_records
            ]

            import pandas as pd

            daily_df = pd.DataFrame(daily_data).set_index("Execution Date")

            st.markdown("**Executions per day**")
            st.line_chart(daily_df[["Successful", "Failed"]])

            st.markdown("**Records processed per day**")
            st.bar_chart(daily_df[["Records Processed"]])

            st.markdown("**Average execution duration per day**")
            st.line_chart(daily_df[["Average Duration (sec)"]])

            with st.expander("View daily analytics data"):
                st.dataframe(daily_df, use_container_width=True)
        else:
            st.info(
                "No execution history is available yet. Run a pipeline operation "
                "to populate performance analytics."
            )

    except Exception as error:
        st.error(f"Unable to load performance analytics: {error}")


# --------------------------------------------------
# FOOTER
# --------------------------------------------------

st.divider()

st.markdown(
    "<div style='text-align:center;padding:10px 0 2px;color:#8492A6;font-size:11px;letter-spacing:.35px;'>"
    "SELF-HEALING INCREMENTAL DATA PIPELINE &nbsp; · &nbsp; ADMIN OPERATIONS CONSOLE"
    "</div>",
    unsafe_allow_html=True
)
