"""Streamlit UI for the cold-chain agent.

Run from the project root:  streamlit run src/ui.py
"""
import json
import os
import sys
import uuid
from pathlib import Path

import pandas as pd
import streamlit as st
from dotenv import load_dotenv
from langchain_core.messages import HumanMessage, SystemMessage
from sqlalchemy import create_engine, text
from sqlalchemy.engine import URL

project_root = Path(__file__).resolve().parent.parent
if str(project_root) not in sys.path:
    sys.path.insert(0, str(project_root))

load_dotenv(project_root / ".env")

DISPATCH_PAGE = "🧊 Dispatch Console"
AUDIT_PAGE = "🛡️ Security & Audit Logs"
AVATARS = {"user": "👤", "assistant": "🤖"}


# ==========================================
# 1. DATABASE HELPERS
# ==========================================
def make_engine(user, password):
    url = URL.create(
        "mssql+pyodbc",
        username=user,
        password=password,
        host=os.getenv("SQL_SERVER_HOST", "localhost"),
        port=int(os.getenv("SQL_SERVER_PORT", "1433")),
        database="master",
        query={
            "driver": "ODBC Driver 18 for SQL Server",
            "Encrypt": "no",
            "TrustServerCertificate": "yes",
        },
    )
    return create_engine(url, connect_args={"timeout": 5})


@st.cache_resource
def get_log_engine():
    """The agent's own restricted login, which may only INSERT audit rows."""
    return make_engine(
        os.getenv("SQL_AGENT_USER", "USR_FDE_RO"), os.getenv("SQL_AGENT_PASSWORD")
    )


def write_audit_logs(rows):
    """Save one turn's audit rows. Returns False if the database rejects them."""
    if not rows:
        return True
    try:
        with get_log_engine().begin() as conn:
            conn.execute(
                text("""
                    INSERT INTO FDE_VIEWS.AgentAuditLog
                        (SessionID, NodeExecuted, ToolName, Content)
                    VALUES (:session_id, :node_name, :tool_name, :content)
                """),
                rows,
            )
        return True
    except Exception as error:
        print(f"Audit log failed: {error}")
        return False


# ==========================================
# 2. AGENT HELPERS
# ==========================================
def load_agent():
    # Imported here, not at the top, so the rest of the UI still opens
    # when the agent's API keys are missing.
    from src.orchestrator import fde_agent

    return fde_agent


def build_input(agent, config, question):
    """Put the system prompt in front of the first question of a session."""
    messages = [HumanMessage(content=question)]
    if not agent.get_state(config).values.get("messages"):
        prompt_path = project_root / "src" / "prompts" / "system_prompt.txt"
        prompt = prompt_path.read_text(encoding="utf-8")
        messages.insert(0, SystemMessage(content=prompt))
    return {"messages": messages}


def show_trace(trace):
    """Draw one agent step: a tool call or a tool result."""
    if trace["type"] == "tool_input":
        st.markdown(f"**⚡ Intent Recognized:** `{trace['name']}`")
        with st.expander(f"📥 View Generated Input ({trace['name']})"):
            st.json(trace["content"])
    else:
        with st.expander(f"📤 View Raw Output ({trace['name']})"):
            st.code(trace["content"], language="text")


def run_agent(question, status, traces, audit_rows):
    """Stream one turn, drawing each step as it happens. Returns the answer."""
    thread_id = st.session_state.thread_id
    config = {"configurable": {"thread_id": thread_id}}
    agent = load_agent()
    answer = ""

    def log(node, tool, content):
        audit_rows.append(
            {
                "session_id": thread_id,
                "node_name": node,
                "tool_name": tool,
                "content": content,
            }
        )

    def add_trace(kind, name, content):
        trace = {"type": kind, "name": name, "content": content}
        traces.append(trace)
        show_trace(trace)

    stream = agent.stream(
        build_input(agent, config, question), config=config, stream_mode="updates"
    )
    for event in stream:
        for node_name, node_state in event.items():
            if node_name == "reasoner":
                message = node_state["messages"][-1]
                for call in message.tool_calls:
                    status.update(label="🧠 Agent generated tool parameters...")
                    add_trace("tool_input", call["name"], call["args"])
                    log("reasoner", call["name"], json.dumps(call["args"]))
                if message.text and not message.tool_calls:
                    status.update(label="📝 Writing the resolution report...")
                    answer = str(message.text)
                    log("reasoner_final", "LLM Text Synthesis", answer)

            elif node_name == "tools":
                status.update(label="🔧 Running tools...")
                for message in node_state["messages"]:
                    output = str(message.text)
                    add_trace("tool_output", message.name, output)
                    log("tools", message.name, output)
    return answer


# ==========================================
# 3. PAGE SETUP & SIDEBAR
# ==========================================
def start_new_session():
    st.session_state.thread_id = str(uuid.uuid4())
    st.session_state.ui_messages = []


st.set_page_config(
    page_title="FDE Supply Chain Dispatch Console",
    page_icon="🧊",
    layout="wide",
    initial_sidebar_state="expanded",
)

if "thread_id" not in st.session_state:
    start_new_session()

with st.sidebar:
    st.title("🧊 FDE Command Center")
    page = st.radio("System Mode", [DISPATCH_PAGE, AUDIT_PAGE])
    st.divider()
    st.caption(f"Session Token: `{st.session_state.thread_id[:8]}...`")
    st.markdown(f"**Reasoning Architecture:** `{os.getenv('Agent_llm', 'OLLAMA')}`")
    st.divider()
    st.button(
        "🗑️ Purge Dispatch Workspace Session",
        on_click=start_new_session,
        width="stretch",
    )


# ==========================================
# 4. DISPATCH CONSOLE
# ==========================================
def dispatch_page():
    st.title("Cold-Chain Incident Control Dashboard")
    st.caption("Ask about fleet telemetry, corridor conditions and SOP compliance")

    for entry in st.session_state.ui_messages:
        with st.chat_message(entry["role"], avatar=AVATARS[entry["role"]]):
            for trace in entry.get("traces", []):
                show_trace(trace)
            st.markdown(entry["content"])

    question = st.chat_input(
        "Query fleet telemetry, corridor updates, or compliance thresholds..."
    )
    if not question:
        return

    st.session_state.ui_messages.append({"role": "user", "content": question})
    with st.chat_message("user", avatar=AVATARS["user"]):
        st.markdown(question)

    with st.chat_message("assistant", avatar=AVATARS["assistant"]):
        traces, audit_rows = [], []
        with st.status("🧠 Starting the agent...", expanded=True) as status:
            try:
                answer = run_agent(question, status, traces, audit_rows)
                status.update(label="Evaluation complete", state="complete", expanded=False)
            except Exception as error:
                answer = f"⚠️ The agent could not finish: {error}"
                status.update(label="Agent failed", state="error")

        answer = answer or "⚠️ The agent finished without writing an answer."
        st.markdown(answer)
        st.session_state.ui_messages.append(
            {"role": "assistant", "content": answer, "traces": traces}
        )
        if not write_audit_logs(audit_rows):
            st.caption("⚠️ This turn was not saved to the audit log.")


# ==========================================
# 5. AUDIT LOGS
# ==========================================
def audit_page():
    st.title("🛡️ Enterprise Agent Audit Trail")
    st.caption("Secure database inspection of FDE_VIEWS.AgentAuditLog")
    st.markdown("### Database Authorization Gate")
    st.markdown("Sign in with a SQL Server admin login to read the audit logs.")

    with st.form("admin_auth_form"):
        left, right = st.columns(2)
        user = left.text_input("Admin Username")
        password = right.text_input("Admin Password", type="password")
        submitted = st.form_submit_button("Authenticate & Load Logs", width="stretch")

    if not submitted:
        return
    if not user or not password:
        st.error("Enter both a username and a password.")
        return

    # SQL Server itself checks the login, so no password is compared here.
    engine = make_engine(user, password)
    try:
        with engine.connect() as conn:
            logs = pd.read_sql(
                text("""
                    SELECT TOP 500 LogID, Timestamp, SessionID, NodeExecuted, ToolName, Content
                    FROM FDE_VIEWS.AgentAuditLog
                    ORDER BY LogID DESC
                """),
                conn,
            )
    except Exception as error:
        st.error(f"Could not load the audit logs: {error}")
        return
    finally:
        engine.dispose()

    if logs.empty:
        st.info("No audit logs yet. Ask a question in the Dispatch Console first.")
        return

    st.success(f"Loaded the latest {len(logs)} log entries.")
    st.dataframe(
        logs,
        column_config={
            "LogID": st.column_config.NumberColumn("ID", format="%d"),
            "Timestamp": st.column_config.DatetimeColumn(
                "Execution Time", format="DD/MM/YYYY h:mm a"
            ),
            "SessionID": "Session Token",
            "NodeExecuted": "Graph Node",
            "ToolName": "Tool Triggered",
            "Content": "Raw Payload Data",
        },
        hide_index=True,
        width="stretch",
        height=600,
    )


if page == DISPATCH_PAGE:
    dispatch_page()
else:
    audit_page()
