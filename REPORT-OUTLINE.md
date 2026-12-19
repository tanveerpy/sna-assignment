# Technical Report Outline — Agentic AI System
# BSIT Part IV, System and Network Administration
# Student: Tanveer Ahmed | Deadline: 18 December 2026
#
# This is the structure for the report PDF. Fill each [FILL] with the real
# value / screenshot from the live EC2 deployment — do not invent an IP,
# URL, or test result. Anything marked [FILL] below does not exist yet.

## Cover page
- Title: Cloud Infrastructure Setup for an Agentic AI System and Its Network
- Course: System and Network Administration (BSIT Part IV)
- Student: Tanveer Ahmed
- Institution: University of Sindh
- Date: [FILL: submission date]
- Cloud platform: AWS (EC2) — Azure noted as alternative (see §1)

## 1. Introduction and objectives
- What the assignment asked for (Tasks 1–6) and what was built.
- Platform choice: AWS Free Plan (account verified 2026-11-06, $100 credits,
  expires 2027-05-05). Azure for Students was tried first (2026-12-04) but
  Microsoft blocked new-account creation from the cloud browser; the same
  app/deploy works on an Azure Ubuntu VM once the account is created on a
  personal device. No EC2 instance existed before this deployment.

## 2. Cloud architecture and infrastructure specifications
- Architecture diagram: Internet → AWS VPC → public subnet → EC2 t2.micro
  → Nginx (port 80) → gunicorn/Flask (127.0.0.1:5000) → MySQL (localhost:3306).
- [FILL: diagram image]
- Instance spec table: type t2.micro (1 vCPU, 1 GiB RAM), AMI Ubuntu Server
  22.04 LTS, storage 8 GiB gp3, region [FILL], instance ID [FILL],
  private IP [FILL], public IP [FILL].
- [FILL: screenshot — EC2 Instances list, status checks 2/2 passed]

## 3. Network topology and IP configuration
- VPC, subnet, internet gateway, route table (0.0.0.0/0 → igw).
- [FILL: screenshot — VPC + route table]
- Public vs private IP: what each is used for; Flask binds localhost only.
- Security group `agentic-ai-sg` table: SSH 22 from my IP only,
  HTTP 80 and HTTPS 443 open, nothing else (MySQL 3306 not exposed).
- [FILL: screenshot — security group inbound rules]
- SSH: key-pair authentication only, `chmod 400` on the .pem, user `ubuntu`.
  [FILL: key-pair name]

## 4. Linux server configuration
- OS: Ubuntu Server 22.04 LTS. Packages: python3, python3-venv, nginx,
  mysql-server, mysql-client, ufw (installed by setup-ubuntu.sh).
- Web server: Nginx reverse proxy (nginx.conf) → 127.0.0.1:5000.
- Python: venv at /home/ubuntu/venv, requirements (Flask 3.1.3,
  PyMySQL 1.2.3, gunicorn 22.0.0).
- App service: systemd unit agentic-ai.service (gunicorn -w 2).
- [FILL: screenshots — `ufw status`, `systemctl status agentic-ai`,
  `nginx -t` output]
- Monitoring / admin commands used: `systemctl status`, `journalctl -u
  agentic-ai`, `sudo nginx -t`, `df -h`, `free -h`, `uptime`.
  [FILL: paste real outputs]

## 5. Agentic AI application architecture
- Flow: user instruction (web UI or POST /api/agent) → rule-based planner
  → tool call(s) → optional LLM summary → final answer → stored in MySQL.
- Tool 1 — calculator / data-analysis: safe AST evaluation (no eval()),
  arithmetic + count/sum/mean/min/max of the numbers in the instruction.
- Tool 2 — web-fetch: public URL only, 10 s timeout, 1 MB limit, no auth,
  returns page <title> + first 500 characters of text.
- LLM: OpenAI-compatible API, only if OPENAI_API_KEY is set
  (model OPENAI_MODEL, default gpt-4o-mini). Without a key the planner is
  local rule-based and responses are labelled llm_used=false — state
  honestly which mode the deployed test used. [FILL: LLM used? yes/no, model]
- [FILL: screenshot — home page; screenshot — one calculator answer;
  screenshot — one web-fetch answer]
- Source code: in the submission ZIP / GitHub repo (app.py, requirements.txt,
  schema.sql, nginx.conf, webapp.service, setup-ubuntu.sh). No secrets in code.

## 6. Database integration
- MySQL: database agent_db, table agent_history (id, instruction,
  tools_used, tool_results JSON, final_answer, llm_used, llm_model,
  created_at). Schema in schema.sql.
- App user `agent_user`@localhost with only SELECT, INSERT on agent_db —
  least privilege, password in the systemd service only, never in git.
- Every /api/agent call inserts one row. [FILL: screenshot — SELECT from
  agent_history showing the test rows; row count: [FILL]]
- Local testing used the SQLite fallback (agent_history.db) — clearly
  labelled; the deployed system must show "database": "MySQL" in /health.

## 7. Security configurations
- Security group: SSH from my IP only; only 22/80/443 open.
- Host firewall: ufw allow 22, 80, 443; everything else denied.
- SSH key-based auth; password login not used.
- Credentials: DB password and OPENAI_API_KEY via environment variables
  only (systemd Environment= / .env on the server); .env.example holds
  placeholders only; no API key/password in source code or in this report.
- MySQL: app user least-privilege; root only via sudo on the host.
- Backup: mysqldump to ~/agent_db-backup-<date>.sql; restore tested on a
  copy database. [FILL: backup file name + size]

## 8. Testing and deployment results
- Table: test | command / action | expected | actual | result.
  1. /health → status ok, database MySQL. [FILL: actual JSON]
  2. Calculator: "Calculate 120 + 45 * 2" → 210. [FILL: actual JSON]
  3. Web-fetch: "Fetch https://example.com" → title "Example Domain".
     [FILL: actual JSON]
  4. History: 2+ rows in agent_history. [FILL: actual count]
  5. Browser: home page loads at http://[FILL: public IP]/.
- [FILL: screenshots for each test above]
- Known limits: local planner is rule-based (no LLM) unless a key is set;
  web-fetch is limited to public HTML/text pages ≤ 1 MB; t2.micro is
  1 GiB RAM, so keep gunicorn workers at 2.

## 9. Conclusion
- What was delivered, what worked, what remains (e.g. HTTPS/TLS, LLM key
  if wanted, Azure route once the Microsoft account exists).

## Appendix
- A. setup-ubuntu.sh (full listing or repo link)
- B. nginx.conf, webapp.service
- C. schema.sql
- D. Full /health and /api/agent outputs from the live deployment [FILL]
