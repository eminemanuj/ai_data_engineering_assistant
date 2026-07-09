# ⚙️ AI Data Engineering Assistant

An AI-powered assistant that acts like a Senior Data Engineer — helping you write SQL, build PySpark jobs, create Airflow DAGs, design ETL pipelines, debug errors, and prepare for interviews.

Built with **Python + Streamlit + Groq API (Llama 3)**.

---

## ✨ Features

| Feature | Description |
|---|---|
| 🗄️ SQL Generator | Write production-ready SQL for any database |
| ⚡ SQL Optimizer | Diagnose and fix slow queries |
| 🔥 PySpark Generator | Generate Spark jobs and Spark SQL |
| 🌬️ Airflow DAG Generator | Build DAGs with best practices baked in |
| 🔄 ETL Pipeline Designer | Architect end-to-end data pipelines |
| 🏛️ Data Warehouse Designer | Star schema, dimensional modeling, DDL |
| 🐛 Error Debugger | Root-cause diagnosis + fixed code |
| 👁️ Code Reviewer | Bugs, performance, best practices |
| 🎯 Interview Prep | Data engineering technical questions |
| 🚀 Resume Project Generator | Portfolio project ideas with full plans |
| 💬 Chat History | SQLite-backed persistent conversations |
| ⚡ Streaming Responses | Real-time token-by-token streaming |

---

## 🚀 Quick Start

### 1. Clone the repository

```bash
git clone https://github.com/yourusername/ai-data-engineering-assistant
cd ai-data-engineering-assistant
```

### 2. Create a virtual environment

```bash
python -m venv venv

# Activate (Mac/Linux)
source venv/bin/activate

# Activate (Windows)
venv\Scripts\activate
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Set up your API key

```bash
# Copy the example env file
cp .env.example .env

# Open .env and add your Groq API key
# Get a free key at: https://console.groq.com/keys
```

Your `.env` file should look like:
```
GROQ_API_KEY=gsk_your_actual_key_here
GROQ_MODEL=llama3-70b-8192
```

### 5. Run the app

```bash
streamlit run app.py
```

Open your browser to `http://localhost:8501`

---

## 📁 Project Structure

```
ai_data_engineering_assistant/
│
├── app.py                  # Main Streamlit entry point
├── config.py               # Central config (reads .env)
│
├── .env                    # Your API keys (never commit!)
├── .env.example            # Template to copy from
├── .gitignore              # Ignores .env and other secrets
├── requirements.txt        # Python dependencies
│
├── database/
│   ├── models.py           # SQLAlchemy ORM models (Conversation, Message)
│   └── crud.py             # All DB operations (create, read, delete)
│
├── tools/
│   └── registry.py         # Tool definitions + auto-detection logic
│
├── utils/
│   ├── groq_client.py      # Groq API wrapper (cached client + streaming)
│   └── session.py          # Streamlit session state manager
│
├── pages/
│   ├── sidebar.py          # Sidebar UI (history, tools, new chat)
│   └── chat.py             # Chat UI (messages, input, AI flow)
│
└── data/
    └── chat_history.db     # SQLite database (auto-created)
```

---

## 🛠️ Example Prompts

**SQL:**
- `Write a SQL query to calculate 30-day rolling average revenue per customer`
- `Optimize this slow query: SELECT * FROM orders WHERE created_at > '2024-01-01'`
- `Fix this SQL error: ORA-00942: table or view does not exist`

**PySpark:**
- `Write a PySpark job to read Parquet files from S3 and aggregate by region`
- `Generate PySpark code to join two large DataFrames and write to Delta Lake`

**Airflow:**
- `Generate an Airflow DAG that extracts from PostgreSQL and loads to Snowflake daily`
- `Create an Airflow DAG with branching logic based on file existence check`

**ETL Design:**
- `Design an ETL pipeline from Salesforce CRM to a Snowflake data warehouse`
- `Design a streaming pipeline using Kafka and Spark Structured Streaming`

**Interview Prep:**
- `Give me 10 data engineering interview questions on window functions`
- `What's the difference between Kimball and Inmon data warehouse approaches?`

---

## 🔧 Changing the Model

Edit `.env` to switch models:

```
# Fast and smart (recommended)
GROQ_MODEL=llama3-70b-8192

# Fastest (for simpler tasks)
GROQ_MODEL=llama3-8b-8192

# Best for reasoning
GROQ_MODEL=deepseek-r1-distill-llama-70b

# Long context (32k tokens)
GROQ_MODEL=mixtral-8x7b-32768
```

---

## 📈 Architecture Decisions

### Why Groq?
Groq's LPU hardware delivers ~10x faster inference than traditional GPUs, making real-time streaming feel instant rather than sluggish.

### Why SQLite?
Zero setup, zero cost, works everywhere. For a personal/team tool, SQLite handles thousands of conversations without issues. Swap for PostgreSQL by changing `DB_URL` in `config.py` when you need multi-user scale.

### Why not LangChain?
For this use case, the Groq SDK directly is simpler, faster, and easier to debug. LangChain would add value if we add RAG (retrieval over your own docs) or complex agent chains in the future.

---

## 🔮 Future Improvements

- [ ] Upload and analyze your own SQL/Python files
- [ ] RAG over your team's internal documentation
- [ ] dbt model generator
- [ ] Schema upload → auto-generate queries
- [ ] Export conversations to Markdown/PDF
- [ ] User authentication (for team use)
- [ ] Docker + deployment guide
