# LAN Enterprise Communication Platform

A secure, offline, LAN-only enterprise communication platform featuring real-time messaging, role-based access control (RBAC), and chunked file sharing.

## 🚀 Quick Start

Ensure you have Docker and Docker Compose installed.

### 1. Start the System
Run the following command in the project root:
```bash
docker compose up -d --build
```

### 2. Access the Platform
- **Frontend (Web Dashboard):** [http://localhost:8001](http://localhost:8001)
- **Backend API Docs:** [http://localhost:8000/docs](http://localhost:8000/docs)

## 🔐 Default Login Details
- **Username:** `admin`
- **Password:** `admin123`
- **Role:** Admin

*Note: The admin can create other users (Super User, Team Lead, Team Manager, Team Member) through the Admin Dashboard.*

## ✨ Features

- **Real-time Messaging:** WebSocket-based chat with role-aware routing.
- **RBAC System:** Strict hierarchy (Admin, Super User, Team Lead, Team Manager, Team Member).
- **File Sharing:** Chunked streaming for large files with resumable uploads.
- **LAN Isolation:** Built-in middleware to block all non-private/non-local traffic.
- **Offline Operation:** Works entirely without internet dependency.

## 🧑‍💼 Roles & Hierarchy

1. **Admin:** Full system control and user management.
2. **Super User:** Views and receives reports from Team Leads.
3. **Team Lead:** Manages teams and sends updates to Super User.
4. **Team Manager:** Manages assigned Team Members.
5. **Team Member:** Communication restricted to team boundaries.

## 🛠 Project Structure

- `/backend`: FastAPI application, WebSocket manager, and SQL database logic.
- `/frontend`: Minimalistic JS/HTML dashboard for chat and file sharing.
- `docker-compose.yml`: Orchestration for backend and frontend services.

## 🔒 Security & Encryption
- **End-to-End Encryption (E2EE):** AES-256-GCM encryption for all messages and files.
- **Zero Trust Architecture:** Continuous verification of every request and WebSocket message.
- **LAN Isolation:** Built-in middleware to block all non-private/non-local traffic.
- **No Cloud Dependency:** 100% offline, no telemetry or external SDKs.

For more details on security architecture and multi-client deployment, see [SECURITY_AND_DEPLOYMENT.md](SECURITY_AND_DEPLOYMENT.md).
# LocalChat_fileSharing
