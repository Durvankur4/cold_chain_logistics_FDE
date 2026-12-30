# Cold-Chain Logistics FDE

A forward-deployed engineering (FDE) prototype that lets logistics dispatchers ask natural-language questions about refrigerated fleet data and receive incident recommendations based on operating procedures.

## Demo

<!-- TODO: add demo GIF -->
<!-- TODO: add live demo link -->
**TODO:** Add a demo GIF or short video showing a dispatcher investigating a temperature breach, inspecting tool calls, and opening the audit log.

**Live demo:** TODO: add live link.

## Case study

### Client problem

The scenario is a Southern California logistics operation carrying refrigerated goods. Dispatchers need to combine fleet temperature records, local weather and incident procedures to decide whether to restart cooling, reroute a vehicle or escalate an incident. In this prototype, fleet records are stored in a SQL Server table with abbreviated column names to imitate a legacy database.

The project uses a [public Kaggle logistics dataset](https://www.kaggle.com/datasets/datasetengineer/logistics-and-supply-chain-dataset) and a sample operating procedure. It is an exploratory team project, not a documented client deployment.

<!-- TODO: clarify whether this scenario came from a real client or was designed by the team -->

### Approach

The team loaded the dataset into Microsoft SQL Server and exposed readable fields through a SQL view with a restricted database account. Operating procedures were indexed separately for retrieval. A LangGraph agent combines these sources with current weather, and a Streamlit interface shows dispatchers which tools the agent called.

### What was built

A dispatch console and terminal chat agent that investigate temperature breaches, port congestion and delay risks, then recommend actions and cite the operating procedure.

### Outcome

**TODO:** Add the outcome: who tested the prototype, what feedback they gave, and how it changed incident investigation time or accuracy.

## Why it matters

A refrigerated shipment that goes out of its temperature range can spoil, and acting slowly or using the wrong procedure increases the loss. The information needed to respond is often split across databases and policy documents. Giving an LLM direct database access creates another risk, so the agent is restricted to specific tables and its activity is logged.

## Features

- **Legacy data ingestion:** Loads nine selected fields from the fleet CSV into SQL Server and exposes them through `FDE_VIEWS.VW_ACTIVE_FLEET`.
- **Restricted database access:** The agent's SQL account can read the semantic view and insert audit records. It is denied access to the raw fleet table. The SQL tool also rejects queries that do not start with `SELECT` and returns at most 10 rows.
- **Weather lookup:** Fetches current temperature and wind speed from Open-Meteo for given coordinates. The tool adds a heuristic disruption estimate: high when wind exceeds 10 km/h. This is a prototype rule, not measured traffic data.
- **Policy retrieval:** Retrieves the two most similar procedure chunks from Pinecone and returns their source filenames.
- **Incremental document ingestion:** Supports Markdown, TXT, PDF, CSV and XLSX. The ingestion script uses MD5 file hashes to skip unchanged files, replaces changed files, removes deleted ones, and uploads chunks in batches of 100.
- **Switchable models:** Uses local Ollama `qwen2.5:7b` by default, or GPT-4o or DeepSeek. Embeddings default to local `BAAI/bge-m3`.
- **Multi-turn conversation:** LangGraph keeps conversation state in memory per session.
- **Structured incident reports:** The system prompt asks for an executive summary, telemetry and environment analysis, required actions, and a procedure citation.
- **Trace and audit UI:** Streamlit displays tool inputs and outputs, saves each turn to SQL Server, and provides a separate audit page that requires a SQL Server login with permission to read the logs.

## Architecture

```mermaid
flowchart TD
    CSV["Fleet CSV"] --> IL["script/ingest_legacy_data.py"]
    IL -->|"admin account"| RAW["SQL Server: dbo.TBL_SC_FLEET_HIST_RAW"]
    RAW --> VIEW["FDE_VIEWS.VW_ACTIVE_FLEET"]
    POL["data/policy: procedure documents"] --> IP["script/ingest_sop_pinecone.py"]
    IP -->|"BAAI/bge-m3 embeddings"| PC["Pinecone: fde-sop-index-local"]

    UI["Streamlit: src/ui.py"] --> G["LangGraph reasoner: src/orchestrator.py"]
    CLI["Terminal chat"] --> G
    G <--> TOOLS["LangGraph ToolNode: src/agent_tools.py"]
    TOOLS -->|"query_telemetry_db, restricted account"| VIEW
    TOOLS -->|"search_compliance_sop"| PC
    TOOLS -->|"fetch_corridor_conditions"| W["Open-Meteo API"]
    UI -->|"insert tool traces and answers"| AUD["SQL Server: FDE_VIEWS.AgentAuditLog"]
    AUD -->|"admin login to read"| UI
```

## Tech stack

| Component | Technology |
| --- | --- |
| Language | Python 3.12 |
| Agent orchestration | LangGraph, LangChain |
| Models | Ollama (`qwen2.5:7b`), optional OpenAI GPT-4o or DeepSeek |
| Embeddings and retrieval | Hugging Face `BAAI/bge-m3`, Sentence Transformers, Pinecone |
| Database | Microsoft SQL Server 2022, SQLAlchemy, pyodbc, ODBC Driver 18 |
| Data ingestion | pandas, pypdf, openpyxl |
| UI | Streamlit |
| Weather | Open-Meteo via `requests` |

## Quickstart

Requires Python 3.12 (the version noted in `requirements.txt`), Docker, Ollama, Microsoft ODBC Driver 18 for SQL Server, and a Pinecone account. Run commands from the repository root on macOS or Linux.

### 1. Start SQL Server

```bash
git clone https://github.com/Durvankur4/cold_chain_logistics_FDE.git
cd cold_chain_logistics_FDE

export MSSQL_SA_PASSWORD='<choose-a-strong-database-password>'
docker run \
  -v mssql_data:/var/opt/mssql \
  -e 'ACCEPT_EULA=Y' \
  -e MSSQL_SA_PASSWORD \
  -p 127.0.0.1:1433:1433 \
  --name legacy-mssql \
  -d mcr.microsoft.com/mssql/server:2022-latest
```

Install Microsoft ODBC Driver 18 following the [Microsoft instructions](https://learn.microsoft.com/en-us/sql/connect/odbc/download-odbc-driver-for-sql-server). Windows and macOS notes are also in [docs/instrucitons.md](docs/instrucitons.md).

### 2. Install and configure

```bash
python3.12 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt requests
ollama pull qwen2.5:7b
cp .env.example .env
```

Replace the contents of `.env` with the following, since the committed example is incomplete:

```dotenv
DB_HOST=localhost
DB_PORT=1433
SQL_ADMIN_USER=sa
SQL_ADMIN_PASSWORD=<same-password-used-for-docker>

SQL_SERVER_HOST=localhost
SQL_SERVER_PORT=1433
SQL_AGENT_USER=USR_FDE_RO
SQL_AGENT_PASSWORD=<password-chosen-for-agent-login>

PINECONE_API_KEY=<your-pinecone-key>
Embeddings_model=LOCAL
Agent_llm=OLLAMA
```

### 3. Load data and create permissions

The fleet CSV is included in the repository.

```bash
python script/ingest_legacy_data.py
```

This replaces `dbo.TBL_SC_FLEET_HIST_RAW` if it already exists.

Connect to the `master` database as admin, for example with the SQL Server extension for VS Code. Set a password of your choice in `script/setup_security_and_view.sql`, run that script, and put the same password in `SQL_AGENT_PASSWORD`. Then create the audit table:

```sql
CREATE TABLE FDE_VIEWS.AgentAuditLog (
    LogID INT IDENTITY(1,1) PRIMARY KEY,
    Timestamp DATETIME DEFAULT GETDATE(),
    SessionID VARCHAR(50),
    NodeExecuted VARCHAR(50),
    ToolName VARCHAR(100),
    Content NVARCHAR(MAX)
);
GO
GRANT INSERT ON FDE_VIEWS.AgentAuditLog TO USR_FDE_RO;
GO
```

### 4. Index procedures and run

The repository includes an ingestion cache from an earlier run. On a fresh Pinecone account, reset it so the procedure is actually uploaded:

```bash
echo '{}' > data/cache/ingestion_hash_cache.json
python script/ingest_sop_pinecone.py

streamlit run src/ui.py
```

The first policy indexing and first agent start download the local embedding model. For terminal chat instead:

```bash
python src/orchestrator.py
```

Example question:

> Find fleet records near Los Angeles (around 33.8, -118.1), check the current weather there, and tell me whether the recorded temperatures violate the procedure for fresh perishables.

### Environment variables

| Variable | Default | Purpose |
| --- | --- | --- |
| `DB_HOST`, `DB_PORT` | `localhost`, `1433` | SQL Server address used by legacy data ingestion |
| `SQL_ADMIN_USER`, `SQL_ADMIN_PASSWORD` | Required for ingestion | Admin account used to load fleet data |
| `SQL_SERVER_HOST`, `SQL_SERVER_PORT` | `localhost`, `1433` | SQL Server address used by the agent and UI |
| `SQL_AGENT_USER` | `USR_FDE_RO` | Restricted agent account |
| `SQL_AGENT_PASSWORD` | Required | Password for the restricted account |
| `PINECONE_API_KEY` | Required | Pinecone access |
| `Embeddings_model` | `LOCAL` | Set to `OPENAI` to query a separate 1536-dimensional OpenAI index. The ingestion script only creates the local index. |
| `Local_Embedding_Model` | `BAAI/bge-m3` | Hugging Face embedding model; must produce 1024-dimensional vectors for the local index |
| `Agent_llm` | `OLLAMA` | `OLLAMA`, `OPENAI` or `DEEPSEEK` |
| `OPENAI_API_KEY` | Required for OpenAI | Used by the OpenAI client when OpenAI is selected |
| `DEEPSEEK_API_KEY` | Required for DeepSeek | Used when `Agent_llm=DEEPSEEK` |

## Results / benchmarks

<!-- TODO: add measured results -->
No recorded benchmark results are available. [docs/instrucitons.md](docs/instrucitons.md) contains manual test questions.

| Measurement | Value |
| --- | --- |
| Correct tool selection on N dispatcher questions | TODO |
| Temperature-breach and escalation detection accuracy on N labeled incidents | TODO |
| Recommendations supported by the cited procedure | TODO |
| Blocked attempts to modify fleet data or read the raw table | TODO |
| Median and p95 latency per question | TODO |
| Cost per question for local and hosted models | TODO |

## Project structure

```text
cold_chain_logistics_FDE/
├── data/
│   ├── raw/                       # Kaggle fleet dataset
│   ├── policy/                    # Cold-chain incident procedure
│   └── cache/                     # Document ingestion hashes
├── script/
│   ├── ingest_legacy_data.py      # Load fleet CSV into SQL Server
│   ├── ingest_sop_pinecone.py     # Chunk and index procedure documents
│   └── setup_security_and_view.sql
├── src/
│   ├── orchestrator.py            # LangGraph agent and terminal chat
│   ├── agent_tools.py             # SQL, weather and procedure tools
│   ├── ui.py                      # Streamlit dispatch and audit pages
│   └── prompts/system_prompt.txt
├── docs/instrucitons.md           # Original setup notes
├── .streamlit/config.toml
├── requirements.txt
└── .env.example
```

## Roadmap

1. Provide a Docker Compose setup with one consistent set of environment variables, database initialization and policy indexing.
2. Add an automated evaluation set for temperature breaches, escalations and questions that need no tools, plus persistent conversation storage.
3. Connect live fleet telemetry and replace the wind-based disruption heuristic with real traffic or route data.

## Contributors

This is a collaborative project. Commit authors on the default branch:

- [Durvankur4](https://github.com/Durvankur4)
- [professionaltarun2004](https://github.com/professionaltarun2004)
- [rathadarsh061](https://github.com/rathadarsh061)

See the full [contributors list](https://github.com/Durvankur4/cold_chain_logistics_FDE/graphs/contributors).

**TODO:** Describe each contributor's role.

Author of this README: [Durvankur Chavan](https://github.com/Durvankur4).
