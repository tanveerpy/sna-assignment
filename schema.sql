-- MySQL schema for the Agentic AI System (run on EC2 MySQL)
-- Database: agent_db | Table: agent_history (every agent request + result)
CREATE DATABASE IF NOT EXISTS agent_db CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
USE agent_db;

CREATE TABLE IF NOT EXISTS agent_history (
    id INT AUTO_INCREMENT PRIMARY KEY,
    instruction TEXT NOT NULL,
    tools_used VARCHAR(100) NOT NULL,
    tool_results JSON,
    final_answer TEXT,
    llm_used TINYINT(1) NOT NULL DEFAULT 0,
    llm_model VARCHAR(100),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Least-privilege app user (replace 'STRONG_PASSWORD_HERE' with a password
-- you choose on the server — never commit a real password):
-- CREATE USER 'agent_user'@'localhost' IDENTIFIED BY 'STRONG_PASSWORD_HERE';
-- GRANT SELECT, INSERT ON agent_db.* TO 'agent_user'@'localhost';
-- FLUSH PRIVILEGES;

-- Check stored history:
-- SELECT id, instruction, tools_used, llm_used, created_at
-- FROM agent_history ORDER BY id DESC LIMIT 10;
