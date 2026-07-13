try:
    import pywhatkit
except Exception as e:
    print("[Warning] Could not import pywhatkit (offline mode):", e)
    pywhatkit = None

CONTACTS = {
    "rahul": "+919876543210",
    "john": "+1234567890",
    # Add more contacts here
}

import threading

def _send_whatsapp_bg(number: str, message: str):
    if not pywhatkit:
        print("[WhatsApp] Background send failed: pywhatkit is not available (offline).")
        return
    try:
        pywhatkit.sendwhatmsg_instantly(number, message, wait_time=15, tab_close=True, close_time=3)
        print(f"[WhatsApp] Background send completed for {number}")
    except Exception as e:
        print(f"[WhatsApp] Background send error: {e}")

def send_whatsapp(contact_name: str, message: str) -> str:
    contact_name = contact_name.lower().strip()
    
    number = CONTACTS.get(contact_name)
    if not number:
        return f"I don't have {contact_name} in my contacts."
        
    if not pywhatkit:
        return "I cannot send WhatsApp messages right now because I failed to initialize the WhatsApp tool (please check your internet connection)."
        
    try:
        # Spawn browser automation in a background daemon thread so it doesn't block Luna's loop
        threading.Thread(
            target=_send_whatsapp_bg,
            args=(number, message),
            daemon=True
        ).start()
        return f"I am sending the WhatsApp message to {contact_name} now."
    except Exception as e:
        return f"Failed to start background WhatsApp sender: {e}"

def handle_whatsapp(contact_name: str, message: str) -> str:
    if not contact_name:
        return "I need to know who to send the message to."
    if not message:
        return "I need to know what message to send."
        
    return send_whatsapp(contact_name, message)
