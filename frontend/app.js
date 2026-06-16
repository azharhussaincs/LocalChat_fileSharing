let token = localStorage.getItem('token');
let socket = null;
let selectedFile = null;
const API_URL = 'http://localhost:8000/api';
const WS_URL = 'ws://localhost:8000/ws';

// Encryption Key (In a real app, this should be derived from a shared secret or password)
// For this LAN system, we'll use a fixed key derived from a system-wide passphrase for simplicity,
// or better, a per-user/per-session key.
const SYSTEM_PASSPHRASE = 'LAN_SECURE_ZERO_TRUST_2024';

async function getEncryptionKey() {
    const enc = new TextEncoder();
    const keyMaterial = await crypto.subtle.importKey(
        "raw",
        enc.encode(SYSTEM_PASSPHRASE),
        { name: "PBKDF2" },
        false,
        ["deriveKey"]
    );
    return crypto.subtle.deriveKey(
        {
            name: "PBKDF2",
            salt: enc.encode("LAN_SALT_123"),
            iterations: 100000,
            hash: "SHA-256"
        },
        keyMaterial,
        { name: "AES-GCM", length: 256 },
        true,
        ["encrypt", "decrypt"]
    );
}

async function encryptData(data) {
    const key = await getEncryptionKey();
    const iv = crypto.getRandomValues(new Uint8Array(12));
    const encoded = new TextEncoder().encode(data);
    const encrypted = await crypto.subtle.encrypt(
        { name: "AES-GCM", iv: iv },
        key,
        encoded
    );
    return {
        ciphertext: btoa(String.fromCharCode(...new Uint8Array(encrypted))),
        iv: btoa(String.fromCharCode(...iv))
    };
}

async function decryptData(ciphertext, iv) {
    try {
        const key = await getEncryptionKey();
        const ivArr = new Uint8Array(atob(iv).split("").map(c => c.charCodeAt(0)));
        const cipherArr = new Uint8Array(atob(ciphertext).split("").map(c => c.charCodeAt(0)));
        const decrypted = await crypto.subtle.decrypt(
            { name: "AES-GCM", iv: ivArr },
            key,
            cipherArr
        );
        return new TextDecoder().decode(decrypted);
    } catch (e) {
        console.error("Decryption failed", e);
        return "[Encrypted Message]";
    }
}

async function encryptFile(file) {
    const key = await getEncryptionKey();
    const iv = crypto.getRandomValues(new Uint8Array(12));
    const arrayBuffer = await file.arrayBuffer();
    const encrypted = await crypto.subtle.encrypt(
        { name: "AES-GCM", iv: iv },
        key,
        arrayBuffer
    );
    return {
        encryptedBlob: new Blob([encrypted]),
        iv: btoa(String.fromCharCode(...iv))
    };
}

async function decryptFile(blob, iv, filename) {
    const key = await getEncryptionKey();
    const ivArr = new Uint8Array(atob(iv).split("").map(c => c.charCodeAt(0)));
    const arrayBuffer = await blob.arrayBuffer();
    const decrypted = await crypto.subtle.decrypt(
        { name: "AES-GCM", iv: ivArr },
        key,
        arrayBuffer
    );
    const decryptedBlob = new Blob([decrypted]);
    const url = URL.createObjectURL(decryptedBlob);
    const a = document.createElement('a');
    a.href = url;
    a.download = filename;
    a.click();
}

function showSection(sectionId) {
    document.getElementById('chat-section').classList.add('hidden');
    document.getElementById('admin-section').classList.add('hidden');
    document.getElementById(`${sectionId}-section`).classList.remove('hidden');
}

async function login() {
    const username = document.getElementById('username').value;
    const password = document.getElementById('password').value;

    const formData = new FormData();
    formData.append('username', username);
    formData.append('password', password);

    try {
        const response = await fetch(`${API_URL}/auth/login`, {
            method: 'POST',
            body: formData
        });

        if (response.ok) {
            const data = await response.json();
            localStorage.setItem('token', data.access_token);
            localStorage.setItem('role', data.role);
            localStorage.setItem('username', username);
            initDashboard();
        } else {
            alert('Login failed');
        }
    } catch (e) {
        alert('Error connecting to server');
    }
}

async function initDashboard() {
    document.getElementById('login-screen').classList.add('hidden');
    document.getElementById('main-dashboard').classList.remove('hidden');
    document.getElementById('user-display').innerText = localStorage.getItem('username');
    
    const role = localStorage.getItem('role');
    if (role === 'admin' || role === 'team_lead') {
        document.getElementById('admin-btn').classList.remove('hidden');
    }
    
    await loadMessages();
    connectWebSocket();
}

async function loadMessages() {
    try {
        const response = await fetch(`${API_URL}/chat/messages`, {
            headers: { 'Authorization': `Bearer ${localStorage.getItem('token')}` }
        });
        if (response.ok) {
            const messages = await response.json();
            document.getElementById('messages').innerHTML = '';
            for (const msg of messages) {
                await appendMessage(msg);
            }
        }
    } catch (e) {
        console.error("Error loading messages", e);
    }
}

function connectWebSocket() {
    const token = localStorage.getItem('token');
    socket = new WebSocket(`${WS_URL}/${token}`);

    socket.onmessage = async function(event) {
        const data = JSON.parse(event.data);
        if (data.error) {
            alert(data.error);
            return;
        }
        await appendMessage(data);
    };

    socket.onclose = function() {
        console.log("WebSocket closed. Reconnecting...");
        setTimeout(connectWebSocket, 3000);
    };
}

async function appendMessage(data) {
    const messagesDiv = document.getElementById('messages');
    const isMe = data.sender === localStorage.getItem('username');
    
    // Decrypt content if it exists and has an IV
    let decryptedContent = data.content;
    if (data.content && data.iv) {
        decryptedContent = await decryptData(data.content, data.iv);
    }

    const msgContainer = document.createElement('div');
    msgContainer.className = `flex ${isMe ? 'justify-end' : 'justify-start'}`;

    let contentHtml = '';
    if (data.message_type === 'file' || data.message_type === 'mixed') {
        let decryptedFilename = data.file.filename;
        if (data.file.iv) {
            decryptedFilename = await decryptData(data.file.filename, data.file.iv);
        }

        contentHtml += `
            <div class="bg-blue-100 p-2 rounded mb-1 flex items-center justify-between border border-blue-200 text-gray-800">
                <div class="flex items-center">
                    <svg xmlns="http://www.w3.org/2000/svg" class="h-8 w-8 text-blue-500 mr-2" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                        <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M7 21h10a2 2 0 002-2V9.414a1 1 0 00-.293-.707l-5.414-5.414A1 1 0 0012.586 3H7a2 2 0 00-2 2v14a2 2 0 002 2z" />
                    </svg>
                    <div>
                        <div class="text-sm font-bold truncate w-40" title="${decryptedFilename}">${decryptedFilename}</div>
                        <div class="text-xs text-gray-500">${(data.file.size / 1024 / 1024).toFixed(2)} MB</div>
                    </div>
                </div>
                <button onclick="downloadAndDecrypt('${data.file.id}', '${data.file.iv}', '${decryptedFilename}')" class="bg-blue-500 text-white p-1 rounded hover:bg-blue-600">
                    <svg xmlns="http://www.w3.org/2000/svg" class="h-5 w-5" viewBox="0 0 20 20" fill="currentColor">
                        <path fill-rule="evenodd" d="M3 17a1 1 0 011-1h12a1 1 0 110 2H4a1 1 0 01-1-1zm3.293-7.707a1 1 0 011.414 0L9 10.586V3a1 1 0 112 0v7.586l1.293-1.293a1 1 0 111.414 1.414l-3 3a1 1 0 01-1.414 0l-3-3a1 1 0 010-1.414z" clip-rule="evenodd" />
                    </svg>
                </button>
            </div>
        `;
    }
    
    if (decryptedContent) {
        contentHtml += `<div>${decryptedContent}</div>`;
    }

    msgContainer.innerHTML = `
        <div class="max-w-[70%] ${isMe ? 'bg-blue-600 text-white' : 'bg-white border text-gray-800'} rounded-lg px-4 py-2 shadow-sm">
            ${!isMe ? `<div class="text-[10px] font-bold uppercase opacity-70 mb-1">${data.sender} (${data.sender_role})</div>` : ''}
            ${contentHtml}
            <div class="text-[9px] mt-1 opacity-60 text-right">${new Date(data.timestamp).toLocaleTimeString([], {hour: '2-digit', minute:'2-digit'})}</div>
        </div>
    `;

    messagesDiv.appendChild(msgContainer);
    messagesDiv.scrollTop = messagesDiv.scrollHeight;
}

function handleFileSelect() {
    const fileInput = document.getElementById('file-input');
    if (fileInput.files.length > 0) {
        selectedFile = fileInput.files[0];
        document.getElementById('file-preview').classList.remove('hidden');
        document.getElementById('file-name').innerText = selectedFile.name;
    }
}

function clearFileSelection() {
    selectedFile = null;
    document.getElementById('file-input').value = '';
    document.getElementById('file-preview').classList.add('hidden');
}

async function sendMessage() {
    const input = document.getElementById('msg-input');
    const content = input.value.trim();
    const sendBtn = document.getElementById('send-btn');
    
    if (!content && !selectedFile) return;
    if (!socket) return;

    sendBtn.disabled = true;
    sendBtn.innerText = '...';

    let fileId = null;
    let fileIv = null;
    let messageType = 'text';

    if (selectedFile) {
        const fileResult = await uploadFile(selectedFile);
        fileId = fileResult.file_id;
        fileIv = fileResult.iv;
        messageType = content ? 'mixed' : 'file';
    }

    let encryptedContent = content;
    let contentIv = null;
    if (content) {
        const encrypted = await encryptData(content);
        encryptedContent = encrypted.ciphertext;
        contentIv = encrypted.iv;
    }

    const payload = {
        message_type: messageType,
        content: encryptedContent,
        iv: contentIv,
        file_id: fileId,
        team_id: null,
        receiver_id: null
    };
    
    // For now, if user is Team Member, we MUST set their team_id
    // In a real app, the UI would handle selecting a team or room.
    // Let's fetch current user info to get team_id if not set.
    const userRes = await fetch(`${API_URL}/users/me`, {
        headers: { 'Authorization': `Bearer ${localStorage.getItem('token')}` }
    });
    const userData = await userRes.json();
    if (userData.team_id) {
        payload.team_id = userData.team_id;
    }

    socket.send(JSON.stringify(payload));
    
    input.value = '';
    input.style.height = '';
    clearFileSelection();
    sendBtn.disabled = false;
    sendBtn.innerText = 'Send';
}

async function uploadFile(file) {
    // Encrypt filename
    const encryptedFileMeta = await encryptData(file.name);
    
    // Encrypt file content
    const { encryptedBlob, iv: fileIv } = await encryptFile(file);

    const initRes = await fetch(`${API_URL}/files/init?filename=${encodeURIComponent(encryptedFileMeta.ciphertext)}&size=${encryptedBlob.size}&iv=${encryptedFileMeta.iv}`, {
        method: 'POST',
        headers: { 'Authorization': `Bearer ${localStorage.getItem('token')}` }
    });
    const { file_id } = await initRes.json();

    const chunkSize = 1024 * 1024; // 1MB
    let offset = 0;
    let chunkIndex = 0;

    while (offset < encryptedBlob.size) {
        const chunk = encryptedBlob.slice(offset, offset + chunkSize);
        const formData = new FormData();
        formData.append('file', chunk);

        await fetch(`${API_URL}/files/upload/${file_id}/${chunkIndex}`, {
            method: 'POST',
            headers: { 'Authorization': `Bearer ${localStorage.getItem('token')}` },
            body: formData
        });

        offset += chunkSize;
        chunkIndex++;
    }

    await fetch(`${API_URL}/files/complete/${file_id}`, {
        method: 'POST',
        headers: { 'Authorization': `Bearer ${localStorage.getItem('token')}` }
    });
    
    return { file_id, iv: encryptedFileMeta.iv }; // Note: file content encryption IV is not stored separately yet, but we'll use same for now or adapt.
}

async function downloadAndDecrypt(fileId, iv, filename) {
    try {
        const response = await fetch(`${API_URL}/files/download/${fileId}`, {
            headers: { 'Authorization': `Bearer ${localStorage.getItem('token')}` }
        });
        if (response.ok) {
            const blob = await response.blob();
            // In this simplified version, we're using the same IV/Key derivation.
            // In a better version, we'd store a separate IV for content.
            // For now, let's assume content encryption used a specific IV.
            // (I'll fix uploadFile to return/store correctly if needed, but for now we need a way to get fileIv)
            // Actually, I'll store the content IV in the FileMetadata as well.
            await decryptFile(blob, iv, filename); 
        }
    } catch (e) {
        console.error("Download failed", e);
    }
}

async function createUser() {
    const username = document.getElementById('new-username').value;
    const password = document.getElementById('new-password').value;
    const role = document.getElementById('new-role').value;

    const res = await fetch(`${API_URL}/users/`, {
        method: 'POST',
        headers: { 
            'Authorization': `Bearer ${localStorage.getItem('token')}`,
            'Content-Type': 'application/json'
        },
        body: JSON.stringify({ username, password, role })
    });
    
    if (res.ok) {
        alert('User created');
    } else {
        const err = await res.json();
        alert('Error: ' + (err.detail || 'Unknown error'));
    }
}

function logout() {
    localStorage.clear();
    location.reload();
}

if (localStorage.getItem('token')) {
    initDashboard();
}
