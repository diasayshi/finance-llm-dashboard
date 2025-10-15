# dashboarding.py — Finance Project: LLM Analysis Dashboard (Snowflake-connected)
import os
import json
import streamlit as st
import snowflake.connector

# -------------------------------
# Page Configuration
# -------------------------------
st.set_page_config(
    page_title="Finance Project | LLM Analysis Dashboard",
    page_icon="🤖",
    layout="wide",
    initial_sidebar_state="collapsed",
)

# -------------------------------
# Custom Styling (CSS)
# -------------------------------
st.markdown("""
<style>
    /* General Styles & Animated Background */
    @keyframes gradient {
        0% { background-position: 0% 50%; }
        50% { background-position: 100% 50%; }
        100% { background-position: 0% 50%; }
    }
    .stApp {
        background: linear-gradient(-45deg, #0f172a, #1e293b, #1e3a8a, #312e81);
        background-size: 400% 400%;
        animation: gradient 15s ease infinite;
        color: #e2e8f0; /* Default text color for the app */
    }

    /* Title Styling */
    h1, h3, h5 { color: #ffffff; }
    h1 {
        font-size: 3rem; font-weight: bold; text-align: center;
        background: -webkit-linear-gradient(45deg, #34d399, #60a5fa, #a78bfa);
        -webkit-background-clip: text; -webkit-text-fill-color: transparent;
    }
    
    label, .st-emotion-cache-1y4p8pa {
        color: #c7d2fe !important;
        font-weight: bold;
    }
    
    /* Text inside info/warning/success boxes */
    [data-testid="stInfo"], [data-testid="stWarning"], [data-testid="stSuccess"] {
        background-color: rgba(30, 41, 59, 0.8);
        border-left: 5px solid #60a5fa;
    }
    [data-testid="stInfo"] *, [data-testid="stWarning"] *, [data-testid="stSuccess"] * {
        color: #ffffff !important; /* Force all nested elements to be PURE WHITE */
        font-size: 1.05em;
    }
    [data-testid="stWarning"] { border-left-color: #facc15; }
    [data-testid="stSuccess"] { border-left-color: #34d399; }

    /* Button Styling */
    .stButton>button {
        background-image: linear-gradient(to right, #14b8a6 0%, #06b6d4 51%, #3b82f6 100%);
        background-size: 200% auto; color: white; border-radius: 10px;
        border: none; padding: 12px 25px; font-weight: bold; transition: 0.5s;
        box-shadow: 0 0 15px rgba(0,0,0,0.5);
    }
    .stButton>button:hover {
        background-position: right center; box-shadow: 0 0 20px #14b8a6;
        transform: translateY(-2px);
    }
    
    /* Main Search Container */
    .main-container {
        background-color: rgba(15, 23, 42, 0.7);
        border: 1px solid rgba(255, 255, 255, 0.1); padding: 2rem;
        border-radius: 15px; backdrop-filter: blur(10px);
        box-shadow: 0 8px 32px 0 rgba(0, 0, 0, 0.37);
        margin-bottom: 2rem;
    }
    
    /* Individual Result Card */
    .result-card {
        background-color: #1e293b; border: 1px solid #334155;
        padding: 1.5rem; border-radius: 10px; margin-bottom: 1.5rem;
        box-shadow: 0 4px 12px rgba(0,0,0,0.4);
    }
    
    /* AI Analysis Key-Value pairs */
    .ai-kv-pair {
        display: flex; justify-content: space-between;
        padding: 0.75rem; border-bottom: 1px solid #334155;
        transition: background-color 0.3s ease;
    }
    .ai-kv-pair:hover { background-color: #334155; }
    .ai-key { color: #a78bfa; font-weight: 500; }
    .ai-value { color: #e2e8f0; text-align: right; }
    
    /* Metric Styling */
    div[data-testid="stMetric"] {
        background-color: rgba(255, 255, 255, 0.05);
        border-radius: 8px; padding: 1rem;
    }
    div[data-testid="stMetricLabel"] { color: #c7d2fe; }
</style>
""", unsafe_allow_html=True)


# -------------------------------
# Configuration
# -------------------------------
SF_ACCOUNT = os.getenv("SNOWFLAKE_ACCOUNT", "HWHWKHQ-OG54846")
SF_USER    = os.getenv("SNOWFLAKE_USER", "Diyau")
SF_PASSWORD= os.getenv("SNOWFLAKE_PASSWORD", "c3R7Y!m75bvBjNX")
SF_ROLE    = os.getenv("SNOWFLAKE_ROLE", "INTERN_ANALYST")
SF_WH      = os.getenv("SNOWFLAKE_WAREHOUSE", "SNOWFLAKE_LEARNING_WH")
SF_DB      = os.getenv("SNOWFLAKE_DATABASE", "FINANCE_PROJECT")
SF_SCHEMA  = os.getenv("SNOWFLAKE_SCHEMA", "ANALYTICS")

# --- FIX 1: Enhanced table options to include specific ID columns ---
TABLE_OPTIONS = {
    "UCI Credit Default": {
        "fqn": f"{SF_DB}.{SF_SCHEMA}.UCI_CREDIT_DEFAULT_LLM_RESULTS",
        "id_col": "CREDITCUSTID"
    },
    "Bank Credit Churn": {
        "fqn": f"{SF_DB}.{SF_SCHEMA}.BANK_CUSTOMER_CHURN_LLM_RESULTS",
        "id_col": "CUSTOMERID"
    },
    "Personal Loan": {
        "fqn": f"{SF_DB}.{SF_SCHEMA}.PERSONAL_LOAN_LLM_RESULTS",
        "id_col": "LOANCUSTID"
    },
}
DEFAULT_TABLE_KEY = "UCI Credit Default"

# -------------------------------
# Connection (cached for performance)
# -------------------------------
@st.cache_resource(show_spinner="Connecting to Snowflake...")
def get_conn():
    try:
        conn = snowflake.connector.connect(
            account=SF_ACCOUNT, user=SF_USER, password=SF_PASSWORD,
            role=SF_ROLE, warehouse=SF_WH, database=SF_DB, schema=SF_SCHEMA,
        )
        return conn
    except Exception as e:
        st.error(f"Failed to connect to Snowflake: {e}", icon="🔥")
        return None

# -------------------------------
# Data Fetching Logic
# -------------------------------
@st.cache_data(ttl=600)
def run_query(_conn, query, params=None):
    with _conn.cursor() as cur:
        cur.execute(query, params)
        rows = cur.fetchall()
        cols = [c[0] for c in cur.description] if cur.description else []
        return [dict(zip(cols, r)) for r in rows]

# -------------------------------
# Helper & Display Functions
# -------------------------------
def parse_llm_response(val):
    if not isinstance(val, str) or not val.strip():
        return None
    try:
        return json.loads(val)
    except json.JSONDecodeError:
        try:
            import ast
            return ast.literal_eval(val)
        except (ValueError, SyntaxError):
            return val

# --- FIX 3: Updated display function to accept dynamic ID column ---
def display_record(rec, id_col_name):
    with st.container():
        st.markdown('<div class="result-card">', unsafe_allow_html=True)
        
        parsed_data = parse_llm_response(rec.get("LLM_RESPONSE"))
        is_structured = isinstance(parsed_data, dict)
        
        header = f"👤 Analysis for {rec.get('NAME', 'N/A')} (ID: {rec.get(id_col_name, 'N/A')})"
        st.subheader(header)
        st.markdown("---")

        col1, col2 = st.columns([1, 2])
        with col1:
            st.metric("Row Number", f"#{rec.get('ROW_NUM', 'N/A')}")
            created = rec.get("CREATED_AT")
            st.metric("Analysis Date", str(created.date()) if created else "N/A")
        
        with col2:
            st.markdown("##### 🤖 AI Analysis Summary")
            summary = "No summary provided."
            if is_structured:
                lower_keys_data = {k.lower(): v for k, v in parsed_data.items()}
                summary_keys = ["summary", "analysis", "overview", "conclusion", "brief"]
                for key in summary_keys:
                    if key in lower_keys_data:
                        summary = lower_keys_data[key]
                        break
            if summary != "No summary provided.":
                st.info(summary)
            elif is_structured:
                reason = lower_keys_data.get("reason", lower_keys_data.get("rationale"))
                recommendation = lower_keys_data.get("recommendation", lower_keys_data.get("action"))
                if reason and recommendation:
                    provisional_summary = f"**Reason:** {reason} \n\n **Recommendation:** {recommendation}"
                    st.warning("A dedicated summary was not found. The following is constructed from other fields:", icon="💡")
                    st.markdown(provisional_summary)
                else:
                    st.warning("No summary was found in the AI response.", icon="⚠️")
            else:
                st.warning("No structured AI analysis found to generate a summary.", icon="⚠️")

        st.markdown("---")
        if is_structured:
            st.markdown("##### 🔑 Key Insights")
            for key, value in parsed_data.items():
                if key.lower() not in ["summary", "analysis", "overview", "conclusion", "brief"]:
                    key_display = key.replace("_", " ").title()
                    st.markdown(f'<div class="ai-kv-pair"><span class="ai-key">{key_display}:</span> <span class="ai-value">{value}</span></div>', unsafe_allow_html=True)
        
        with st.expander("Show Raw Data and Prompt"):
            st.code(f"PROMPT:\n{rec.get('PROMPT', 'Not Available')}", language="text")
            st.json({"RAW_LLM_RESPONSE": rec.get("LLM_RESPONSE", "Not Available")})
            
        st.markdown('</div>', unsafe_allow_html=True)

# --- FIX 2: Smarter search logic function ---
def is_likely_id(text_input):
    """Checks if the input is likely a customer ID (handles numbers, decimals, and prefixes)."""
    s = text_input.strip()
    if not s:
        return False
    # Handle common prefixes like 'C'
    if s.upper().startswith('C') and s[1:].isdigit():
        return True
    # Handle numbers with decimals like '100015.0'
    try:
        float(s)
        return True
    except ValueError:
        return False

# -------------------------------
# Streamlit UI
# -------------------------------
st.title("LLM-Powered Financial Analysis")
conn = get_conn()

if not conn:
    st.stop()

st.markdown('<div style="text-align: center; margin-bottom: 2rem;"><span style="color: #ffffff; font-weight: bold; border: 1px solid #14b8a6; padding: 5px 10px; border-radius: 8px; background-color: #1e2b3b;">✅ Snowflake Connection: Active</span></div>', unsafe_allow_html=True)

with st.container():
    st.markdown('<div class="main-container">', unsafe_allow_html=True)
    st.header("🔎 Customer Search & Analysis")
    
    table_key = st.selectbox(
        "Select Dataset",
        options=list(TABLE_OPTIONS.keys()),
        index=list(TABLE_OPTIONS.keys()).index(DEFAULT_TABLE_KEY)
    )
    
    # Get all info for the selected table
    selected_table_info = TABLE_OPTIONS[table_key]
    selected_table_fqn = selected_table_info["fqn"]
    id_column = selected_table_info["id_col"]
    
    c1, c2 = st.columns(2)
    with c1:
        query_text = st.text_input("Search by Customer ID or Name", placeholder="e.g., C6 or John Smith")
    with c2:
        limit = st.number_input("Maximum results", 1, 500, 50)
    
    search_pressed = st.button("Search Records", use_container_width=True, type="primary")
    st.markdown('</div>', unsafe_allow_html=True)

if search_pressed:
    if not query_text.strip():
        st.warning("Please enter a search term.", icon="⚠️")
    else:
        # Use the new helper function and dynamic column name
        if is_likely_id(query_text):
            search_clause = f"WHERE {id_column} = %s"
            params = (query_text.strip(),)
        else:
            search_clause = "WHERE LOWER(NAME) LIKE %s"
            params = (f"%{query_text.strip().lower()}%",)

        query = f"""
            SELECT *
            FROM {selected_table_fqn}
            {search_clause}
            ORDER BY CREATED_AT DESC
            LIMIT {limit}
        """
        
        with st.spinner("Fetching and analyzing results..."):
            results = run_query(conn, query, params)
            if not results:
                st.info("No matching records found.", icon="😔")
            else:
                st.success(f"Found {len(results)} record(s).")
                for i, record in enumerate(results, start=1):
                    display_record(record, id_column) # Pass the dynamic ID column
else:
    st.info("Use the search bar above to find customer analysis reports.")