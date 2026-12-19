#!/bin/bash
# Agentic AI System — Ubuntu 22.04 setup (AWS EC2 t2.micro, single server)
# Run as the ubuntu user on the EC2 instance.
# No password, API key or public IP is hard-coded here — you set the
# MySQL password yourself at step 4 and put it in the service file.
set -e

# 1) System + Python + Nginx + MySQL server on the same instance
# Non-interactive so apt upgrade cannot hang on a needrestart prompt.
export DEBIAN_FRONTEND=noninteractive
export NEEDRESTART_MODE=a
sudo -E apt-get update && sudo -E apt-get upgrade -y
sudo -E apt-get install -y python3 python3-venv python3-pip nginx mysql-server mysql-client ufw

# 2) Firewall — allow SSH, HTTP and HTTPS only (deny everything else)
sudo ufw allow 22/tcp
sudo ufw allow 80/tcp
sudo ufw allow 443/tcp
sudo ufw --force enable
sudo ufw status

# 3) App — copy agentic-ai/ to /home/ubuntu/agentic-ai first (scp),
#    then install its requirements into a venv at /home/ubuntu/venv
cd /home/ubuntu
python3 -m venv venv
./venv/bin/pip install -r agentic-ai/requirements.txt

# 4) Database — create agent_db and the agent_history table
sudo mysql < agentic-ai/schema.sql

# 5) Create the least-privilege app user — run these two lines yourself,
#    replacing STRONG_PASSWORD_HERE with a strong password you choose:
#    sudo mysql -e "CREATE USER 'agent_user'@'localhost' IDENTIFIED BY 'STRONG_PASSWORD_HERE';"
#    sudo mysql -e "GRANT SELECT, INSERT ON agent_db.* TO 'agent_user'@'localhost'; FLUSH PRIVILEGES;"
#    Then put that same password in the service file (DB_PASSWORD) — never
#    commit a real password to git.

# 6) Install the service + Nginx config, then start
sudo cp agentic-ai/webapp.service /etc/systemd/system/agentic-ai.service
sudo cp agentic-ai/nginx.conf /etc/nginx/sites-available/agentic-ai
sudo ln -sf /etc/nginx/sites-available/agentic-ai /etc/nginx/sites-enabled/
sudo rm -f /etc/nginx/sites-enabled/default
sudo systemctl daemon-reload
sudo nginx -t && sudo systemctl reload nginx

echo "Next: edit DB_PASSWORD in /etc/systemd/system/agentic-ai.service, then:"
echo "  sudo systemctl daemon-reload && sudo systemctl enable --now agentic-ai"
echo "  sudo systemctl status agentic-ai --no-pager"
echo "Then open http://<EC2-PUBLIC-IP>/ and check http://<EC2-PUBLIC-IP>/health"
echo "It must show \"database\": \"MySQL\" before you put the URL in the report."
