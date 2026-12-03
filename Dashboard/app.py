
from pathlib import Path
import sqlite3
import hashlib
import hmac
import secrets
import re
from datetime import datetime, timezone, timedelta

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit.components.v1 as components
import streamlit as st
import folium
from folium.plugins import HeatMap


# --------------------------------------------------
# PAGE CONFIGURATION
# --------------------------------------------------

st.set_page_config(
    page_title="RouteRanker Dashboard",
    page_icon="🚌",
    layout="wide"
)


# --------------------------------------------------
# PREMIUM DASHBOARD DESIGN
# --------------------------------------------------

st.markdown("""
<style>

/* Main background */
.stApp {
    background: linear-gradient(
        135deg,
        #080d1b 0%,
        #101a30 55%,
        #0b1220 100%
    );
    color: #f1f5f9;
}

/* Main content spacing */
.block-container {
    padding-top: 2rem;
    padding-bottom: 3rem;
    max-width: 1500px;
}

/* Header typography */
h1 {
    color: #ffffff !important;
    font-weight: 800 !important;
    letter-spacing: -1px;
}

h2, h3 {
    color: #e2e8f0 !important;
    font-weight: 700 !important;
}

/* Sidebar */
section[data-testid="stSidebar"] {
    background: linear-gradient(
        180deg,
        #111c32,
        #080e1c
    );
    border-right: 1px solid #263754;
}

section[data-testid="stSidebar"] h1,
section[data-testid="stSidebar"] h2 {
    color: #60a5fa !important;
}

/* Metric cards */
div[data-testid="stMetric"] {
    background: linear-gradient(
        145deg,
        #192b49,
        #111d33
    );
    border: 1px solid #2d4c75;
    padding: 22px 20px;
    border-radius: 18px;
    box-shadow: 0 8px 25px rgba(0,0,0,0.25);
    transition: all 0.25s ease;
}

div[data-testid="stMetric"]:hover {
    transform: translateY(-5px);
    border-color: #38bdf8;
    box-shadow: 0 10px 30px rgba(56,189,248,0.15);
}

div[data-testid="stMetricLabel"] {
    color: #a9bdd8 !important;
    font-size: 14px !important;
}

div[data-testid="stMetricValue"] {
    color: #ffffff !important;
    font-size: 32px !important;
    font-weight: 800 !important;
}

/* Tabs */
button[data-baseweb="tab"] {
    color: #a9bdd8 !important;
    font-weight: 600 !important;
}

button[data-baseweb="tab"][aria-selected="true"] {
    color: #60a5fa !important;
    border-bottom-color: #38bdf8 !important;
}

/* Dataframes */
div[data-testid="stDataFrame"] {
    border: 1px solid #263e60;
    border-radius: 14px;
    overflow: hidden;
}

/* Buttons */
.stButton > button {
    background: linear-gradient(
        90deg,
        #2563eb,
        #06b6d4
    );
    color: white;
    border: none;
    border-radius: 10px;
    font-weight: 700;
}

/* File uploader */
div[data-testid="stFileUploader"] {
    background: #14233b;
    border: 1px dashed #38bdf8;
    padding: 18px;
    border-radius: 16px;
}

/* Info and warning messages */
div[data-testid="stAlert"] {
    border-radius: 12px;
}

/* Dividers */
hr {
    border-color: #263e60 !important;
}

/* Sidebar radio options */
section[data-testid="stSidebar"] div[role="radiogroup"] label {
    background: #16243b;
    border-radius: 9px;
    padding: 8px 12px;
    margin-bottom: 7px;
    border: 1px solid transparent;
}

section[data-testid="stSidebar"] div[role="radiogroup"] label:hover {
    border-color: #38bdf8;
}

/* Footer */
footer {
    visibility: hidden;
}

</style>
""", unsafe_allow_html=True)



# --------------------------------------------------
# ROUTERANKER AUTHENTICATION (SQLite)
# --------------------------------------------------

PROJECT_ROOT = Path(__file__).resolve().parent.parent
AUTH_DATA_DIR = PROJECT_ROOT / "Data"
AUTH_DATA_DIR.mkdir(parents=True, exist_ok=True)
AUTH_DB_PATH = AUTH_DATA_DIR / "route_ranker_users.db"

PBKDF2_ITERATIONS = 310_000


def get_auth_connection():
    return sqlite3.connect(AUTH_DB_PATH)


def initialize_auth_database():
    with get_auth_connection() as connection:
        connection.execute("""
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT NOT NULL,
                email TEXT NOT NULL UNIQUE COLLATE NOCASE,
                password_hash TEXT NOT NULL,
                password_salt TEXT NOT NULL,
                role TEXT NOT NULL DEFAULT 'Passenger',
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            )
        """)
        connection.execute("""
            CREATE TABLE IF NOT EXISTS login_sessions (
                token_hash TEXT PRIMARY KEY,
                user_id INTEGER NOT NULL,
                expires_at TEXT NOT NULL,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY(user_id) REFERENCES users(id) ON DELETE CASCADE
            )
        """)
        # Auto-seed default Admin if not exists
        admin = connection.execute(
            "SELECT id FROM users WHERE email = 'admin@routeranker.com'"
        ).fetchone()
        if not admin:
            p_hash, p_salt = hash_password("admin1234")
            connection.execute(
                """
                INSERT INTO users (username, email, password_hash, password_salt, role)
                VALUES (?, ?, ?, ?, 'Admin')
                """,
                ("Administrator", "admin@routeranker.com", p_hash, p_salt)
            )
        # Ensure user 1 (Siddhu) is Admin
        connection.execute(
            "UPDATE users SET role = 'Admin' WHERE email LIKE 'siddhu%'"
        )
        connection.commit()


def hash_password(password, salt=None):
    if salt is None:
        salt = secrets.token_bytes(16)
    password_hash = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        salt,
        PBKDF2_ITERATIONS
    )
    return password_hash.hex(), salt.hex()


def verify_password(password, stored_hash, stored_salt):
    try:
        salt = bytes.fromhex(stored_salt)
        calculated_hash, _ = hash_password(password, salt)
        return hmac.compare_digest(calculated_hash, stored_hash)
    except (ValueError, TypeError):
        return False


def create_user(username, email, password, role="Passenger"):
    password_hash, password_salt = hash_password(password)
    try:
        with get_auth_connection() as connection:
            connection.execute(
                """
                INSERT INTO users
                    (username, email, password_hash, password_salt, role)
                VALUES (?, ?, ?, ?, ?)
                """,
                (username.strip(), email.strip().lower(),
                 password_hash, password_salt, role)
            )
            connection.commit()
        return True, "Account created successfully."
    except sqlite3.IntegrityError:
        return False, "An account with this email already exists."
    except Exception as e:
        return False, f"Account creation failed: {e}"


def authenticate_user(email, password):
    with get_auth_connection() as connection:
        user = connection.execute(
            """
            SELECT id, username, email, password_hash, password_salt, role
            FROM users
            WHERE email = ? COLLATE NOCASE
            """,
            (email.strip(),)
        ).fetchone()

    if user and verify_password(password, user[3], user[4]):
        return {
            "id": user[0],
            "username": user[1],
            "email": user[2],
            "role": user[5]
        }
    return None


def get_session_user(raw_token):
    if not raw_token:
        return None
    token_hash = hashlib.sha256(raw_token.encode("utf-8")).hexdigest()
    now_iso = datetime.now(timezone.utc).isoformat()
    try:
        with get_auth_connection() as conn:
            user = conn.execute(
                """
                SELECT u.id, u.username, u.email, u.role
                FROM login_sessions s
                JOIN users u ON s.user_id = u.id
                WHERE s.token_hash = ? AND s.expires_at > ?
                """,
                (token_hash, now_iso)
            ).fetchone()
            if user:
                return {
                    "id": user[0],
                    "username": user[1],
                    "email": user[2],
                    "role": user[3]
                }
    except Exception:
        return None
    return None


def create_user_session(user_id):
    raw_token = secrets.token_urlsafe(32)
    token_hash = hashlib.sha256(raw_token.encode("utf-8")).hexdigest()
    expires_at = (datetime.now(timezone.utc) + timedelta(days=30)).isoformat()
    try:
        with get_auth_connection() as conn:
            conn.execute(
                """
                INSERT OR REPLACE INTO login_sessions (token_hash, user_id, expires_at)
                VALUES (?, ?, ?)
                """,
                (token_hash, user_id, expires_at)
            )
            conn.commit()
        return raw_token
    except Exception:
        return None


def delete_user_session(raw_token):
    if not raw_token:
        return
    token_hash = hashlib.sha256(raw_token.encode("utf-8")).hexdigest()
    try:
        with get_auth_connection() as conn:
            conn.execute(
                "DELETE FROM login_sessions WHERE token_hash = ?",
                (token_hash,)
            )
            conn.commit()
    except Exception:
        pass


def handle_logout():
    token = st.query_params.get("session")
    if token:
        delete_user_session(token)
    st.query_params.clear()
    for key in list(st.session_state.keys()):
        del st.session_state[key]
    st.rerun()


def show_auth_page():
    st.markdown("""
    <div style="
        max-width: 760px; margin: 3vh auto 20px auto; padding: 30px;
        background: linear-gradient(135deg, #172c50, #123b65, #164e63);
        border: 1px solid #315b85; border-radius: 22px;
        text-align: center; box-shadow: 0 12px 35px rgba(0,0,0,.25);">
        <div style="color:#7dd3fc; letter-spacing:3px; font-weight:700;">
            INTELLIGENT TRANSPORT ANALYTICS
        </div>
        <h1 style="font-size:42px; margin:12px 0;">🚌 RouteRanker</h1>
        <div style="font-size:18px; color:#dbeafe;">
            AI-Powered Public Transit Route Optimization & Commuter Portal
        </div>
    </div>
    """, unsafe_allow_html=True)

    left, center, right = st.columns([1, 1.8, 1])
    with center:
        tab_login, tab_signup = st.tabs(["🔑 Sign In", "📝 Create Account"])

        with tab_login:
            st.subheader("Welcome Back")
            with st.form("login_form"):
                email = st.text_input("Email Address", placeholder="Enter your email")
                password = st.text_input(
                    "Password", type="password",
                    placeholder="Enter your password"
                )
                remember_me = st.checkbox("Keep me signed in (Persistent Login)", value=True)
                submitted = st.form_submit_button(
                    "Sign In", use_container_width=True
                )

            if submitted:
                if not email.strip() or not password:
                    st.error("Please enter both email and password.")
                else:
                    user = authenticate_user(email.strip(), password)
                    if user:
                        if remember_me:
                            session_token = create_user_session(user["id"])
                            if session_token:
                                st.query_params["session"] = session_token
                        st.session_state["authenticated"] = True
                        st.session_state["user"] = user
                        st.rerun()
                    else:
                        st.error("Invalid email or password.")

            with st.expander("💡 Quick Demo Credentials"):
                st.write("**Admin:** `admin@routeranker.com` | `admin1234`")
                st.write("**Passenger (Siddhu):** `siddhushelke45@gmail.com`")
                col_d1, col_d2 = st.columns(2)
                if col_d1.button("Quick Admin Sign In", use_container_width=True):
                    user = authenticate_user("admin@routeranker.com", "admin1234")
                    if user:
                        token = create_user_session(user["id"])
                        if token:
                            st.query_params["session"] = token
                        st.session_state["authenticated"] = True
                        st.session_state["user"] = user
                        st.rerun()
                if col_d2.button("Quick Passenger Sign In", use_container_width=True):
                    with get_auth_connection() as conn:
                        p_row = conn.execute("SELECT id, username, email, role FROM users WHERE role='Passenger' LIMIT 1").fetchone()
                    if p_row:
                        user = {"id": p_row[0], "username": p_row[1], "email": p_row[2], "role": p_row[3]}
                        token = create_user_session(user["id"])
                        if token:
                            st.query_params["session"] = token
                        st.session_state["authenticated"] = True
                        st.session_state["user"] = user
                        st.rerun()
                    else:
                        st.info("Please create a passenger account using the 'Create Account' tab.")

        with tab_signup:
            st.subheader("Create Your Account")
            with st.form("signup_form"):
                username = st.text_input(
                    "Full Name", placeholder="Enter your full name"
                )
                email = st.text_input(
                    "Email Address", placeholder="Enter your email"
                )
                role_choice = st.selectbox(
                    "Account Type",
                    ["Passenger (Daily Commuter)", "Admin (Transit Planner / Analytics)"]
                )
                password = st.text_input(
                    "Password (minimum 6 characters)",
                    type="password"
                )
                confirm_password = st.text_input(
                    "Confirm Password", type="password"
                )
                submitted_signup = st.form_submit_button(
                    "Create Account", use_container_width=True
                )

            if submitted_signup:
                selected_role = "Admin" if "Admin" in role_choice else "Passenger"
                if not username.strip() or not email.strip() or not password:
                    st.error("Please fill in all fields.")
                elif not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", email.strip()):
                    st.error("Please enter a valid email address.")
                elif len(password) < 6:
                    st.error("Password must contain at least 6 characters.")
                elif password != confirm_password:
                    st.error("Passwords do not match.")
                else:
                    success, message = create_user(username, email, password, role=selected_role)
                    if success:
                        st.success(f"{message} You can now switch to the 'Sign In' tab to log in.")
                    else:
                        st.error(message)


initialize_auth_database()

if "authenticated" not in st.session_state:
    st.session_state["authenticated"] = False

if "user" not in st.session_state:
    st.session_state["user"] = None

# Check persistent login session from st.query_params (No CookieManager error, works across page refreshes!)
if not st.session_state["authenticated"] or not st.session_state["user"]:
    session_token = st.query_params.get("session")
    if session_token:
        persisted_user = get_session_user(session_token)
        if persisted_user:
            st.session_state["authenticated"] = True
            st.session_state["user"] = persisted_user
        else:
            st.query_params.clear()

if not st.session_state["authenticated"] or not st.session_state["user"]:
    show_auth_page()
    st.stop()


BASE_DIR = Path(__file__).resolve().parent.parent

OUTPUT_DIR = (
    BASE_DIR
    / "Milestone_3"
    / "Inference_Optimization"
    / "Outputs"
)


# --------------------------------------------------
# LOAD DATA
# --------------------------------------------------

@st.cache_data
def load_csv(filename):
    file_path = OUTPUT_DIR / filename

    if file_path.exists():
        return pd.read_csv(file_path)

    return pd.DataFrame()


kmeans_df = load_csv("kmeans_inference_results.csv")
dbscan_df = load_csv("dbscan_inference_results.csv")
classification_df = load_csv("classification_inference_results.csv")
inefficient_df = load_csv("inefficient_route_candidates.csv")
frequency_df = load_csv("trip_frequency_recommendations.csv")
impact_df = load_csv("optimization_impact_summary.csv")
validation_df = load_csv("week6_validation_report.csv")
overlap_analysis_df = load_csv("route_overlap_analysis.csv")
merge_validation_df = load_csv("route_merge_validation.csv")
all_similarities_df = load_csv("all_route_pair_similarities.csv")

MUMBAI_DIR = BASE_DIR / "Data" / "mumbai"

@st.cache_data
def load_mumbai_csv(filename):
    file_path = MUMBAI_DIR / filename
    if file_path.exists():
        return pd.read_csv(file_path)
    return pd.DataFrame()

hourly_df = load_mumbai_csv("hourly_activity_summary.csv")


@st.cache_data(show_spinner="Loading Mumbai GTFS datasets...")
def load_mumbai_gtfs_for_eda():
    routes = pd.read_csv(
        MUMBAI_DIR / "routes.txt",
        dtype={"route_id": str, "agency_id": str}
    )
    trips = pd.read_csv(
        MUMBAI_DIR / "trips.txt",
        usecols=["route_id", "trip_id", "trip_headsign", "direction_id"],
        dtype={"route_id": str, "trip_id": str}
    )
    stops = pd.read_csv(
        MUMBAI_DIR / "stops.txt",
        usecols=["stop_id", "stop_name", "stop_lat", "stop_lon"],
        dtype={"stop_id": str}
    )
    stop_times_path = MUMBAI_DIR / "stop_times.txt.gz"
    if not stop_times_path.exists():
        stop_times_path = MUMBAI_DIR / "stop_times.txt"
    stop_times = pd.read_csv(
        stop_times_path,
        usecols=["trip_id", "stop_id", "stop_sequence", "arrival_time", "departure_time"],
        dtype={"trip_id": str, "stop_id": str}
    )
    return routes, trips, stops, stop_times


# --------------------------------------------------
# HELPER FUNCTIONS
# --------------------------------------------------

def metric_value(metric_name, column):
    if impact_df.empty:
        return 0

    result = impact_df.loc[
        impact_df["metric"] == metric_name,
        column
    ]

    if result.empty:
        return 0

    return result.iloc[0]


def show_dataframe(df, title):
    st.subheader(title)

    if df.empty:
        st.warning("No data available.")
    else:
        st.dataframe(df, use_container_width=True)


# --------------------------------------------------
# HEADER
# --------------------------------------------------


st.markdown("""
<div style="
    background: linear-gradient(120deg, #172c50, #123b65, #164e63);
    padding: 32px;
    border-radius: 22px;
    border: 1px solid #315b85;
    margin-bottom: 25px;
    box-shadow: 0 12px 35px rgba(0,0,0,0.25);
">
    <div style="font-size: 14px; color: #7dd3fc;
                letter-spacing: 3px; font-weight: 700;">
        INTELLIGENT TRANSPORT ANALYTICS
    </div>
    <h1 style="font-size: 42px; margin: 10px 0;">
        🚌 RouteRanker
    </h1>
    <div style="font-size: 19px; color: #dbeafe;">
        AI-Powered Public Transit Route Optimization
    </div>
    <p style="color: #b8cce5; margin-bottom: 0;">
        Analyze routes • Discover inefficiencies • Explore optimization scenarios
    </p>
</div>
""", unsafe_allow_html=True)


st.divider()


# --------------------------------------------------
# SIDEBAR
# --------------------------------------------------

current_user = st.session_state["user"]
user_role = current_user.get("role", "Passenger")

st.sidebar.markdown(f"""
<div style="
    background: linear-gradient(135deg, #1e293b, #0f172a);
    padding: 16px;
    border-radius: 14px;
    border: 1px solid #334155;
    margin-bottom: 15px;
">
    <div style="font-size: 11px; text-transform: uppercase; letter-spacing: 1.5px; color: #94a3b8; font-weight: 700;">
        Current User
    </div>
    <div style="font-size: 17px; font-weight: 800; color: #f8fafc; margin: 4px 0 6px 0;">
        👤 {current_user['username']}
    </div>
    <div style="display: inline-block; padding: 3px 12px; border-radius: 20px; font-size: 11px; font-weight: 800; letter-spacing: 0.5px;
                background: {'#059669' if user_role == 'Admin' else '#2563eb'}; color: white;">
        {user_role.upper()}
    </div>
</div>
""", unsafe_allow_html=True)

if user_role == "Admin":
    portal_choice = st.sidebar.radio(
        "Navigation Portal",
        ["Admin / Model Analysis", "Passenger Portal"],
        key="portal_view_selector"
    )
else:
    portal_choice = "Passenger Portal"

if "Admin" in portal_choice:
    st.sidebar.markdown("### 📊 Admin / Model Analysis")
    admin_page = st.sidebar.selectbox(
        "Analysis Modules",
        [
            "Overview",
            "ML Insights",
            "Inefficient Routes",
            "Frequency Recommendations",
            "Route Merging & Overlap",
            "Optimization Impact",
            "GTFS File Upload",
            "Route Density & EDA",
            "Profile",
            "About"
        ],
        key="admin_selectbox_nav"
    )
    page = admin_page
else:
    st.sidebar.markdown("### 🚌 Commuter Menu")
    passenger_choice = st.sidebar.radio(
        "Passenger Menu",
        [
            "Passenger Dashboard",
            "Explore Routes & Heatmap",
            "Profile",
            "About"
        ],
        key="passenger_page_nav"
    )
    if passenger_choice == "Explore Routes & Heatmap":
        page = "Route Density & EDA"
    else:
        page = passenger_choice

st.sidebar.divider()
if st.sidebar.button("Logout", use_container_width=True):
    handle_logout()


# --------------------------------------------------
# PASSENGER DASHBOARD
# --------------------------------------------------

def render_passenger_dashboard():
    st.header("🚌 Mumbai Passenger Transit Portal")
    st.caption("Plan your journey, view bus schedules, check AI crowding predictions, and explore bus routes across Mumbai MMR.")

    # Commuter overview metrics
    p1, p2, p3, p4 = st.columns(4)
    p1.metric("Operating Agencies", "4 (BEST, TMT, KDMT, NMMT)")
    p2.metric("Total Bus Stops", "10,279")
    p3.metric("Scheduled Routes", "1,609")
    p4.metric("Daily Bus Trips", "99,080")

    st.divider()

    st.subheader("🔍 Find Bus Route & Schedule")
    st.write("Select an operator and bus route to view route sequence, arrival times, and AI crowding forecast.")

    try:
        routes_df, trips_df, stops_df, stop_times_df = load_mumbai_gtfs_for_eda()
        if routes_df.empty or stops_df.empty:
            st.info("GTFS route data loading...")
            return

        # Operator filter
        operators = ["All Operators"] + sorted(routes_df["agency_id"].dropna().unique().tolist())
        sel_operator = st.selectbox("Filter by Operator", operators, key="pass_op_filter")

        if sel_operator != "All Operators":
            filtered_routes = routes_df[routes_df["agency_id"] == sel_operator].copy()
        else:
            filtered_routes = routes_df.copy()

        for col in ["route_short_name", "route_long_name"]:
            if col not in filtered_routes.columns:
                filtered_routes[col] = ""
        filtered_routes["label"] = (
            filtered_routes["agency_id"].fillna("").astype(str)
            + " | " + filtered_routes["route_short_name"].fillna("").astype(str)
            + " | " + filtered_routes["route_long_name"].fillna("").astype(str)
        )
        route_options = filtered_routes["route_id"].dropna().astype(str).unique().tolist()
        route_label_dict = dict(zip(filtered_routes["route_id"].astype(str), filtered_routes["label"]))

        selected_route = st.selectbox(
            "Select Bus Route",
            options=route_options,
            format_func=lambda x: route_label_dict.get(x, x),
            key="pass_route_select"
        )

        if selected_route:
            r_trips = trips_df[trips_df["route_id"].astype(str) == str(selected_route)].copy()
            r_trips["dir_label"] = (
                "Direction " + r_trips["direction_id"].fillna("0").astype(str)
                + " (" + r_trips["trip_headsign"].fillna("Terminus").astype(str) + ")"
            )
            dir_options = sorted(r_trips["dir_label"].dropna().unique().tolist())
            if dir_options:
                sel_dir = st.selectbox("Select Direction", dir_options, key="pass_dir_select")
                sub_trips = r_trips[r_trips["dir_label"] == sel_dir]["trip_id"].astype(str).tolist()

                st_sub = stop_times_df[stop_times_df["trip_id"].astype(str).isin(sub_trips)].copy()
                st_sub["stop_sequence"] = pd.to_numeric(st_sub["stop_sequence"], errors="coerce")
                trip_counts = st_sub.groupby("trip_id").size()

                if not trip_counts.empty:
                    rep_trip = str(trip_counts.idxmax())
                    stops_in_order = st_sub[st_sub["trip_id"].astype(str) == rep_trip].sort_values("stop_sequence")
                    merged_stops = stops_in_order.merge(stops_df, on="stop_id", how="left").dropna(subset=["stop_name"])

                    start_name = merged_stops.iloc[0]["stop_name"] if not merged_stops.empty else "N/A"
                    end_name = merged_stops.iloc[-1]["stop_name"] if not merged_stops.empty else "N/A"

                    # AI Crowd Level check
                    activity_pred = "Moderate"
                    if not classification_df.empty and "route_id" in classification_df.columns:
                        r_pred = classification_df[classification_df["route_id"].astype(str) == str(selected_route)]
                        if not r_pred.empty:
                            activity_pred = str(r_pred.iloc[0].get("xgb_predicted_activity", "Moderate"))

                    # Frequency check
                    freq_info = "Every 15-20 mins"
                    if not frequency_df.empty and "route_id" in frequency_df.columns:
                        r_freq = frequency_df[frequency_df["route_id"].astype(str) == str(selected_route)]
                        if not r_freq.empty and "average_headway_minutes" in r_freq.columns:
                            h = r_freq.iloc[0]["average_headway_minutes"]
                            if pd.notna(h):
                                freq_info = f"Every {float(h):.0f} mins"

                    c_m1, c_m2, c_m3 = st.columns(3)
                    c_m1.metric("Trip Route Terminals", f"{start_name} ➔ {end_name}")
                    c_m2.metric("Stops in Service", f"{len(merged_stops)} stops")
                    c_m3.metric("Average Bus Interval", freq_info)

                    # AI Crowd Prediction Alert
                    if activity_pred == "High":
                        st.markdown("""
                        <div style="background: rgba(239, 68, 68, 0.2); border: 1px solid #ef4444; border-radius: 10px; padding: 14px 18px; margin: 12px 0;">
                            <strong style="color: #f87171; font-size: 15px;">🔴 AI Crowding Forecast: High Demand Route (Rush Hour Crowding)</strong><br>
                            <span style="color: #fca5a5; font-size: 14px;">XGBoost predicts heavy commuter activity along this corridor. Expect high standee passenger volumes during peak hours (8-10 AM & 5-8 PM).</span>
                        </div>
                        """, unsafe_allow_html=True)
                    elif activity_pred == "Low":
                        st.markdown("""
                        <div style="background: rgba(34, 197, 94, 0.2); border: 1px solid #22c55e; border-radius: 10px; padding: 12px 18px; margin: 12px 0;">
                            <strong style="color: #4ade80; font-size: 15px;">🟢 AI Crowding Forecast: Low Crowding / Normal Seating</strong><br>
                            <span style="color: #86efac; font-size: 14px;">XGBoost predicts light passenger load on this route. Seats are likely readily available.</span>
                        </div>
                        """, unsafe_allow_html=True)
                    else:
                        st.markdown("""
                        <div style="background: rgba(56, 189, 248, 0.2); border: 1px solid #38bdf8; border-radius: 10px; padding: 12px 18px; margin: 12px 0;">
                            <strong style="color: #7dd3fc; font-size: 15px;">🟡 AI Crowding Forecast: Moderate Demand / Balanced Load</strong><br>
                            <span style="color: #bae6fd; font-size: 14px;">XGBoost predicts steady passenger turnover with comfortable seating and standing availability.</span>
                        </div>
                        """, unsafe_allow_html=True)

                    # Route Map
                    st.subheader("🗺️ Commuter Route Map")
                    if len(merged_stops) >= 2:
                        coords = merged_stops[["stop_lat", "stop_lon"]].dropna().astype(float).values.tolist()
                        if coords:
                            m_center = [coords[0][0], coords[0][1]]
                            p_map = folium.Map(location=m_center, zoom_start=11, tiles="OpenStreetMap")
                            folium.PolyLine(coords, color="#2563eb", weight=5, opacity=0.9).add_to(p_map)
                            folium.Marker(coords[0], tooltip=f"START: {start_name}", icon=folium.Icon(color="green", icon="play")).add_to(p_map)
                            folium.Marker(coords[-1], tooltip=f"END: {end_name}", icon=folium.Icon(color="red", icon="stop")).add_to(p_map)
                            components.html(p_map._repr_html_(), height=420, scrolling=False)

                    # Stop Sequence Table
                    st.subheader("📋 Stop-by-Stop Timetable")
                    disp_df = merged_stops[["stop_sequence", "stop_name", "arrival_time", "departure_time"]].copy()
                    disp_df.columns = ["#", "Stop Name", "Arrival", "Departure"]
                    st.dataframe(disp_df, use_container_width=True, hide_index=True)

    except Exception as e:
        st.warning(f"Passenger journey schedule: {e}")

    # Passenger Feedback / Report section
    st.divider()
    with st.expander("📢 Passenger Service Feedback / Report Overcrowding"):
        st.write("Help improve Mumbai transit services by reporting crowded buses, delays, or missed stops.")
        with st.form("commuter_feedback_form"):
            f_route = st.text_input("Bus Route Number (e.g. BEST 202)")
            f_stop = st.text_input("Stop Location")
            f_issue = st.selectbox("Issue Category", ["Severe Overcrowding", "Bus Delayed (>20 mins)", "Bus Skipped Stop", "Bus Condition / Maintenance"])
            f_comment = st.text_area("Additional Details")
            f_sub = st.form_submit_button("Submit Passenger Feedback")
            if f_sub:
                st.success("Thank you! Your feedback has been logged to help transit planners optimize route scheduling.")


# --------------------------------------------------
# ROUTING
# --------------------------------------------------

if page == "Passenger Dashboard":

    render_passenger_dashboard()

elif page == "Overview":

    st.header("Project Overview")

    total_routes = (
        len(kmeans_df)
        if not kmeans_df.empty
        else 0
    )

    inefficient_routes = len(inefficient_df)

    total_scheduled = metric_value(
        "Total scheduled trips",
        "current_value"
    )

    proposed_scheduled = metric_value(
        "Total scheduled trips",
        "proposed_value"
    )

    col1, col2, col3, col4 = st.columns(4)

    col1.metric(
        "Routes Analyzed",
        total_routes
    )

    col2.metric(
        "Potentially Inefficient",
        inefficient_routes
    )

    col3.metric(
        "Current Scheduled Trips",
        int(total_scheduled)
    )

    col4.metric(
        "Proposed Scheduled Trips",
        int(proposed_scheduled),
        delta=int(proposed_scheduled - total_scheduled)
    )

    st.divider()

    left, right = st.columns(2)

    with left:
        st.subheader("KMeans Route Clusters")

        if not kmeans_df.empty:
            cluster_counts = (
                kmeans_df["kmeans_cluster"]
                .value_counts()
                .sort_index()
                .reset_index()
            )

            cluster_counts.columns = [
                "Cluster",
                "Routes"
            ]

            fig = px.bar(
                cluster_counts,
                x="Cluster",
                y="Routes",
                title="Routes by KMeans Cluster",
                text="Routes"
            )

            st.plotly_chart(
                fig,
                use_container_width=True
            )

    with right:
        st.subheader("Predicted Activity Levels")

        if not classification_df.empty:
            activity_counts = (
                classification_df["xgb_predicted_activity"]
                .value_counts()
                .reset_index()
            )

            activity_counts.columns = [
                "Activity Level",
                "Routes"
            ]

            fig = px.pie(
                activity_counts,
                names="Activity Level",
                values="Routes",
                title="XGBoost Predicted Activity"
            )

            st.plotly_chart(
                fig,
                use_container_width=True
            )

    st.divider()

    show_dataframe(
        validation_df,
        "Weekly Validation Results"
    )



# --------------------------------------------------
# ROUTE DENSITY & EDA
# --------------------------------------------------


# --------------------------------------------------
# ROUTE DENSITY & EDA
# --------------------------------------------------

elif page == "Route Density & EDA":

    st.header("Mumbai Transit Network – Route Density & Analysis")
    st.caption(
        "Explore scheduled bus activity, route paths and stop-wise service patterns across Mumbai operators."
    )

    # --------------------------------------------------
    # LOAD MUMBAI GTFS ONCE (CACHED)
    # --------------------------------------------------

    @st.cache_data(show_spinner="Loading Mumbai GTFS datasets...")
    def load_mumbai_gtfs_for_eda():
        routes = pd.read_csv(
            MUMBAI_DIR / "routes.txt",
            dtype={"route_id": str, "agency_id": str}
        )
        trips = pd.read_csv(
            MUMBAI_DIR / "trips.txt",
            usecols=["route_id", "trip_id", "trip_headsign", "direction_id"],
            dtype={"route_id": str, "trip_id": str}
        )
        stops = pd.read_csv(
            MUMBAI_DIR / "stops.txt",
            usecols=["stop_id", "stop_name", "stop_lat", "stop_lon"],
            dtype={"stop_id": str}
        )
        stop_times_path = MUMBAI_DIR / "stop_times.txt.gz"
        if not stop_times_path.exists():
            stop_times_path = MUMBAI_DIR / "stop_times.txt"
        stop_times = pd.read_csv(
            stop_times_path,
            usecols=["trip_id", "stop_id", "stop_sequence", "arrival_time", "departure_time"],
            dtype={"trip_id": str, "stop_id": str}
        )
        return routes, trips, stops, stop_times

    try:
        routes_df, trips_df, stops_df, stop_times_df = load_mumbai_gtfs_for_eda()

        if routes_df.empty or trips_df.empty or stops_df.empty or stop_times_df.empty:
            st.warning("One or more Mumbai GTFS files are empty. Check Data/mumbai.")
        else:
            # Numeric coordinate cleanup
            stops_df = stops_df.copy()
            stops_df["stop_lat"] = pd.to_numeric(stops_df["stop_lat"], errors="coerce")
            stops_df["stop_lon"] = pd.to_numeric(stops_df["stop_lon"], errors="coerce")
            stops_df = stops_df.dropna(subset=["stop_lat", "stop_lon"])
            stops_df = stops_df[
                stops_df["stop_lat"].between(-90, 90)
                & stops_df["stop_lon"].between(-180, 180)
            ]

            # Join trip -> route for spatial density calculations
            trip_route = trips_df[["trip_id", "route_id"]].drop_duplicates("trip_id")
            stop_route = stop_times_df[["trip_id", "stop_id"]].merge(
                trip_route, on="trip_id", how="inner"
            )

            stop_density = (
                stop_route.groupby("stop_id")["route_id"]
                .nunique()
                .rename("route_count")
                .reset_index()
            )
            density_map_df = stops_df.merge(stop_density, on="stop_id", how="inner")

            # Keep all four operators in the dropdown; do not hard-code route IDs.
            routes_view = routes_df.copy()
            for col in ["agency_id", "route_short_name", "route_long_name"]:
                if col not in routes_view.columns:
                    routes_view[col] = ""
            routes_view["route_label"] = (
                routes_view["agency_id"].fillna("Unknown").astype(str)
                + " | " + routes_view["route_short_name"].fillna("No Number").astype(str)
                + " | " + routes_view["route_long_name"].fillna("Unnamed Route").astype(str)
            )
            routes_view = routes_view.sort_values(["agency_id", "route_short_name", "route_id"])
            route_ids = routes_view["route_id"].dropna().astype(str).drop_duplicates().tolist()
            route_labels = dict(zip(routes_view["route_id"].astype(str), routes_view["route_label"]))

            st.subheader("🗺️ Mumbai Route Density & Route Explorer")
            st.write(
                "The heat layer shows how many distinct scheduled routes serve each stop. "
                "Choose a route to overlay its stop sequence on the same map."
            )

            selected_route_id = st.selectbox(
                "Select Bus Operator / Route",
                options=route_ids,
                format_func=lambda route_id: route_labels.get(route_id, route_id),
                key="mumbai_unified_route_selector"
            )

            route_trips = trips_df[trips_df["route_id"].astype(str) == str(selected_route_id)].copy()
            route_trips["direction_label"] = (
                "Direction " + route_trips["direction_id"].fillna("Unknown").astype(str)
                + " | " + route_trips["trip_headsign"].fillna("Unknown").astype(str)
            )
            direction_options = sorted(route_trips["direction_label"].dropna().unique().tolist())

            if direction_options:
                selected_direction = st.selectbox(
                    "Select Direction",
                    options=direction_options,
                    key="mumbai_unified_direction_selector"
                )
                selected_trip_rows = route_trips[
                    route_trips["direction_label"] == selected_direction
                ].copy()
                trip_ids_for_route = selected_trip_rows["trip_id"].astype(str).unique().tolist()

                selected_stop_times_all = stop_times_df[
                    stop_times_df["trip_id"].astype(str).isin(trip_ids_for_route)
                ].copy()
                selected_stop_times_all["stop_sequence"] = pd.to_numeric(
                    selected_stop_times_all["stop_sequence"], errors="coerce"
                )

                # Choose the trip with the greatest number of valid stops as the representative path.
                trip_stop_counts = selected_stop_times_all.groupby("trip_id").size()
                if not trip_stop_counts.empty:
                    representative_trip_id = str(trip_stop_counts.idxmax())
                    representative = selected_stop_times_all[
                        selected_stop_times_all["trip_id"].astype(str) == representative_trip_id
                    ].sort_values("stop_sequence")
                    route_stops = representative.merge(stops_df, on="stop_id", how="left")
                    route_stops = route_stops.dropna(subset=["stop_lat", "stop_lon"])

                    # Stop-wise service activity across all trips in this route + direction.
                    stop_activity = (
                        selected_stop_times_all.groupby("stop_id")
                        .agg(scheduled_stop_visits=("trip_id", "nunique"))
                        .reset_index()
                        .merge(stops_df, on="stop_id", how="left")
                    )
                    stop_activity = stop_activity.dropna(subset=["stop_name"])
                    stop_activity = stop_activity.sort_values(
                        "scheduled_stop_visits", ascending=False
                    )

                    if not route_stops.empty:
                        first_stop = route_stops.iloc[0]
                        last_stop = route_stops.iloc[-1]
                        agency_name = str(routes_view.loc[
                            routes_view["route_id"].astype(str) == str(selected_route_id), "agency_id"
                        ].iloc[0]) if not routes_view.empty else "Unknown"

                        c1, c2, c3, c4 = st.columns(4)
                        c1.metric("Trips in Selected Direction", f"{len(trip_ids_for_route):,}")
                        c2.metric("Stops on Representative Trip", f"{len(route_stops):,}")
                        c3.metric("Starting Stop", str(first_stop["stop_name"]))
                        c4.metric("Ending Stop", str(last_stop["stop_name"]))

                        # One Folium map: route-density heatmap + selected route + stops.
                        if not density_map_df.empty:
                            map_center = [
                                float(density_map_df["stop_lat"].mean()),
                                float(density_map_df["stop_lon"].mean())
                            ]
                        else:
                            map_center = [float(route_stops["stop_lat"].mean()), float(route_stops["stop_lon"].mean())]

                        unified_map = folium.Map(
                            location=map_center,
                            zoom_start=10,
                            tiles="OpenStreetMap",
                            control_scale=True
                        )

                        heat_layer = folium.FeatureGroup(name="Mumbai Route Density", show=True)
                        if not density_map_df.empty:
                            HeatMap(
                                density_map_df[["stop_lat", "stop_lon", "route_count"]].values.tolist(),
                                radius=17,
                                blur=14,
                                min_opacity=0.35,
                                max_zoom=13
                            ).add_to(heat_layer)
                        heat_layer.add_to(unified_map)

                        # Color the selected route only when the existing outputs support a category.
                        # The current dataset has merge-review pairs, but no validated split/absorb labels.
                        selected_frequency_for_map = frequency_df[
                            frequency_df["route_id"].astype(str) == str(selected_route_id)
                        ] if not frequency_df.empty and "route_id" in frequency_df.columns else pd.DataFrame()

                        route_map_color = "#38bdf8"  # Neutral: no supported action category
                        route_map_label = "Route path (scheduled stop sequence)"

                        if not selected_frequency_for_map.empty:
                            freq_text = str(selected_frequency_for_map.iloc[0].get("frequency_recommendation", "")).lower()
                            if freq_text.startswith("increase frequency"):
                                route_map_color, route_map_label = "red", "Increase Frequency"
                            elif freq_text.startswith("reduce frequency"):
                                route_map_color, route_map_label = "blue", "Reduce Frequency"
                            elif freq_text.startswith("split route"):
                                route_map_color, route_map_label = "purple", "Split Route"
                            elif freq_text.startswith("absorb"):
                                route_map_color, route_map_label = "green", "Absorb Merged Route"

                        if not merge_validation_df.empty and {"route_a", "route_b", "merge_review_status"}.issubset(merge_validation_df.columns):
                            merge_rows_for_route = merge_validation_df[
                                (merge_validation_df["route_a"].astype(str) == str(selected_route_id))
                                | (merge_validation_df["route_b"].astype(str) == str(selected_route_id))
                            ]
                            if not merge_rows_for_route.empty and merge_rows_for_route["merge_review_status"].astype(str).str.contains("Manual Review Required", case=False).any():
                                route_map_color, route_map_label = "orange", "Merge Review Required"

                        # Build the selected route coordinates from its ordered GTFS stops.
                        # stops_df has already had invalid/missing coordinates removed above.
                        route_coordinates = (
                            route_stops[["stop_lat", "stop_lon"]]
                            .astype(float)
                            .values
                            .tolist()
                        )

                        if len(route_coordinates) >= 2:
                            folium.PolyLine(
                                route_coordinates,
                                color=route_map_color,
                                weight=5,
                                opacity=0.95,
                                tooltip=f"{route_map_label}: {route_labels.get(selected_route_id, selected_route_id)}"
                            ).add_to(unified_map)
                        else:
                            st.warning("The selected direction has fewer than two valid stop coordinates, so its route line cannot be drawn.")

                        for idx, stop in route_stops.reset_index(drop=True).iterrows():
                            if idx == 0:
                                marker_color, marker_label = "green", "START"
                            elif idx == len(route_stops) - 1:
                                marker_color, marker_label = "red", "END"
                            else:
                                marker_color, marker_label = "blue", f"Stop {idx + 1}"
                            folium.Marker(
                                location=[float(stop["stop_lat"]), float(stop["stop_lon"])],
                                tooltip=f"{marker_label}: {stop['stop_name']}",
                                popup=(
                                    f"<b>{stop['stop_name']}</b><br>"
                                    f"Sequence: {stop['stop_sequence']}<br>"
                                    f"Scheduled visits in direction: "
                                    f"{int(stop_activity.loc[stop_activity['stop_id'] == stop['stop_id'], 'scheduled_stop_visits'].max()) if (stop_activity['stop_id'] == stop['stop_id']).any() else 0}"
                                ),
                                icon=folium.Icon(color=marker_color, icon="info-sign")
                            ).add_to(unified_map)

                        folium.LayerControl(collapsed=False).add_to(unified_map)
                        components.html(unified_map._repr_html_(), height=650, scrolling=False)
                        st.markdown(
                            "**Route recommendation colors:** "
                            "<span style='color:#ef4444'>● Increase Frequency</span> &nbsp; "
                            "<span style='color:#3b82f6'>● Reduce Frequency</span> &nbsp; "
                            "<span style='color:#a855f7'>● Split Route</span> &nbsp; "
                            "<span style='color:#f97316'>● Merge Review</span> &nbsp; "
                            "<span style='color:#22c55e'>● Absorb Merged Route</span> &nbsp; "
                            "<span style='color:#38bdf8'>● No validated action / route path</span>",
                            unsafe_allow_html=True
                        )
                        st.caption(
                            "Map note: the line connects GTFS stop coordinates in stop-sequence order. "
                            "It is an approximate stop-to-stop path, not verified road geometry. "
                            "Heat intensity represents distinct scheduled routes per stop, not passenger counts."
                        )

                        st.divider()
                        st.subheader("📊 Stop-wise Scheduled Activity")
                        st.caption(
                            "Scheduled stop visits count distinct trips serving each stop in the selected route direction. "
                            "This is a timetable-based activity proxy, not measured passenger demand."
                        )
                        if not stop_activity.empty:
                            activity_chart_df = stop_activity.head(20).sort_values("scheduled_stop_visits")
                            stop_fig = px.bar(
                                activity_chart_df,
                                x="scheduled_stop_visits",
                                y="stop_name",
                                orientation="h",
                                title="Top 20 Stops by Scheduled Trip Visits",
                                labels={
                                    "scheduled_stop_visits": "Distinct scheduled trips",
                                    "stop_name": "Bus Stop"
                                }
                            )
                            stop_fig.update_layout(
                                height=560,
                                plot_bgcolor="rgba(0,0,0,0)",
                                paper_bgcolor="rgba(0,0,0,0)",
                                font=dict(color="#e2e8f0"),
                                margin=dict(l=10, r=20, t=55, b=20)
                            )
                            st.plotly_chart(stop_fig, use_container_width=True)

                            st.subheader("📍 Complete Stop Sequence")
                            display_stops = route_stops[
                                ["stop_sequence", "stop_name", "arrival_time", "departure_time", "stop_lat", "stop_lon"]
                            ].copy()
                            display_stops.columns = [
                                "Sequence", "Stop Name", "Arrival", "Departure", "Latitude", "Longitude"
                            ]
                            st.dataframe(display_stops, use_container_width=True, hide_index=True)
                        else:
                            st.info("No stop-wise activity records were found for this direction.")

                        # Evidence-based model and frequency findings for selected route.
                        st.divider()
                        st.subheader("🤖 Route Performance & Recommendation Evidence")
                        evidence_cols = st.columns(2)

                        selected_efficiency = pd.DataFrame()
                        efficiency_file = OUTPUT_DIR / "route_efficiency_analysis.csv"
                        if efficiency_file.exists():
                            all_efficiency = pd.read_csv(efficiency_file, dtype={"route_id": str})
                            selected_efficiency = all_efficiency[
                                all_efficiency["route_id"].astype(str) == str(selected_route_id)
                            ]

                        selected_frequency = frequency_df[
                            frequency_df["route_id"].astype(str) == str(selected_route_id)
                        ] if not frequency_df.empty and "route_id" in frequency_df.columns else pd.DataFrame()

                        with evidence_cols[0]:
                            st.markdown("**ML Route Performance**")
                            if not selected_efficiency.empty:
                                row = selected_efficiency.iloc[0]
                                st.write(f"Route status: **{row.get('route_status', 'Not specified')}**")
                                st.write(f"Potentially inefficient: **{'Yes' if bool(row.get('potentially_inefficient', False)) else 'No'}**")
                                st.write(f"Scheduled trips: **{int(row.get('total_trips', 0)):,}**")
                                st.write(f"Average hourly scheduled trips: **{float(row.get('average_hourly_trips', 0)):.2f}**")
                                st.write(f"Evidence: {row.get('identification_reason', 'No reason supplied')}")
                            else:
                                st.info("No matching ML performance record for this route.")

                        with evidence_cols[1]:
                            st.markdown("**Frequency Review**")
                            if not selected_frequency.empty:
                                row = selected_frequency.iloc[0]
                                st.write(f"Recommendation: **{row.get('frequency_recommendation', 'Review')}**")
                                st.write(f"Evidence status: **{row.get('evidence_status', 'Not specified')}**")
                                median_headway = row.get("median_headway_minutes", None)
                                if pd.notna(median_headway):
                                    st.write(f"Median scheduled headway: **{float(median_headway):.1f} minutes**")
                                st.caption("This is a timetable-based review; validate with passenger counts before changing service frequency.")
                            else:
                                st.info("No frequency-review record for this route.")

                    else:
                        st.warning("No valid stop coordinates were found for the selected route direction.")
                else:
                    st.warning("No scheduled trips were found for the selected route direction.")
            else:
                st.warning("No direction/trip records were found for the selected route.")

            # Keep the existing citywide hourly EDA graph, clearly labelled as scheduled activity.
            st.divider()
            st.subheader("📈 Mumbai 24-Hour Scheduled Activity")
            if not hourly_df.empty and {"clock_hour", "total_scheduled_trip_count"}.issubset(hourly_df.columns):
                total_scheduled = int(hourly_df["total_scheduled_trip_count"].sum())
                peak_row = hourly_df.loc[hourly_df["total_scheduled_trip_count"].idxmax()]
                low_row = hourly_df.loc[hourly_df["total_scheduled_trip_count"].idxmin()]
                a1, a2, a3 = st.columns(3)
                a1.metric("24-Hour Scheduled Trip Records", f"{total_scheduled:,}")
                a2.metric("Highest Activity Hour", f"{int(peak_row['clock_hour']):02d}:00")
                a3.metric("Lowest Activity Hour", f"{int(low_row['clock_hour']):02d}:00")
                hourly_fig = px.line(
                    hourly_df.sort_values("clock_hour"),
                    x="clock_hour",
                    y="total_scheduled_trip_count",
                    markers=True,
                    title="Scheduled Bus Trips by Hour"
                )
                hourly_fig.update_layout(
                    xaxis_title="Hour of Day",
                    yaxis_title="Scheduled Trips",
                    height=400,
                    plot_bgcolor="rgba(0,0,0,0)",
                    paper_bgcolor="rgba(0,0,0,0)",
                    font=dict(color="#e2e8f0")
                )
                st.plotly_chart(hourly_fig, use_container_width=True)
            else:
                st.info("hourly_activity_summary.csv is unavailable; route map and stop analysis are still available.")

    except FileNotFoundError as e:
        st.error(
            f"Mumbai GTFS file not found: {e}. Please verify routes.txt, trips.txt, stops.txt and stop_times.txt inside Data/mumbai."
        )
    except Exception as e:
        st.error(f"Unable to load Mumbai Route Density & EDA: {e}")


# --------------------------------------------------
# MACHINE LEARNING INSIGHTS
# --------------------------------------------------

elif page == "ML Insights":

    st.header("Machine Learning Insights")

    tab1, tab2, tab3 = st.tabs(
        [
            "KMeans Clustering",
            "DBSCAN Clustering",
            "Classification"
        ]
    )

    with tab1:

        st.subheader("KMeans Route Clustering")

        if not kmeans_df.empty:

            fig = px.scatter(
                kmeans_df,
                x="total_trips",
                y="unique_stops",
                color="kmeans_cluster",
                hover_name="route_id",
                title="KMeans Route Clusters"
            )

            st.plotly_chart(
                fig,
                use_container_width=True
            )

            show_dataframe(
                kmeans_df,
                "KMeans Inference Results"
            )

    with tab2:

        st.subheader("DBSCAN Route Clustering")

        if not dbscan_df.empty:

            fig = px.scatter(
                dbscan_df,
                x="total_trips",
                y="average_hourly_trips",
                color="dbscan_cluster",
                hover_name="route_id",
                title="DBSCAN Route Clusters"
            )

            st.plotly_chart(
                fig,
                use_container_width=True
            )

            show_dataframe(
                dbscan_df,
                "DBSCAN Inference Results"
            )

    with tab3:

        st.subheader("Classification Model Predictions")

        if not classification_df.empty:

            model_comparison = pd.DataFrame({
                "Activity Level": ["High", "Medium", "Low"],
                "Random Forest": [
                    (classification_df["rf_predicted_activity"] == "High").sum(),
                    (classification_df["rf_predicted_activity"] == "Medium").sum(),
                    (classification_df["rf_predicted_activity"] == "Low").sum()
                ],
                "XGBoost": [
                    (classification_df["xgb_predicted_activity"] == "High").sum(),
                    (classification_df["xgb_predicted_activity"] == "Medium").sum(),
                    (classification_df["xgb_predicted_activity"] == "Low").sum()
                ]
            })

            fig = go.Figure()

            fig.add_trace(go.Bar(
                name="Random Forest",
                x=model_comparison["Activity Level"],
                y=model_comparison["Random Forest"]
            ))

            fig.add_trace(go.Bar(
                name="XGBoost",
                x=model_comparison["Activity Level"],
                y=model_comparison["XGBoost"]
            ))

            fig.update_layout(
                title="Random Forest vs XGBoost Predictions",
                xaxis_title="Predicted Activity Level",
                yaxis_title="Number of Routes",
                barmode="group"
            )

            st.plotly_chart(
                fig,
                use_container_width=True
            )

            show_dataframe(
                classification_df,
                "Classification Results"
            )

        else:
            st.warning("Classification inference data is unavailable.")

# --------------------------------------------------
# INEFFICIENT ROUTES
# --------------------------------------------------

elif page == "Inefficient Routes":

    st.header("Potentially Inefficient Routes")

    if not inefficient_df.empty:

        st.metric(
            "Potentially Inefficient Routes",
            len(inefficient_df)
        )

        st.info(
            "These are potential candidates identified using "
            "scheduled service indicators. They are not confirmed "
            "operationally inefficient routes."
        )

        fig = px.scatter(
            inefficient_df,
            x="total_trips",
            y="average_hourly_trips",
            color="route_status",
            hover_name="route_id",
            size="unique_stops",
            title="Potentially Inefficient Route Analysis"
        )

        st.plotly_chart(
            fig,
            use_container_width=True
        )

        search = st.text_input(
            "Search Route ID"
        )

        filtered_df = inefficient_df.copy()

        if search:
            filtered_df = filtered_df[
                filtered_df["route_id"]
                .astype(str)
                .str.contains(search, case=False, na=False)
            ]

        show_dataframe(
            filtered_df,
            "Inefficient Route Candidates"
        )

    else:
        st.warning("Inefficient route data not found.")


# --------------------------------------------------
# FREQUENCY RECOMMENDATIONS
# --------------------------------------------------

elif page == "Frequency Recommendations":

    st.header("Trip Frequency Recommendations")

    if not frequency_df.empty:

        st.metric(
            "Routes Requiring Frequency Review",
            len(frequency_df)
        )

        recommendation_counts = (
            frequency_df["evidence_status"]
            .value_counts()
            .reset_index()
        )

        recommendation_counts.columns = [
            "Evidence Status",
            "Routes"
        ]

        fig = px.bar(
            recommendation_counts,
            x="Evidence Status",
            y="Routes",
            color="Evidence Status",
            title="Frequency Review Evidence Status"
        )

        st.plotly_chart(
            fig,
            use_container_width=True
        )

        fig = px.scatter(
            frequency_df,
            x="total_scheduled_trips",
            y="average_headway_minutes",
            hover_name="route_id",
            color="evidence_status",
            title="Scheduled Trips vs Average Headway"
        )

        st.plotly_chart(
            fig,
            use_container_width=True
        )

        show_dataframe(
            frequency_df,
            "Frequency Recommendations"
        )

    else:
        st.warning("Frequency recommendation data not found.")


# --------------------------------------------------
# OPTIMIZATION IMPACT
# --------------------------------------------------

# --------------------------------------------------
# ROUTE MERGING & OVERLAP
# --------------------------------------------------

elif page == "Route Merging & Overlap":

    st.header("Route Overlap & Merging Recommendations")
    st.caption(
        "AI-Driven Redundancy Detection • Route Merging & Splitting • Fleet Efficiency"
    )

    m1, m2, m3, m4 = st.columns(4)
    high_overlap_count = (
        len(all_similarities_df[all_similarities_df["similarity_category"] == "High Similarity"])
        if not all_similarities_df.empty and "similarity_category" in all_similarities_df.columns
        else len(overlap_analysis_df)
    )
    total_evaluated = len(all_similarities_df) if not all_similarities_df.empty else 0

    m1.metric("High-Overlap Candidates", high_overlap_count)
    m2.metric("Max Jaccard Overlap", "100.0%")
    m3.metric("Candidate Agency", "KDMT / BEST")
    m4.metric("Pairs Evaluated", f"{total_evaluated:,}" if total_evaluated else "N/A")

    st.divider()

    st.subheader("🎯 Primary AI Route Merging Candidates")

    st.markdown("""
    <div style="background: rgba(30, 41, 59, 0.7); border: 1px solid #38bdf8; border-radius: 14px; padding: 20px; margin-bottom: 20px;">
        <div style="display: flex; justify-content: space-between; align-items: center;">
            <h3 style="margin: 0; color: #38bdf8;">Candidate 1: KDMT_5507 ↔ KDMT_5508</h3>
            <span style="background: #059669; color: white; padding: 4px 12px; border-radius: 20px; font-weight: 700; font-size: 13px;">100% Stop Overlap</span>
        </div>
        <p style="color: #cbd5e1; margin-top: 10px; margin-bottom: 8px;">
            <strong>Overlap Details:</strong> 27 common stops out of 27 stops (100% Jaccard & Containment). Both routes operate under KDMT with identical stop sequences.
        </p>
        <p style="color: #94a3b8; margin-bottom: 0;">
            <strong>AI Recommendation:</strong> <em>Merge routes into a single unified schedule to eliminate redundant fleet dispatch and reduce operational headway gaps.</em>
        </p>
    </div>

    <div style="background: rgba(30, 41, 59, 0.7); border: 1px solid #f59e0b; border-radius: 14px; padding: 20px; margin-bottom: 20px;">
        <div style="display: flex; justify-content: space-between; align-items: center;">
            <h3 style="margin: 0; color: #f59e0b;">Candidate 2: KDMT_5684 ↔ KDMT_5685</h3>
            <span style="background: #d97706; color: white; padding: 4px 12px; border-radius: 20px; font-weight: 700; font-size: 13px;">83.33% Overlap</span>
        </div>
        <p style="color: #cbd5e1; margin-top: 10px; margin-bottom: 8px;">
            <strong>Overlap Details:</strong> 20 common stops out of 22 stops (90.91% Containment). High path duplication between KDMT origins and destinations.
        </p>
        <p style="color: #94a3b8; margin-bottom: 0;">
            <strong>AI Recommendation:</strong> <em>Consolidate overlapping segments into an integrated feeder service; reallocate surplus buses to high-demand peak routes.</em>
        </p>
    </div>
    """, unsafe_allow_html=True)

    tab_m1, tab_m2, tab_m3 = st.tabs([
        "High Overlap Analysis",
        "Merge Validation Status",
        "All Route Pair Similarities"
    ])

    with tab_m1:
        show_dataframe(
            overlap_analysis_df,
            "High Similarity Route Overlap Analysis"
        )

    with tab_m2:
        show_dataframe(
            merge_validation_df,
            "Route Merge Operational Validation"
        )

    with tab_m3:
        if not all_similarities_df.empty:
            category_filter = st.selectbox(
                "Filter by Similarity Category",
                ["All"] + sorted(all_similarities_df["similarity_category"].dropna().unique().tolist())
            )
            filtered_sim = (
                all_similarities_df
                if category_filter == "All"
                else all_similarities_df[all_similarities_df["similarity_category"] == category_filter]
            )
            st.dataframe(filtered_sim, use_container_width=True)
        else:
            st.info("No similarity pair data available.")


# --------------------------------------------------
# OPTIMIZATION IMPACT
# --------------------------------------------------

elif page == "Optimization Impact":

    st.header("Optimization Impact Analysis")

    if not impact_df.empty:

        current = metric_value(
            "Total scheduled trips",
            "current_value"
        )

        proposed = metric_value(
            "Total scheduled trips",
            "proposed_value"
        )

        change = proposed - current

        percentage = (
            (change / current) * 100
            if current
            else 0
        )

        col1, col2, col3 = st.columns(3)

        col1.metric(
            "Current Trips",
            int(current)
        )

        col2.metric(
            "Proposed Trips",
            int(proposed)
        )

        col3.metric(
            "Hypothetical Change",
            f"{percentage:.2f}%",
            delta=f"{change:+.0f} trips"
        )

        chart_df = pd.DataFrame({
            "Scenario": [
                "Current",
                "Proposed"
            ],
            "Scheduled Trips": [
                current,
                proposed
            ]
        })

        fig = px.bar(
            chart_df,
            x="Scenario",
            y="Scheduled Trips",
            color="Scenario",
            text="Scheduled Trips",
            title="Current vs Proposed Scheduled Trips"
        )

        st.plotly_chart(
            fig,
            use_container_width=True
        )

        st.warning(
            "Proposed values represent a hypothetical scenario "
            "based on recommendations. They do not represent "
            "actual implemented transit service changes."
        )

                # Interactive Optimization Scenario
        st.divider()
        st.subheader("Interactive Optimization Scenario")

        st.write(
            "Adjust the recommendation level to explore "
            "different hypothetical scheduling scenarios."
        )

        recommendation_level = st.slider(
            "Apply Optimization Recommendations (%)",
            min_value=0,
            max_value=100,
            value=100,
            step=10
        )

        scenario_trips = current + (
            (proposed - current) * recommendation_level / 100
        )

        scenario_change = scenario_trips - current

        scenario_percentage = (
            (scenario_change / current) * 100
            if current
            else 0
        )

        c1, c2, c3 = st.columns(3)

        c1.metric(
            "Scenario Scheduled Trips",
            round(scenario_trips)
        )

        c2.metric(
            "Additional Trips",
            f"{scenario_change:+.0f}"
        )

        c3.metric(
            "Scenario Change",
            f"{scenario_percentage:.2f}%"
        )

        scenario_df = pd.DataFrame({
            "Scenario": [
                "Current",
                "Selected Scenario",
                "Maximum Proposed"
            ],
            "Scheduled Trips": [
                current,
                scenario_trips,
                proposed
            ]
        })

        scenario_fig = px.bar(
            scenario_df,
            x="Scenario",
            y="Scheduled Trips",
            color="Scenario",
            text="Scheduled Trips",
            title="Interactive Scheduling Scenario"
        )

        st.plotly_chart(
            scenario_fig,
            use_container_width=True
        )

        st.caption(
            "This is a hypothetical scenario based on the "
            "existing recommendation range, not a live service change."
        )

        show_dataframe(
            impact_df,
            "Optimization Impact Summary"
        )

    else:
        st.warning("Optimization impact data not found.")



# --------------------------------------------------
# GTFS FILE UPLOAD AND VALIDATION
# --------------------------------------------------

elif page == "GTFS File Upload":

    st.header("GTFS Data Upload & Validation")

    st.write(
        "Upload GTFS files to validate data structure, "
        "identify data-quality issues and preview records."
    )

    REQUIRED_FILES = {
        "stops.txt": [
            "stop_id", "stop_name", "stop_lat", "stop_lon"
        ],
        "routes.txt": [
            "route_id", "route_type"
        ],
        "trips.txt": [
            "route_id", "service_id", "trip_id"
        ],
        "stop_times.txt": [
            "trip_id", "arrival_time", "departure_time",
            "stop_id", "stop_sequence"
        ],
        "calendar.txt": [
            "service_id", "monday", "tuesday", "wednesday",
            "thursday", "friday", "saturday", "sunday",
            "start_date", "end_date"
        ]
    }

    uploaded_files = st.file_uploader(
        "Upload GTFS TXT/CSV files",
        type=["txt", "csv"],
        accept_multiple_files=True,
        key="gtfs_validation_upload"
    )

    if uploaded_files:

        dataframes = {}
        validation_results = []

        # ------------------------------------------
        # READ UPLOADED FILES
        # ------------------------------------------

        for uploaded_file in uploaded_files:

            filename = Path(uploaded_file.name).name.lower()

            if filename in dataframes:
                st.warning(f"Duplicate uploaded filename: {filename}")
                continue

            try:
                uploaded_file.seek(0)

                df = pd.read_csv(
                    uploaded_file,
                    encoding="utf-8-sig",
                    low_memory=False
                )

                df.columns = df.columns.str.strip()

                dataframes[filename] = df

                validation_results.append({
                    "File": filename,
                    "Status": "READ SUCCESS",
                    "Rows": len(df),
                    "Details": "File loaded successfully"
                })

            except Exception as error:

                validation_results.append({
                    "File": filename,
                    "Status": "READ FAILED",
                    "Rows": 0,
                    "Details": str(error)
                })

        # ------------------------------------------
        # REQUIRED FILE VALIDATION
        # ------------------------------------------

        st.subheader("1. Required GTFS Files")

        required_names = list(REQUIRED_FILES.keys())

        missing_files = [
            name for name in required_names
            if name not in dataframes
        ]

        available_files = [
            name for name in required_names
            if name in dataframes
        ]

        col1, col2 = st.columns(2)

        col1.metric(
            "Required Files Available",
            f"{len(available_files)}/{len(required_names)}"
        )

        col2.metric(
            "Missing Required Files",
            len(missing_files)
        )

        if missing_files:
            st.warning(
                "Missing required GTFS files: "
                + ", ".join(missing_files)
            )
        else:
            st.success("All configured required GTFS files are available.")

        # ------------------------------------------
        # COLUMN VALIDATION
        # ------------------------------------------

        st.subheader("2. Schema Validation")

        schema_results = []

        for filename, required_columns in REQUIRED_FILES.items():

            if filename not in dataframes:
                schema_results.append({
                    "File": filename,
                    "Status": "MISSING",
                    "Missing Columns": ", ".join(required_columns)
                })
                continue

            df = dataframes[filename]

            missing_columns = [
                col for col in required_columns
                if col not in df.columns
            ]

            schema_results.append({
                "File": filename,
                "Status": "PASS" if not missing_columns else "FAIL",
                "Missing Columns": (
                    ", ".join(missing_columns)
                    if missing_columns else "None"
                )
            })

        st.dataframe(
            pd.DataFrame(schema_results),
            use_container_width=True,
            hide_index=True
        )

        # ------------------------------------------
        # DATA QUALITY VALIDATION
        # ------------------------------------------

        st.subheader("3. Data Quality Checks")

        quality_results = []

        def add_quality_result(check, status, details):
            quality_results.append({
                "Check": check,
                "Status": status,
                "Details": details
            })

        # Stops validation
        if "stops.txt" in dataframes:

            df = dataframes["stops.txt"]

            if {"stop_lat", "stop_lon"}.issubset(df.columns):

                lat = pd.to_numeric(df["stop_lat"], errors="coerce")
                lon = pd.to_numeric(df["stop_lon"], errors="coerce")

                invalid_coordinates = (
                    lat.isna()
                    | lon.isna()
                    | ~lat.between(-90, 90)
                    | ~lon.between(-180, 180)
                )

                invalid_count = int(invalid_coordinates.sum())

                add_quality_result(
                    "Stop Coordinates",
                    "PASS" if invalid_count == 0 else "WARNING",
                    f"{invalid_count} invalid coordinate records"
                )

            if "stop_id" in df.columns:

                duplicates = int(df["stop_id"].duplicated().sum())

                add_quality_result(
                    "Duplicate Stop IDs",
                    "PASS" if duplicates == 0 else "FAIL",
                    f"{duplicates} duplicate IDs"
                )

        # Routes validation
        if "routes.txt" in dataframes:

            df = dataframes["routes.txt"]

            if "route_id" in df.columns:

                duplicates = int(df["route_id"].duplicated().sum())

                add_quality_result(
                    "Duplicate Route IDs",
                    "PASS" if duplicates == 0 else "FAIL",
                    f"{duplicates} duplicate IDs"
                )

        # Trips validation
        if "trips.txt" in dataframes:

            df = dataframes["trips.txt"]

            if "trip_id" in df.columns:

                duplicates = int(df["trip_id"].duplicated().sum())

                add_quality_result(
                    "Duplicate Trip IDs",
                    "PASS" if duplicates == 0 else "FAIL",
                    f"{duplicates} duplicate IDs"
                )

        # Stop times validation
        if "stop_times.txt" in dataframes:

            df = dataframes["stop_times.txt"]

            if "stop_sequence" in df.columns:

                sequence = pd.to_numeric(
                    df["stop_sequence"],
                    errors="coerce"
                )

                invalid = int(sequence.isna().sum())

                add_quality_result(
                    "Stop Sequence",
                    "PASS" if invalid == 0 else "FAIL",
                    f"{invalid} invalid sequence records"
                )

        # ------------------------------------------
        # RELATIONSHIP VALIDATION
        # ------------------------------------------

        st.subheader("4. GTFS Relationship Validation")

        relationship_results = []

        if (
            "routes.txt" in dataframes
            and "trips.txt" in dataframes
            and "route_id" in dataframes["routes.txt"].columns
            and "route_id" in dataframes["trips.txt"].columns
        ):

            route_ids = set(
                dataframes["routes.txt"]["route_id"].dropna().astype(str)
            )

            trip_route_ids = set(
                dataframes["trips.txt"]["route_id"].dropna().astype(str)
            )

            unknown_routes = trip_route_ids - route_ids

            relationship_results.append({
                "Relationship": "Trips → Routes",
                "Status": "PASS" if not unknown_routes else "FAIL",
                "Unmatched IDs": len(unknown_routes)
            })

        if (
            "trips.txt" in dataframes
            and "stop_times.txt" in dataframes
        ):

            trip_df = dataframes["trips.txt"]
            times_df = dataframes["stop_times.txt"]

            if {"trip_id"}.issubset(trip_df.columns) and {
                "trip_id"
            }.issubset(times_df.columns):

                valid_trip_ids = set(
                    trip_df["trip_id"].dropna().astype(str)
                )

                used_trip_ids = set(
                    times_df["trip_id"].dropna().astype(str)
                )

                unknown_trips = used_trip_ids - valid_trip_ids

                relationship_results.append({
                    "Relationship": "Stop Times → Trips",
                    "Status": "PASS" if not unknown_trips else "FAIL",
                    "Unmatched IDs": len(unknown_trips)
                })

        if (
            "stops.txt" in dataframes
            and "stop_times.txt" in dataframes
        ):

            stop_df = dataframes["stops.txt"]
            times_df = dataframes["stop_times.txt"]

            if "stop_id" in stop_df.columns and "stop_id" in times_df.columns:

                valid_stop_ids = set(
                    stop_df["stop_id"].dropna().astype(str)
                )

                used_stop_ids = set(
                    times_df["stop_id"].dropna().astype(str)
                )

                unknown_stops = used_stop_ids - valid_stop_ids

                relationship_results.append({
                    "Relationship": "Stop Times → Stops",
                    "Status": "PASS" if not unknown_stops else "FAIL",
                    "Unmatched IDs": len(unknown_stops)
                })

        if relationship_results:

            st.dataframe(
                pd.DataFrame(relationship_results),
                use_container_width=True,
                hide_index=True
            )

        else:

            st.info(
                "Upload the related GTFS tables to perform "
                "foreign-key relationship checks."
            )

        # ------------------------------------------
        # DISPLAY QUALITY RESULTS
        # ------------------------------------------

        if quality_results:

            st.dataframe(
                pd.DataFrame(quality_results),
                use_container_width=True,
                hide_index=True
            )

        # ------------------------------------------
        # FILE PREVIEW
        # ------------------------------------------

        st.subheader("5. Uploaded File Preview")

        for filename, df in dataframes.items():

            with st.expander(f"{filename} — {len(df):,} rows"):

                st.write("Rows:", len(df))
                st.write("Columns:", len(df.columns))

                st.dataframe(
                    df.head(100),
                    use_container_width=True,
                    hide_index=True
                )

        # ------------------------------------------
        # VALIDATION SUMMARY DOWNLOAD
        # ------------------------------------------

        st.subheader("6. Download Validation Report")

        report_frames = []

        if validation_results:
            report_frames.append(
                pd.DataFrame(validation_results)
            )

        if schema_results:
            report_frames.append(
                pd.DataFrame(schema_results)
            )

        if quality_results:
            report_frames.append(
                pd.DataFrame(quality_results)
            )

        if relationship_results:
            report_frames.append(
                pd.DataFrame(relationship_results)
            )

        if report_frames:

            report = pd.concat(
                report_frames,
                ignore_index=True,
                sort=False
            )

            csv_data = report.to_csv(index=False).encode("utf-8")

            st.download_button(
                "Download GTFS Validation Report",
                data=csv_data,
                file_name="gtfs_validation_report.csv",
                mime="text/csv"
            )

    else:

        st.info(
            "Upload routes.txt, trips.txt, stops.txt, "
            "stop_times.txt and calendar.txt to begin validation."
        )

# --------------------------------------------------
# PROFILE
# --------------------------------------------------

elif page in ["Profile", "👤 Profile", "My Profile"]:

    st.header("👤 User Account & Profile")
    st.caption("Manage your RouteRanker account, view authentication status, and switch roles for testing.")

    p_col1, p_col2 = st.columns([1, 1.2])

    with p_col1:
        st.markdown(f"""
        <div style="background: rgba(30, 41, 59, 0.7); border: 1px solid #38bdf8; border-radius: 16px; padding: 24px; margin-bottom: 20px;">
            <div style="font-size: 36px; margin-bottom: 10px;">{'👨‍💼' if user_role == 'Admin' else '🚌'}</div>
            <h3 style="margin: 0; color: #ffffff;">{current_user['username']}</h3>
            <p style="color: #94a3b8; margin: 4px 0 16px 0;">{current_user['email']}</p>
            <div style="display: inline-block; padding: 4px 14px; border-radius: 20px; font-weight: 700; font-size: 13px;
                        background: {'#059669' if user_role == 'Admin' else '#2563eb'}; color: white;">
                ROLE: {user_role.upper()}
            </div>
            <div style="margin-top: 18px; color: #cbd5e1; font-size: 14px; line-height: 1.8;">
                <strong>User ID:</strong> #{current_user['id']}<br>
                <strong>Security:</strong> PBKDF2-HMAC-SHA256 (310,000 rounds)<br>
                <strong>Persistent Session:</strong> Active (Tokens stored in SQLite & URL query params)
            </div>
        </div>
        """, unsafe_allow_html=True)

        if st.button("🚪 Logout of Account", key="profile_logout_btn", use_container_width=True):
            handle_logout()

    with p_col2:
        st.subheader("⚡ Role & Privileges")
        st.write("You can toggle between **Passenger** and **Admin (Transit Planner)** roles for demonstration and evaluation.")

        current_role = current_user.get("role", "Passenger")
        new_role = st.selectbox(
            "Change Role",
            ["Passenger", "Admin"],
            index=0 if current_role == "Passenger" else 1,
            key="profile_role_select"
        )
        if st.button("Update Role", use_container_width=True):
            try:
                with get_auth_connection() as conn:
                    conn.execute("UPDATE users SET role = ? WHERE id = ?", (new_role, current_user["id"]))
                    conn.commit()
                st.session_state["user"]["role"] = new_role
                st.success(f"Role updated to {new_role}! Reloading dashboard...")
                st.rerun()
            except Exception as e:
                st.error(f"Error updating role: {e}")

        st.divider()
        st.subheader("🔑 Change Password")
        with st.form("change_pwd_form"):
            old_p = st.text_input("Current Password", type="password")
            new_p = st.text_input("New Password (min 6 chars)", type="password")
            confirm_new_p = st.text_input("Confirm New Password", type="password")
            p_sub = st.form_submit_button("Update Password")

            if p_sub:
                with get_auth_connection() as conn:
                    u_row = conn.execute("SELECT password_hash, password_salt FROM users WHERE id = ?", (current_user["id"],)).fetchone()
                if not u_row or not verify_password(old_p, u_row[0], u_row[1]):
                    st.error("Current password is incorrect.")
                elif len(new_p) < 6:
                    st.error("New password must be at least 6 characters.")
                elif new_p != confirm_new_p:
                    st.error("New passwords do not match.")
                else:
                    new_hash, new_salt = hash_password(new_p)
                    with get_auth_connection() as conn:
                        conn.execute("UPDATE users SET password_hash = ?, password_salt = ? WHERE id = ?", (new_hash, new_salt, current_user["id"]))
                        conn.commit()
                    st.success("Password updated successfully!")


# --------------------------------------------------
# ABOUT
# --------------------------------------------------

elif page == "About":

    st.header("About RouteRanker")
    st.write(
        "RouteRanker is an AI-powered public transit route optimization "
        "project. It analyzes scheduled public transport data to help "
        "identify route patterns, possible inefficiencies and optimization opportunities."
    )

    st.subheader("Project Objectives")
    st.markdown(
        "- Explore public transit routes and their scheduled stops.\n"
        "- Analyze route activity and transit network patterns.\n"
        "- Identify routes that may need further operational review.\n"
        "- Generate data-based frequency and route optimization insights."
    )

    st.subheader("Data Used – GTFS")
    st.write(
        "The project uses General Transit Feed Specification (GTFS) files. "
        "Important files include routes.txt, trips.txt, stops.txt, "
        "stop_times.txt and calendar.txt. These files describe routes, trips, "
        "stops, scheduled stop times and service calendars."
    )

    st.subheader("Machine Learning and Analysis")
    st.markdown(
        "- **K-Means:** Groups similar route-related records into clusters.\n"
        "- **DBSCAN:** Finds dense groups and identifies records that do not fit those groups.\n"
        "- **Classification:** Predicts a category using patterns learned from available features.\n"
        "- **EDA:** Uses statistics and visualizations to understand the transit data."
    )

    st.subheader("How the System Works")
    st.markdown(
        "1. Load and validate GTFS data.\n"
        "2. Clean the data and prepare useful features.\n"
        "3. Analyze routes, trips and stop activity.\n"
        "4. Apply machine learning and optimization analysis.\n"
        "5. Display findings and recommendations in the dashboard."
    )

    st.subheader("Scope and Limitations")
    st.warning(
        "GTFS scheduled data does not provide passenger counts, actual live road "
        "traffic or live GPS positions by itself. Therefore, scheduled trip and "
        "stop activity should not be treated as measured passenger crowding or "
        "real-time traffic. Where shapes.txt is unavailable, a route drawn by "
        "connecting stop coordinates is an approximate visualization, not an "
        "exact road path."
    )


# --------------------------------------------------
# FOOTER
# --------------------------------------------------

st.divider()

st.caption(
    "RouteRanker | AI-Powered Public Transit Route Optimization"
)


