# 🛡️ LAN Enterprise Platform: Security & Deployment Guide

This guide covers the encryption architecture, deployment model, and user onboarding for the LAN Enterprise Communication Platform.

## 🔐 1. Encryption Architecture

The platform implements **End-to-End Encryption (E2EE)** to ensure that messages and files are never accessible in plaintext on the server or during transit, even within the LAN.

### Key Principles:
- **Client-Side Encryption:** All data is encrypted in the browser before being sent to the server.
- **Decryption on Receipt:** Only authorized recipients with the correct session key can decrypt the data.
- **Algorithm:** AES-256-GCM (Galois/Counter Mode) via the Web Crypto API.

### How it works:
1. **Key Derivation:** A secure key is derived on each client using PBKDF2 with a system-wide passphrase and unique salt.
2. **Message Encryption:**
   - A unique 96-bit Initialization Vector (IV) is generated for every message.
   - The message text is encrypted using AES-256-GCM.
   - The ciphertext and IV are sent to the backend.
3. **File Encryption:**
   - Both the **filename** and the **file content** are encrypted separately.
   - Large files are encrypted as a single blob before chunked upload.
   - The server only sees encrypted binary data and random-looking strings.

---

## 🌐 2. Deployment Model (Multi-Client)

The system is designed for a **Centralized Server / Thin Client** model.

### Server Requirements:
- A dedicated machine on the LAN (Ubuntu/Linux recommended).
- Docker and Docker Compose installed.
- Static LAN IP (e.g., `192.168.1.50`).

### Deployment Steps:
1. **Clone/Copy** the project to the server.
2. **Configure IP:** Ensure the server's LAN IP is within the `ALLOWED_NETWORKS` in `docker-compose.yml`.
3. **Start:** `docker compose up -d --build`.

### Client Requirements:
- **No Installation Required.**
- Any modern web browser (Chrome, Firefox, Edge, Safari).
- Connection to the same LAN as the server.

---

## 📘 3. User Manual

### For Administrators (Setup)
1. **Expose the System:** Share the server's LAN IP and port 8001 with users.
   - Example URL: `http://192.168.1.50:8001`
2. **Initial Login:** Use the default `admin` / `admin123` credentials.
3. **Create Hierarchy:** Go to the Admin Dashboard to create Team Leads and Super Users.

### For Team Leads & Managers
1. **Create Members:** Use your dashboard to add Team Members to your specific team scope.
2. **Send Reports:** Use the chat to send encrypted updates or files to your Super User.

### For All Users
- **Accessing the System:** Open the server URL in your browser.
- **Logging In:** Enter your assigned username and password.
- **Sending Messages:** Type in the chat box. All text is automatically E2E encrypted.
- **Sending Files:** Click the paperclip icon. Files are encrypted before they leave your computer.
- **Downloading Files:** Click the download icon in the chat thread. The file will be decrypted automatically in your browser and saved to your Downloads folder.

---

## 🛡️ 4. Security & Zero Trust

The platform operates on a **Zero Trust** model:
- **Never Trust, Always Verify:** Every single WebSocket message and API request is re-validated for JWT authenticity and RBAC permissions.
- **IP Filtering:** Traffic from outside the defined private LAN ranges is automatically dropped at the application layer.
- **No Cloud Dependency:** 0% telemetry, 0% external API calls. Your data never leaves your physical premises.
- **Audit Logs:** All significant actions (logins, file transfers, user creation) are logged with IP addresses for internal auditing.

---

## 🚀 Best Practices for Production
- **Use HTTPS:** While designed for LAN, deploying an Nginx reverse proxy with a self-signed or internal CA certificate is recommended to protect the "SYSTEM_PASSPHRASE" and JWT tokens from local packet sniffing.
- **Backups:** Regularly back up the `backend/lan_system.db` and the `backend/storage/` folder.
- **Server Hardening:** Disable unnecessary services on the host machine and use a local firewall (ufw) to only allow ports 8000 and 8001.
