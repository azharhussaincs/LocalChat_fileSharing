from fastapi import APIRouter, WebSocket, WebSocketDisconnect, Depends, HTTPException, status
from sqlalchemy.orm import Session
from ..db.session import get_db
from ..db.models import User, Message, UserRole, MessageType
from ..services.websocket_manager import manager
from ..core.security import get_current_user
from jose import jwt, JWTError
from ..core.config import settings
import json
import ipaddress

from typing import Optional, List

router = APIRouter()

@router.get("/messages")
async def get_messages(
    team_id: Optional[str] = None, 
    receiver_id: Optional[str] = None, 
    db: Session = Depends(get_db), 
    current_user: User = Depends(get_current_user)
):
    query = db.query(Message)
    
    # RBAC filtering
    if current_user.role == UserRole.TEAM_MEMBER:
        # Team Members can only see their team's messages
        query = query.filter(Message.team_id == current_user.team_id)
    else:
        if team_id:
            query = query.filter(Message.team_id == team_id)
        if receiver_id:
            query = query.filter(
                ((Message.sender_id == current_user.id) & (Message.receiver_id == receiver_id)) |
                ((Message.sender_id == receiver_id) & (Message.receiver_id == current_user.id))
            )
            
    messages = query.order_by(Message.timestamp.asc()).all()
    
    result = []
    for msg in messages:
        m_dict = {
            "id": msg.id,
            "sender": msg.sender.username,
            "sender_role": msg.sender.role.value,
            "message_type": msg.message_type.value,
            "content": msg.content,
            "iv": msg.iv,
            "timestamp": str(msg.timestamp),
            "file": None
        }
        if msg.file:
            m_dict["file"] = {
                "id": msg.file.id,
                "filename": msg.file.filename,
                "size": msg.file.size,
                "iv": msg.file.iv
            }
        result.append(m_dict)
    return result

def is_lan_ip(ip_str: str) -> bool:
    try:
        ip = ipaddress.ip_address(ip_str)
        if ip.is_loopback:
            return True
        for network in settings.ALLOWED_NETWORKS:
            if ip in ipaddress.ip_network(network):
                return True
        return False
    except ValueError:
        return False

@router.websocket("/ws/{token}")
async def websocket_endpoint(websocket: WebSocket, token: str, db: Session = Depends(get_db)):
    # Zero Trust: Validate IP on connection
    client_host = websocket.client.host
    if not is_lan_ip(client_host):
        await websocket.close(code=status.WS_1008_POLICY_VIOLATION)
        return

    # Zero Trust: Initial Auth
    try:
        payload = jwt.decode(token, settings.SECRET_KEY, algorithms=[settings.ALGORITHM])
        username: str = payload.get("sub")
        user = db.query(User).filter(User.username == username).first()
        if not user:
            await websocket.close(code=status.WS_1008_POLICY_VIOLATION)
            return
    except JWTError:
        await websocket.close(code=status.WS_1008_POLICY_VIOLATION)
        return

    await manager.connect(user.id, websocket)
    try:
        while True:
            data = await websocket.receive_text()
            message_data = json.loads(data)
            
            # Zero Trust: Continuous Verification on every message
            # 1. Re-validate Token (if provided in message or use session)
            # For simplicity, we assume the initial connection auth is sufficient for session duration, 
            # but we re-check role and permissions in DB for every message.
            db.refresh(user)
            
            msg_type_str = message_data.get("message_type", "text")
            msg_type = MessageType(msg_type_str)
            
            # Create message in DB
            new_message = Message(
                sender_id=user.id,
                message_type=msg_type,
                content=message_data.get("content"),
                iv=message_data.get("iv"),
                receiver_id=message_data.get("receiver_id"),
                team_id=message_data.get("team_id"),
                file_id=message_data.get("file_id")
            )

            # Role-based restrictions enforced at backend
            if user.role == UserRole.TEAM_MEMBER:
                # Team Members can ONLY send messages within their team scope
                if not new_message.team_id or new_message.team_id != user.team_id:
                     # Silently ignore or send error back? Send error for feedback.
                     await manager.send_personal_message({"error": "Unauthorized scope"}, user.id)
                     continue
            
            # Team Leads can send to Super User or within team
            # Admin can do anything
            
            db.add(new_message)
            db.commit()
            db.refresh(new_message)

            # Routing Logic (RBAC)
            broadcast_payload = {
                "id": new_message.id,
                "sender": user.username,
                "sender_role": user.role.value,
                "message_type": new_message.message_type.value,
                "content": new_message.content,
                "iv": new_message.iv,
                "timestamp": str(new_message.timestamp),
                "file": None
            }
            
            if new_message.file_id:
                broadcast_payload["file"] = {
                    "id": new_message.file.id,
                    "filename": new_message.file.filename,
                    "size": new_message.file.size,
                    "iv": new_message.file.iv
                }

            if new_message.receiver_id:
                # Private Message
                await manager.send_personal_message(broadcast_payload, new_message.receiver_id)
                # Also send back to sender so they see it
                await manager.send_personal_message(broadcast_payload, user.id)
            elif new_message.team_id:
                # Team Broadcast
                team_members = db.query(User).filter(User.team_id == new_message.team_id).all()
                member_ids = [m.id for m in team_members]
                await manager.broadcast_to_team(broadcast_payload, member_ids)
            else:
                # Global broadcast if no receiver or team (Admin/SuperUser only?)
                if user.role in [UserRole.ADMIN, UserRole.SUPER_USER]:
                     # This is just a placeholder for general broadcast
                     pass

    except WebSocketDisconnect:
        manager.disconnect(user.id)
    except Exception as e:
        print(f"WS Error: {e}")
        manager.disconnect(user.id)
