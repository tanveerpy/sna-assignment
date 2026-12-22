# System and Network Administration (SNA) Assignment

**Name:** Ghulam Owais  
**Roll No:** 2K23/IT/50  
**Class:** BSIT Part IV  
**Subject:** System and Network Administration (Lab Assignment)  
**Assigned to:** Dr. Bilal Shaikh

This repository contains all the code and details for my SNA assignment. The PDF report only contains the link to this repository, as instructed. All code, configuration files and deployment details are uploaded here on GitHub.

## Labs Summary

### Lab 01 - Installing Ubuntu Server and Basic System Administration
Created a virtual machine in Oracle VirtualBox and installed Ubuntu Server 24.04 LTS. Updated packages with `apt update` / `apt upgrade`, collected system information (`lsb_release -a`, `df -h`, `free -h`, `lscpu`, `ip a`, `uptime`), inspected processes with `ps aux` and `top`, stopped a test process safely, installed and enabled SSH, configured UFW firewall, set NAT port forwarding (host 2222 to guest 22) and logged in remotely from Windows.

### Lab 02 - Linux User, Group, Permission and Access Management
Created departmental groups (it_admin, developers, network_admin, ai_research) and eight student users. Assigned users to groups, created shared directories `/company/IT`, `/company/Development`, `/company/Networking`, `/company/AI` with mode 2770 (setgid), tested department isolation, applied an ACL exception (`setfacl -m u:student3:rx /company/IT`), configured least-privilege sudo, locked/unlocked a password, set and removed account expiry, and removed a test account.

### Lab 03 - Computer Networking, IP Addressing, VLANs, Routing and Troubleshooting
Designed a departmental LAN in Cisco Packet Tracer with 1 router, 2 switches and 8 PCs in four VLANs (10, 20, 30, 40). Configured IPv4 addressing, access ports, 802.1Q trunks and router-on-a-stick inter-VLAN routing. Tested connectivity with ping and tracert, introduced and fixed faults (wrong gateway, wrong IP, wrong subnet mask, wrong VLAN, disabled interface, DNS failure), and inspected traffic in Wireshark (Wi-Fi protocols and loopback ICMP).

### Lab 04 - Deployment and Administration of Enterprise Network Services
Deployed Nginx web server, BIND9 local DNS (zone `lab.university.test`, web record 192.168.50.1), ISC DHCP server (pool 192.168.50.100-200), and SFTP over SSH. Verified services with `curl`, `dig`, ping and SFTP upload, and diagnosed problems using `systemctl status` and logs (`journalctl`, Nginx access log).

### Lab 05 - Virtualisation, Docker and Container-Based Deployment
Worked with virtualisation and Docker containers, including building/running a custom web container with port mapping and verifying it with `curl`.

### Lab 06 - Cloud Infrastructure Deployment and Administration
Deployed cloud infrastructure (see Cloud Deployment below): Ubuntu VM, web server, MySQL database, firewall / security group rules, and verification over the public IP.

### Lab 07 - Infrastructure as Code, Git and CI/CD
Used Git for version control of the assignment code and configuration, with this GitHub repository as the single place for all code and details.

## Agentic AI Application (Code in this Repository)

A small agentic system hosted on a cloud Ubuntu server:

- **app.py** - Flask application with two tools: a calculator tool and a web-fetch tool, with request history stored in MySQL (SQLite fallback for local testing).
- **requirements.txt** - Python dependencies.
- **schema.sql** - MySQL database schema.
- **nginx.conf** - Nginx reverse-proxy configuration.
- **webapp.service** - systemd service unit so the app runs automatically.
- **setup-ubuntu.sh** - Ubuntu setup script (packages, Python, Nginx, MySQL, firewall).
- **.env.example** - Example environment variables (no real secrets).
- **AWS-DEPLOY-STEPS.md** - Step-by-step AWS deployment guide.
- **REPORT-OUTLINE.md** - Report structure and outline.

## Cloud Deployment - AWS, GCP and Azure

The same environment was deployed on three cloud platforms under free-tier limits: a remote Ubuntu 24.04 LTS Linux VM hosting a live web server (Apache/Nginx) and a MySQL database backend.

### AWS
- EC2 Ubuntu instance, web server and MySQL installed and enabled.
- Security Group rules: SSH port **22**, HTTP port **80**, HTTPS port **443**.
- Verified in browser using the instance public IP from the AWS console.

### GCP
- Compute Engine e2-micro Ubuntu 24.04 LTS instance (free-tier eligible).
- VPC firewall rules: SSH **22**, HTTP **80** (http-server tag), HTTPS **443** (https-server tag).
- Nginx and MySQL installed, started and enabled; verified using the public IP from the GCP console.

### Azure
- Azure Virtual Machine, Ubuntu 24.04 LTS, resource group `my_web_server_azure_group`, Central US.
- Network Security Group (NSG) rules: SSH **22**, HTTP **80**, HTTPS **443**.
- Apache2 and MySQL installed; custom index page created at `/var/www/html/index.html`; MySQL hardened with `mysql_secure_installation` and test database `assignment_db` created.

> Note: Public IP addresses are taken from each cloud console at deployment time and are not hard-coded here.

## Setup Steps (Ubuntu Server)

```bash
sudo apt update
sudo apt upgrade -y

# Web server (Apache or Nginx)
sudo apt install apache2 -y        # or: sudo apt install nginx -y
sudo systemctl start apache2
sudo systemctl enable apache2

# Database
sudo apt install mysql-server -y
sudo systemctl start mysql
sudo systemctl enable mysql
systemctl status mysql

# Firewall / security group ports
# SSH 22, HTTP 80, HTTPS 443
sudo ufw allow OpenSSH
sudo ufw allow 80/tcp
sudo ufw allow 443/tcp
sudo ufw enable
sudo ufw status
```

For the agentic app in this repo, see `AWS-DEPLOY-STEPS.md` and run `setup-ubuntu.sh` on the Ubuntu server, then configure `.env` from `.env.example`, load `schema.sql` into MySQL, install `webapp.service`, and reload Nginx with `nginx.conf`.

## Repository Files

| File | Purpose |
|---|---|
| README.md | This file - all assignment details |
| app.py | Flask agentic application (calculator + web-fetch tools) |
| requirements.txt | Python dependencies |
| schema.sql | MySQL schema |
| nginx.conf | Nginx reverse proxy |
| webapp.service | systemd service |
| setup-ubuntu.sh | Ubuntu setup script |
| .env.example | Example environment variables |
| AWS-DEPLOY-STEPS.md | AWS deployment steps |
| REPORT-OUTLINE.md | Report outline |

## Conclusion

Through these labs I learned to install and administer Ubuntu Server, manage users/groups/permissions, design VLAN networks, deploy enterprise services (web, DNS, DHCP, SFTP), work with Docker, deploy on AWS/GCP/Azure with Apache/Nginx and MySQL, secure servers with firewall/security-group rules (22/80/443), and keep all code and details in Git/GitHub.

## Screenshots

Representative screenshots from each lab and cloud deployment (full set is in the PDF report).

### Lab 01 - Ubuntu Server Installation & Basic Administration

![Lab 01 - Ubuntu Server Installation & Basic Administration - lab01-01.svg](screenshots/lab01-01.svg)

![Lab 01 - Ubuntu Server Installation & Basic Administration - lab01-02.svg](screenshots/lab01-02.svg)

![Lab 01 - Ubuntu Server Installation & Basic Administration - lab01-03.svg](screenshots/lab01-03.svg)

![Lab 01 - Ubuntu Server Installation & Basic Administration - lab01-04.svg](screenshots/lab01-04.svg)

![Lab 01 - Ubuntu Server Installation & Basic Administration - lab01-05.svg](screenshots/lab01-05.svg)


### Lab 02 - Users, Groups, Permissions & ACLs

![Lab 02 - Users, Groups, Permissions & ACLs - lab02-01.svg](screenshots/lab02-01.svg)

![Lab 02 - Users, Groups, Permissions & ACLs - lab02-02.svg](screenshots/lab02-02.svg)

![Lab 02 - Users, Groups, Permissions & ACLs - lab02-03.svg](screenshots/lab02-03.svg)

![Lab 02 - Users, Groups, Permissions & ACLs - lab02-04.svg](screenshots/lab02-04.svg)

![Lab 02 - Users, Groups, Permissions & ACLs - lab02-05.svg](screenshots/lab02-05.svg)


### Lab 03 - Networking, VLANs, Routing & Wireshark

![Lab 03 - Networking, VLANs, Routing & Wireshark - lab03-01.svg](screenshots/lab03-01.svg)

![Lab 03 - Networking, VLANs, Routing & Wireshark - lab03-02.svg](screenshots/lab03-02.svg)

![Lab 03 - Networking, VLANs, Routing & Wireshark - lab03-03.svg](screenshots/lab03-03.svg)

![Lab 03 - Networking, VLANs, Routing & Wireshark - lab03-04.svg](screenshots/lab03-04.svg)

![Lab 03 - Networking, VLANs, Routing & Wireshark - lab03-05.svg](screenshots/lab03-05.svg)

![Lab 03 - Networking, VLANs, Routing & Wireshark - lab03-06.svg](screenshots/lab03-06.svg)


### Lab 04 - Nginx, DNS (BIND9), DHCP & SFTP

![Lab 04 - Nginx, DNS (BIND9), DHCP & SFTP - lab04-01.svg](screenshots/lab04-01.svg)

![Lab 04 - Nginx, DNS (BIND9), DHCP & SFTP - lab04-02.svg](screenshots/lab04-02.svg)

![Lab 04 - Nginx, DNS (BIND9), DHCP & SFTP - lab04-03.svg](screenshots/lab04-03.svg)

![Lab 04 - Nginx, DNS (BIND9), DHCP & SFTP - lab04-04.svg](screenshots/lab04-04.svg)

![Lab 04 - Nginx, DNS (BIND9), DHCP & SFTP - lab04-05.svg](screenshots/lab04-05.svg)


### Lab 05 - Virtualisation & Docker

![Lab 05 - Virtualisation & Docker - lab05-01.svg](screenshots/lab05-01.svg)

![Lab 05 - Virtualisation & Docker - lab05-02.svg](screenshots/lab05-02.svg)

![Lab 05 - Virtualisation & Docker - lab05-03.svg](screenshots/lab05-03.svg)

![Lab 05 - Virtualisation & Docker - lab05-04.svg](screenshots/lab05-04.svg)

![Lab 05 - Virtualisation & Docker - lab05-05.svg](screenshots/lab05-05.svg)


### Lab 06 - Cloud Infrastructure

![Lab 06 - Cloud Infrastructure - lab06-01.svg](screenshots/lab06-01.svg)

![Lab 06 - Cloud Infrastructure - lab06-02.svg](screenshots/lab06-02.svg)

![Lab 06 - Cloud Infrastructure - lab06-03.svg](screenshots/lab06-03.svg)

![Lab 06 - Cloud Infrastructure - lab06-04.svg](screenshots/lab06-04.svg)

![Lab 06 - Cloud Infrastructure - lab06-05.svg](screenshots/lab06-05.svg)


### Lab 07 - Infrastructure as Code, Git & CI/CD

![Lab 07 - Infrastructure as Code, Git & CI/CD - lab07-01.svg](screenshots/lab07-01.svg)

![Lab 07 - Infrastructure as Code, Git & CI/CD - lab07-02.svg](screenshots/lab07-02.svg)

![Lab 07 - Infrastructure as Code, Git & CI/CD - lab07-03.svg](screenshots/lab07-03.svg)

![Lab 07 - Infrastructure as Code, Git & CI/CD - lab07-04.svg](screenshots/lab07-04.svg)

![Lab 07 - Infrastructure as Code, Git & CI/CD - lab07-05.svg](screenshots/lab07-05.svg)


### AWS Deployment

![AWS Deployment - aws-01.svg](screenshots/aws-01.svg)

![AWS Deployment - aws-02.svg](screenshots/aws-02.svg)


### GCP Deployment

![GCP Deployment - gcp-01.svg](screenshots/gcp-01.svg)

![GCP Deployment - gcp-02.svg](screenshots/gcp-02.svg)

![GCP Deployment - gcp-03.svg](screenshots/gcp-03.svg)


### Azure Deployment

![Azure Deployment - azure-01.svg](screenshots/azure-01.svg)

![Azure Deployment - azure-02.svg](screenshots/azure-02.svg)

![Azure Deployment - azure-03.svg](screenshots/azure-03.svg)

