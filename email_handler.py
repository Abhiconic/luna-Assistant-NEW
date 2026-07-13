import smtplib
import imaplib
import email
from email.message import EmailMessage
import os
from dotenv import load_dotenv

load_dotenv()

EMAIL_ADDR = os.getenv("LUNA_EMAIL_ADDRESS")
EMAIL_PASS = os.getenv("LUNA_EMAIL_PASSWORD")

def send_email(to_address: str, subject: str, body: str) -> str:
    if not EMAIL_ADDR or not EMAIL_PASS:
        return "Email credentials are not configured in the dot env file."
    
    try:
        msg = EmailMessage()
        msg.set_content(body)
        msg['Subject'] = subject
        msg['From'] = EMAIL_ADDR
        msg['To'] = to_address
        
        # Assuming Gmail for now
        server = smtplib.SMTP_SSL('smtp.gmail.com', 465)
        server.login(EMAIL_ADDR, EMAIL_PASS)
        server.send_message(msg)
        server.quit()
        return f"Email sent successfully to {to_address}."
    except Exception as e:
        return f"Failed to send email. Error: {e}"

def read_unread_emails(limit: int = 3) -> str:
    if not EMAIL_ADDR or not EMAIL_PASS:
        return "Email credentials are not configured."
        
    try:
        mail = imaplib.IMAP4_SSL('imap.gmail.com')
        mail.login(EMAIL_ADDR, EMAIL_PASS)
        mail.select('inbox')
        
        status, messages = mail.search(None, '(UNSEEN)')
        if status != 'OK':
            return "Could not read inbox."
            
        mail_ids = messages[0].split()
        if not mail_ids:
            return "You have no unread emails."
            
        latest_ids = mail_ids[-limit:]
        reports = []
        for i in latest_ids:
            status, data = mail.fetch(i, '(RFC822)')
            for response_part in data:
                if isinstance(response_part, tuple):
                    msg = email.message_from_bytes(response_part[1])
                    sender = msg.get('From')
                    subject = msg.get('Subject')
                    reports.append(f"From: {sender}, Subject: {subject}")
                    
        return f"You have {len(mail_ids)} unread emails. Here are the latest ones: " + ". ".join(reports)
    except Exception as e:
        return f"Failed to read emails. Error: {e}"

def handle_email(action: str, to_address: str = "", subject: str = "", body: str = "") -> str:
    action = action.lower()
    if action == "send":
        if not to_address:
            return "I need a recipient email address to send an email."
        if not subject:
            subject = "Message from Luna"
        return send_email(to_address, subject, body)
    if action in ("read", "check"):
        return read_unread_emails()
    return "I am not sure what you want to do with emails."
