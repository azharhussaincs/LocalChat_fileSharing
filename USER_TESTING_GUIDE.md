# 🧪 LAN Enterprise Platform: Professional Multi-Device Testing Guide

This comprehensive manual provides a structured, enterprise-grade procedure for QA engineers and administrators to verify the deployment, security, and functionality of the LAN Enterprise Communication Platform.

---

## 1. System Overview
The LAN Enterprise Platform is a unified, offline-first collaboration suite designed for high-security environments.
- **Unified Stream:** Chat and File Sharing merged into a single "WhatsApp-style" conversation flow.
- **End-to-End Encryption (E2EE):** AES-256-GCM encryption performed client-side; keys never touch the server.
- **Zero Trust Security:** Continuous identity and context verification (JWT, Role, LAN IP) for every transaction.
- **RBAC:** Strict hierarchical permissions (Admin, Super User, Team Lead, Manager, Member).
- **LAN Isolation:** Hard-blocked external traffic; operates 100% offline.

---

## 2. Pre-Deployment Requirements

### 🖥️ Server Node (Linux/Docker)
- [ ] **Orchestration:** Docker Engine and Docker Compose (V2 preferred) installed.
- [ ] **Deployment:** Start the full stack using:
  ```bash
  docker compose up -d --build
  ```
- [ ] **IP Discovery:** Identify the server's LAN address for client access:
  ```bash
  ip a | grep "inet " | grep -v "127.0.0.1"
  ```
  *(Example: `10.0.0.15` or `192.168.1.50`)*

### 📱 Client Devices
- [ ] **Connectivity:** Devices (PC, Tablet, Mobile) must be on the same subnet/VLAN.
- [ ] **Software:** Modern browser (Chrome 90+, Firefox 80+, or Edge) required for Web Crypto API support.
- [ ] **Zero-Footprint:** No client software installation required.

---

## 3. System Access & Connectivity

### Cross-Device Access
From a client device, navigate to: `http://<SERVER_LAN_IP>:8001`

### Connectivity Troubleshooting
| Issue | Diagnostic Command | Resolution |
|-------|--------------------|------------|
| **Host Unreachable** | `ping <SERVER_LAN_IP>` | Check network cables/Wi-Fi connection. |
| **Connection Refused** | `curl -I http://<SERVER_IP>:8001` | Ensure Docker container is running (`docker ps`). |
| **Firewall Block** | `sudo ufw status` | Open ports: `sudo ufw allow 8001/tcp` and `sudo ufw allow 8000/tcp`. |

---

## 4. Authentication & Session Testing

### Multi-Device Simultaneous Login
1. **Device A (PC):** Login as `admin` (Pass: `admin123`).
2. **Device B (Mobile):** Login as `admin`.
3. **Verification:** Both sessions must remain active. Actions on Device A should not invalidate Device B's session.

### Role-Based Login Verification
1. Login as **Admin**. Use the Dashboard to create a **Team Lead** user.
2. Logout and login as the new **Team Lead**.
3. **Expected:** UI must dynamically adjust (e.g., Lead sees "Manage Team" but not "System Settings").

---

## 5. Real-Time Chat & Sync (Multi-Node)

### WebSocket Synchronization
1. Open the same chat thread on **three different devices**.
2. Send a text message from **Device 1**.
3. **Verification:** Message must appear on **Device 2** and **Device 3** in <150ms without page refresh.

### Team Isolation Test
1. **User A (Team Alpha):** Send a message.
2. **User B (Team Beta):** Verify they **cannot** see User A's message or even the existence of Team Alpha's chat.

---

## 6. Unified File Sharing Testing

### Large File Handling
1. **Upload:** Attach a file **>50MB** from a PC. Add the caption: *"Enterprise Report v1"*.
2. **Streaming:** Observe the progress bar.
3. **Unified View:** Verify the file and caption appear in **one single bubble**.
4. **Cross-Device Download:** Open the same chat on a **Mobile Device** and download the file. Verify integrity.

---

## 7. Security & Zero Trust Validation

### A. Encryption Verification (Database Audit)
To ensure data is not stored in plaintext, run this on the server:
```bash
docker exec -it end-to-end-chatsharing-backend-1 sqlite3 lan_system.db "SELECT content, file_path FROM messages LIMIT 5;"
```
- **Audit Criteria:** `content` must show Base64 ciphertext. `file_path` should point to a hashed filename.

### B. Zero Trust Enforcement
1. **JWT Validation:** Manually clear `localStorage` in the browser console. Any subsequent click must trigger an immediate 401/Redirect to Login.
2. **IP/Network Validation:** Attempt to access the backend API from a device outside the `ALLOWED_NETWORKS` range defined in `docker-compose.yml`.
   - **Expected:** Backend returns `403 Forbidden`.

---

## 8. Network Stability & Offline Mode
1. **The "Blackout" Test:** Unplug the server's internet (WAN) cable.
2. **Action:** Send a 10MB file and a stream of 10 messages.
3. **Result:** All operations must succeed. This confirms zero dependency on external cloud/STUN/TURN services.

---

## 9. Role-Based Access Control (RBAC) Matrix

| Feature | Admin | Super User | Team Lead | Member |
|---------|:---:|:---:|:---:|:---:|
| Create Team Leads | ✅ | ❌ | ❌ | ❌ |
| Create Team Members | ✅ | ❌ | ✅ | ❌ |
| View All System Logs | ✅ | ✅ | ❌ | ❌ |
| Chat Across Teams | ✅ | ✅ | ❌ | ❌ |
| File Upload (Own Team)| ✅ | ✅ | ✅ | ✅ |
| Access Admin Panel | ✅ | ❌ | ❌ | ❌ |

---

## 10. Common Issues & Troubleshooting
- **WebSocket Disconnects:** Ensure the client is not using a VPN or Proxy that blocks port 8000.
- **File Permissions:** If uploads fail, run `chmod -R 777 backend/storage` on the server.
- **IP Change:** If the server reboots and gets a new LAN IP, update the client URL and ensure `ALLOWED_NETWORKS` in `docker-compose.yml` covers the new range.

---

## 11. Final Success Criteria
The system is deemed **Production Ready** for the enterprise when:
1. [ ] Messages sync instantly across 3+ different device types.
2. [ ] Backend database audit confirms 0% plaintext message storage.
3. [ ] Role restrictions are enforced at the API level (403 on unauthorized attempts).
4. [ ] System remains fully operational with the internet physically disconnected.

**Target Met:** *Slack-like UX with WhatsApp-grade security in a totally isolated LAN environment.*
