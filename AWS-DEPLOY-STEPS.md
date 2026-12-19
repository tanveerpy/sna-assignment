# AWS Deploy Steps — Agentic AI System (EC2, Ubuntu 22.04)

Primary route: **AWS EC2 t2.micro, Ubuntu Server 22.04 LTS**, in the AWS Free
Plan account already verified 2026-11-06 ($100 credits, expires 2027-05-05).
No EC2 instance exists yet — these steps create it.

> Azure alternative: Azure for Students ($100 / 12 months, no card) was the
> first choice, but on 2026-12-04 Microsoft blocked new Microsoft-account
> creation from the cloud browser ("Account creation has been blocked — We
> have detected some unusual activity"). Tanveer must create the Microsoft
> account himself on his own device/network first (available names found:
> tanveer.ahmed121@outlook.com, tanveerahmed.it@outlook.com), then verify
> with his University of Sindh email. If he does that, the same app,
> setup script, Nginx config and systemd service work on an Azure Ubuntu VM
> with only the VPC/security-group names changed.

## 0. What you need before you start (Tanveer)

- [ ] Sign in to the AWS console (the Free Plan account from 2026-11-06).
- [ ] A key pair you create in the console — download the `.pem` file once
      and keep it private. This task does **not** create it for you.
- [ ] Your public IP (for the SSH rule): check it at the time, e.g. `curl ifconfig.me`.
- [ ] Decide on the LLM: **no key needed** — the app runs on the local
      rule-based planner. Only add `OPENAI_API_KEY` if you want a real LLM;
      never paste a key into the report or into git.

## 1. VPC / network (AWS console)

1. Region: pick one and write it down, e.g. `eu-west-1` — use the same region
   for every step. **[FILL: region]**
2. VPC: use the default VPC, or create one with a public subnet
   (e.g. `10.0.0.0/16`, public subnet `10.0.1.0/24`, internet gateway attached,
   route `0.0.0.0/0 -> igw`). Take a screenshot of the VPC + route table.
3. Security group `agentic-ai-sg` (screenshot this):
   | Type | Port | Source | Why |
   |---|---|---|---|
   | SSH | 22 | **My IP only** (`<your-public-ip>/32`) | admin only, never `0.0.0.0/0` |
   | HTTP | 80 | `0.0.0.0/0` | public web UI |
   | HTTPS | 443 | `0.0.0.0/0` | public web UI (if/when TLS is added) |
   | (nothing else) | — | — | MySQL 3306 is **not** opened; it stays on localhost |

## 2. Launch the EC2 instance

1. EC2 → Launch instance. Name: `agentic-ai-ubuntu`.
2. AMI: **Ubuntu Server 22.04 LTS (HVM), SSD Volume Type**, 64-bit (x86).
3. Instance type: **t2.micro** (1 vCPU, 1 GiB RAM — Free Tier eligible).
4. Key pair: select the key pair from step 0. **Screenshot the key-pair name.**
5. Network: the VPC/subnet from step 1, auto-assign public IP **enabled**,
   security group `agentic-ai-sg`.
6. Storage: 8 GiB gp3 (Free Tier default).
7. Launch. Wait for status checks: **2/2 passed**. Note the instance ID,
   **private IP** and **public IP** — these go in the report, do **not**
   invent them here. **[FILL: instance ID, private IP, public IP]**

Screenshot: EC2 Instances list showing the running instance + its public IP.

## 3. SSH in (key-based only — no password login)

```bash
chmod 400 ~/path/to/<key-pair>.pem
ssh -i ~/path/to/<key-pair>.pem ubuntu@<EC2-PUBLIC-IP>
```

Screenshot: the SSH login banner / prompt on the instance.
If SSH fails: check the security group (22 from your IP only), the key
permissions (`400`), and that you used user `ubuntu`, not `root`/`ec2-user`.

## 4. Copy the app and run the setup script

From your laptop (in `~/workspace/cloud-assignment/`):

```bash
scp -i ~/path/to/<key-pair>.pem -r agentic-ai ubuntu@<EC2-PUBLIC-IP>:/home/ubuntu/agentic-ai
ssh -i ~/path/to/<key-pair>.pem ubuntu@<EC2-PUBLIC-IP>
```

On the instance:

```bash
cd /home/ubuntu
bash agentic-ai/setup-ubuntu.sh
```

This installs Python 3, Nginx, MySQL Server, ufw; allows 22/80/443 only;
creates the venv and installs requirements; creates `agent_db` /
`agent_history`; installs the Nginx site and the systemd service.
It **stops** before starting the app so you set the DB password first.

Screenshot: the end of the setup script output + `sudo ufw status`.

## 5. MySQL user + password (on the instance)

```bash
sudo mysql -e "CREATE USER 'agent_user'@'localhost' IDENTIFIED BY 'STRONG_PASSWORD_HERE';"
sudo mysql -e "GRANT SELECT, INSERT ON agent_db.* TO 'agent_user'@'localhost'; FLUSH PRIVILEGES;"
sudo mysql -e "SHOW TABLES FROM agent_db;"
```

Replace `STRONG_PASSWORD_HERE` with a strong password you choose.
Screenshot: `SHOW TABLES` showing `agent_history` (do **not** screenshot
the password itself).

## 6. Start the app

```bash
sudo nano /etc/systemd/system/agentic-ai.service
# set DB_PASSWORD=<the password from step 5>  (and OPENAI_API_KEY only if used)
sudo systemctl daemon-reload
sudo systemctl enable --now agentic-ai
sudo systemctl status agentic-ai --no-pager
sudo nginx -t && sudo systemctl reload nginx
```

Screenshot: `systemctl status agentic-ai` showing `active (running)`.

## 7. Test (on the instance, then from your laptop)

```bash
# On the instance:
curl -s http://127.0.0.1:5000/health
curl -s -X POST http://127.0.0.1:5000/api/agent \
  -H 'Content-Type: application/json' \
  -d '{"instruction": "Calculate 120 + 45 * 2"}'
curl -s -X POST http://127.0.0.1:5000/api/agent \
  -H 'Content-Type: application/json' \
  -d '{"instruction": "Fetch https://example.com"}'

# From your laptop / browser:
curl -s http://<EC2-PUBLIC-IP>/health
# open http://<EC2-PUBLIC-IP>/ in a browser and try both examples in the UI
```

Expected: `/health` shows `"database": "MySQL"`, `"status": "ok"`.
The calculator call returns `"result": 210` and `tools_used: ["calculator"]`;
the fetch call returns the example.com title and `tools_used: ["web_fetch"]`.
If the planner was local, `llm_used` is `false` — that is correct, do not
claim an LLM ran.

Screenshot: browser showing the app home page + one agent answer.

## 8. Verify the database stored the history

```bash
sudo mysql -e "SELECT id, instruction, tools_used, llm_used, created_at FROM agent_db.agent_history ORDER BY id DESC LIMIT 10;"
```

Screenshot: the query output showing at least the two test rows above.
**[FILL: paste the actual row count / output in the report]**

## 9. Backup (assignment Task 6 — demonstrate it)

```bash
sudo mysqldump agent_db > ~/agent_db-backup-$(date +%F).sql
ls -lh ~/agent_db-backup-*.sql
# Restore test (on a copy, not over the live DB):
# sudo mysql -e "CREATE DATABASE agent_db_restore;"
# sudo mysql agent_db_restore < ~/agent_db-backup-<date>.sql
```

Screenshot: the `mysqldump` file listing.

## 10. What to record for the report (do not invent)

- [ ] EC2 instance ID, private IP, public IP, region, AMI name
- [ ] Security group rules (screenshot)
- [ ] `ufw status` output
- [ ] `systemctl status agentic-ai` output
- [ ] `/health` JSON (must say MySQL)
- [ ] Both `/api/agent` test outputs (calculator + web-fetch)
- [ ] MySQL `agent_history` rows (screenshot)
- [ ] Public URL: `http://<EC2-PUBLIC-IP>/` **[FILL after step 7]**
