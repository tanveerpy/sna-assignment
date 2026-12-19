"""
Agentic AI System — BSIT Part IV, System and Network Administration
Assignment: Cloud Infrastructure Setup for an Agentic AI System and Its Network
Student: Tanveer Ahmed | Deadline: 18 December 2026

A basic Agentic AI application (Flask + MySQL, SQLite fallback for local testing).

The agent receives a user instruction, plans which tool(s) to call, calls them,
and returns a final answer. It demonstrates at least TWO tools:
  (a) calculator / data-analysis — safely evaluates arithmetic and summarises
      the numbers in the instruction (count, sum, mean, min, max)
  (b) web-fetch — fetches a public URL and returns its <title> + first text

LLM integration:
  - If OPENAI_API_KEY is set, the agent calls an OpenAI-compatible chat
    completions API (model from OPENAI_MODEL, default gpt-4o-mini) to
    summarise the tool results. The response is labelled llm_used=true.
  - If no key is set, a local rule-based planner composes the answer and
    the response is labelled llm_used=false, planner="local-rule-based".
    It NEVER claims an LLM was used when it was not.

Database:
  - MySQL when USE_MYSQL=1 (settings from env vars DB_HOST, DB_USER,
    DB_PASSWORD, DB_NAME only — never hard-coded here).
  - Otherwise SQLite file agent_history.db next to this file, clearly
    labelled "SQLite (local testing fallback)" in /health and in the UI.
  - Every request, the tools called, and the result are stored in
    table agent_history.

Run locally (no MySQL, no API key needed):
    python3 app.py          ->  http://127.0.0.1:5000

Run on AWS EC2 with MySQL (see AWS-DEPLOY-STEPS.md):
    USE_MYSQL=1 DB_HOST=localhost DB_USER=agent_user \
    DB_PASSWORD=<strong-password> DB_NAME=agent_db \
    gunicorn -w 2 -b 127.0.0.1:5000 app:app

No secrets, passwords or API keys are stored in this file.
"""
import ast
import html as html_lib
import json
import os
import re
import sqlite3
import urllib.error
import urllib.request
from datetime import datetime

from flask import Flask, jsonify, request

app = Flask(__name__)

# --- Configuration (env vars only; placeholders, no real values) -----------
USE_MYSQL = os.environ.get("USE_MYSQL", "0") == "1"
DB_HOST = os.environ.get("DB_HOST", "localhost")
DB_USER = os.environ.get("DB_USER", "agent_user")
DB_PASSWORD = os.environ.get("DB_PASSWORD", "")
DB_NAME = os.environ.get("DB_NAME", "agent_db")
OPENAI_API_KEY = os.environ.get("OPENAI_API_KEY", "")
OPENAI_MODEL = os.environ.get("OPENAI_MODEL", "gpt-4o-mini")
OPENAI_BASE_URL = os.environ.get(
    "OPENAI_BASE_URL", "https://api.openai.com/v1").rstrip("/")
SQLITE_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                           "agent_history.db")

MAX_FETCH_BYTES = 1_000_000   # 1 MB size limit for web-fetch
FETCH_TIMEOUT = 10            # seconds
URL_RE = re.compile(r"https?://[^\s\"'<>]+", re.IGNORECASE)
NUMBER_RE = re.compile(r"-?\d+(?:\.\d+)?")
# An arithmetic expression: digits, spaces, + - * / % ( ) . and ** , at least
# one operator, e.g. "120 + 45 * 2" or "(100 - 25) / 5"
EXPR_RE = re.compile(r"\(?-?\d+(?:\.\d+)?(?:\s*[\+\-\*/%]\s*\(?-?\d+(?:\.\d+)?\)?)+\)?")


# --- Database ----------------------------------------------------------------
def get_conn():
    if USE_MYSQL:
        import pymysql
        return pymysql.connect(
            host=DB_HOST, user=DB_USER, password=DB_PASSWORD,
            database=DB_NAME, cursorclass=pymysql.cursors.DictCursor,
            autocommit=True)
    conn = sqlite3.connect(SQLITE_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    conn = get_conn()
    cur = conn.cursor()
    if USE_MYSQL:
        # schema.sql (run as root during setup) creates the table. The app
        # user only has SELECT/INSERT, and MySQL requires the CREATE
        # privilege for CREATE TABLE even with IF NOT EXISTS on an
        # existing table -- running it here would crash the app at import
        # with error 1142. Verify the table is reachable instead.
        cur.execute("SELECT 1 FROM agent_history LIMIT 1")
    else:
        cur.execute("""
            CREATE TABLE IF NOT EXISTS agent_history (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                instruction TEXT NOT NULL,
                tools_used TEXT NOT NULL,
                tool_results TEXT,
                final_answer TEXT,
                llm_used INTEGER NOT NULL DEFAULT 0,
                llm_model TEXT,
                created_at TEXT NOT NULL
            )
        """)
        conn.commit()
    cur.close()
    conn.close()


init_db()  # runs at import, so gunicorn/WSGI deployments get the table too


def placeholder(sql):
    """MySQL uses %s, SQLite uses ? — convert the MySQL form for SQLite."""
    return sql if USE_MYSQL else sql.replace("%s", "?")


def store_history(instruction, tools_used, tool_results, final_answer,
                  llm_used, llm_model):
    conn = get_conn()
    cur = conn.cursor()
    if USE_MYSQL:
        # created_at defaults to CURRENT_TIMESTAMP in MySQL — omit it.
        cur.execute(
            "INSERT INTO agent_history (instruction, tools_used, tool_results,"
            " final_answer, llm_used, llm_model)"
            " VALUES (%s,%s,%s,%s,%s,%s)",
            (instruction, ",".join(tools_used), json.dumps(tool_results),
             final_answer, 1 if llm_used else 0, llm_model or ""))
    else:
        cur.execute(
            "INSERT INTO agent_history (instruction, tools_used, tool_results,"
            " final_answer, llm_used, llm_model, created_at)"
            " VALUES (?,?,?,?,?,?,?)",
            (instruction, ",".join(tools_used), json.dumps(tool_results),
             final_answer, 1 if llm_used else 0, llm_model or "",
             datetime.now().strftime("%Y-%m-%d %H:%M:%S")))
        conn.commit()
    cur.close()
    conn.close()


def list_history(limit=20):
    conn = get_conn()
    cur = conn.cursor()
    cur.execute(placeholder(
        "SELECT id, instruction, tools_used, tool_results, final_answer,"
        " llm_used, llm_model, created_at FROM agent_history"
        " ORDER BY id DESC LIMIT %s"), (limit,))
    rows = [dict(r) for r in cur.fetchall()]
    cur.close()
    conn.close()
    for r in rows:
        try:
            r["tool_results"] = json.loads(r["tool_results"] or "{}")
        except (TypeError, ValueError):
            r["tool_results"] = {}
    return rows


# --- Tool (a): calculator / data-analysis ------------------------------------
_ALLOWED_BINOPS = {
    ast.Add: lambda a, b: a + b,
    ast.Sub: lambda a, b: a - b,
    ast.Mult: lambda a, b: a * b,
    ast.Div: lambda a, b: a / b,
    ast.Mod: lambda a, b: a % b,
    ast.Pow: lambda a, b: a ** b,
}
_ALLOWED_UNARY = {ast.UAdd: lambda a: +a, ast.USub: lambda a: -a}


def _eval_node(node):
    if isinstance(node, ast.Expression):
        return _eval_node(node.body)
    if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)):
        return node.value
    if isinstance(node, ast.BinOp) and type(node.op) in _ALLOWED_BINOPS:
        return _ALLOWED_BINOPS[type(node.op)](
            _eval_node(node.left), _eval_node(node.right))
    if isinstance(node, ast.UnaryOp) and type(node.op) in _ALLOWED_UNARY:
        return _ALLOWED_UNARY[type(node.op)](_eval_node(node.operand))
    raise ValueError("unsupported expression")


def safe_eval(expr):
    """Evaluate arithmetic only — no eval(), no names, no function calls."""
    tree = ast.parse(expr, mode="eval")
    return _eval_node(tree)


def tool_calculator(instruction):
    """Tool (a): evaluate an arithmetic expression and summarise numbers."""
    numbers = [float(n) for n in NUMBER_RE.findall(instruction)]
    result = {"tool": "calculator", "numbers_found": numbers}
    if numbers:
        result["count"] = len(numbers)
        result["sum"] = round(sum(numbers), 4)
        result["mean"] = round(sum(numbers) / len(numbers), 4)
        result["min"] = min(numbers)
        result["max"] = max(numbers)
    match = EXPR_RE.search(instruction)
    if match:
        expr = match.group(0).strip()
        try:
            value = safe_eval(expr)
            result["expression"] = expr
            result["result"] = round(value, 4) if isinstance(value, float) else value
        except Exception as exc:  # e.g. division by zero
            result["expression"] = expr
            result["error"] = str(exc)
    if "expression" not in result and not numbers:
        result["error"] = "No numbers or arithmetic expression found."
    return result


# --- Tool (b): web-fetch -------------------------------------------------------
def tool_web_fetch(url):
    """Tool (b): fetch a public URL, return its title + first text.

    No auth is sent. 10 s timeout, 1 MB size limit, HTML only.
    """
    req = urllib.request.Request(
        url, headers={"User-Agent": "AgenticAI-Assignment/1.0"})
    try:
        with urllib.request.urlopen(req, timeout=FETCH_TIMEOUT) as resp:
            content_type = resp.headers.get("Content-Type", "")
            if "text/html" not in content_type.lower() \
                    and "text/plain" not in content_type.lower():
                return {"tool": "web_fetch", "url": url,
                        "error": f"Unsupported content type: {content_type}"}
            raw = resp.read(MAX_FETCH_BYTES + 1)
    except urllib.error.HTTPError as exc:
        return {"tool": "web_fetch", "url": url,
                "error": f"HTTP {exc.code}"}
    except Exception as exc:
        return {"tool": "web_fetch", "url": url, "error": str(exc)}
    if len(raw) > MAX_FETCH_BYTES:
        return {"tool": "web_fetch", "url": url,
                "error": "Page larger than 1 MB size limit."}
    text = raw.decode("utf-8", errors="ignore")
    title_match = re.search(r"<title[^>]*>(.*?)</title>", text,
                            re.IGNORECASE | re.DOTALL)
    title = html_lib.unescape(
        re.sub(r"\s+", " ", title_match.group(1)).strip()) if title_match else ""
    body = re.sub(r"<script.*?</script>|<style.*?</style>", " ", text,
                  flags=re.IGNORECASE | re.DOTALL)
    body = re.sub(r"<[^>]+>", " ", body)
    body = html_lib.unescape(re.sub(r"\s+", " ", body)).strip()
    return {"tool": "web_fetch", "url": url, "title": title,
            "text_preview": body[:500]}


# --- LLM (only when a key is configured) --------------------------------------
def llm_summarise(instruction, tool_results):
    """Call an OpenAI-compatible chat API. Returns (text, model) or (None, error)."""
    if not OPENAI_API_KEY:
        return None, "no API key configured"
    payload = json.dumps({
        "model": OPENAI_MODEL,
        "messages": [
            {"role": "system", "content":
             "You are a helpful assistant. Summarise the tool results for "
             "the user in 2-3 short sentences, using only the tool results."},
            {"role": "user", "content":
             f"Instruction: {instruction}\nTool results: "
             f"{json.dumps(tool_results)}"},
        ],
        "temperature": 0.2,
    }).encode("utf-8")
    req = urllib.request.Request(
        f"{OPENAI_BASE_URL}/chat/completions", data=payload,
        headers={"Content-Type": "application/json",
                 "Authorization": f"Bearer {OPENAI_API_KEY}"})
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        return data["choices"][0]["message"]["content"].strip(), OPENAI_MODEL
    except Exception as exc:
        return None, str(exc)


# --- Agent: plan -> tools -> answer -------------------------------------------
def run_agent(instruction):
    tools_used = []
    tool_results = {}

    # Planner (rule-based): URL present -> web-fetch; numbers/arithmetic
    # or calculate/sum/average keywords -> calculator. Both may run.
    # Check for arithmetic on the instruction with URLs removed, so the
    # "/" in "https://..." does not falsely trigger the calculator.
    url_match = URL_RE.search(instruction)
    text_no_url = URL_RE.sub("", instruction)
    wants_calc = bool(NUMBER_RE.search(text_no_url)) or any(
        w in text_no_url.lower()
        for w in ("calculat", "sum", "average", "mean", "total", "+", "-", "*", "/"))
    if url_match:
        tools_used.append("web_fetch")
        tool_results["web_fetch"] = tool_web_fetch(url_match.group(0))
    if wants_calc:
        tools_used.append("calculator")
        tool_results["calculator"] = tool_calculator(instruction)
    if not tools_used:
        return {
            "answer": "I can help with two things: (1) calculate / summarise "
                      "numbers — e.g. 'Calculate 120 + 45 * 2' or 'Sum 10, 20, 30'; "
                      "(2) fetch a public web page — e.g. 'Fetch https://example.com'. "
                      "Please give me numbers or a URL.",
            "tools_used": [], "tool_results": {}, "llm_used": False,
            "llm_model": "", "planner": "local-rule-based"}

    # Compose the final answer: LLM if configured, otherwise rule-based.
    llm_text, llm_model = llm_summarise(instruction, tool_results)
    if llm_text:
        answer = llm_text
        llm_used, planner = True, "llm"
    else:
        parts = []
        if "calculator" in tool_results:
            c = tool_results["calculator"]
            if "result" in c:
                parts.append(f"{c.get('expression')} = {c['result']}.")
            if "count" in c:
                parts.append(
                    f"Numbers: {c['count']} values, sum {c['sum']}, "
                    f"mean {c['mean']}, min {c['min']}, max {c['max']}.")
            if "error" in c:
                parts.append(f"Calculator note: {c['error']}")
        if "web_fetch" in tool_results:
            w = tool_results["web_fetch"]
            if "error" in w:
                parts.append(f"Fetch failed: {w['error']}")
            else:
                parts.append(f"Page title: \"{w['title']}\". "
                             f"Preview: {w['text_preview']}")
        answer = " ".join(parts) if parts else "No result."
        if OPENAI_API_KEY:
            answer += " (LLM call failed, so this is the local fallback.)"
        llm_used, planner = False, "local-rule-based"

    return {"answer": answer, "tools_used": tools_used,
            "tool_results": tool_results, "llm_used": llm_used,
            "llm_model": llm_model if llm_used else "",
            "planner": planner}


# --- Web UI (single page, no external CDN) -------------------------------------
INDEX_HTML = """<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8">
<title>Agentic AI System — BSIT Part IV</title>
<style>body{font-family:sans-serif;max-width:720px;margin:2em auto;padding:0 1em}
input,button{font-size:1em;padding:.5em}input{width:70%}pre{background:#f4f4f4;padding:1em;white-space:pre-wrap}</style>
</head><body>
<h1>Agentic AI System</h1>
<p>BSIT Part IV — System and Network Administration. The agent has two tools:
<strong>calculator</strong> and <strong>web-fetch</strong>.
Try: <em>Calculate 120 + 45 * 2</em> or <em>Fetch https://example.com</em></p>
<p>Database: <strong>{{ db_label }}</strong> &nbsp;|&nbsp; Planner: <strong>{{ planner_label }}</strong></p>
<form id="f"><input id="q" placeholder="Type an instruction…" required>
<button>Ask the agent</button></form>
<pre id="out">Result will appear here.</pre>
<h2>Recent history</h2><pre id="hist"></pre>
<script>
async function loadHist(){const r=await fetch('/api/history');document.getElementById('hist').textContent=JSON.stringify(await r.json(),null,2)}
document.getElementById('f').onsubmit=async e=>{e.preventDefault();
 const q=document.getElementById('q').value;
 const r=await fetch('/api/agent',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({instruction:q})});
 document.getElementById('out').textContent=JSON.stringify(await r.json(),null,2);loadHist()};
loadHist();
</script></body></html>"""


@app.route("/")
def index():
    db_label = "MySQL" if USE_MYSQL else "SQLite (local testing fallback)"
    planner_label = "LLM (" + OPENAI_MODEL + ")" if OPENAI_API_KEY \
        else "local rule-based (no LLM key set)"
    return INDEX_HTML.replace("{{ db_label }}", db_label).replace(
        "{{ planner_label }}", planner_label)


@app.route("/health")
def health():
    return jsonify(status="ok",
                   database="MySQL" if USE_MYSQL else "SQLite",
                   llm_configured=bool(OPENAI_API_KEY),
                   llm_model=OPENAI_MODEL if OPENAI_API_KEY else "",
                   history_rows=len(list_history(limit=1000)))


@app.route("/api/history")
def api_history():
    return jsonify(list_history(limit=20))


@app.route("/api/agent", methods=["POST"])
def api_agent():
    data = request.get_json(silent=True) or {}
    instruction = str(data.get("instruction", "")).strip()
    if not instruction:
        return jsonify(error="instruction is required"), 400
    result = run_agent(instruction)
    store_history(instruction, result["tools_used"], result["tool_results"],
                  result["answer"], result["llm_used"], result["llm_model"])
    return jsonify(instruction=instruction, **result)


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=False)
