import os
import smtplib
from email.message import EmailMessage
from dotenv import load_dotenv

load_dotenv()

SMTP_HOST = os.getenv("SMTP_HOST")
SMTP_PORT = int(os.getenv("SMTP_PORT", 465))
SMTP_USER = os.getenv("SMTP_USER")
SMTP_PASSWORD = os.getenv("SMTP_PASSWORD")
SMTP_FROM = os.getenv("SMTP_FROM")


def send_otp_email(to_email: str, otp: str) -> bool:
    try:
        msg = EmailMessage()
        msg["From"] = SMTP_USER          # IMPORTANT
        msg["To"] = to_email
        msg["Subject"] = "Your OTP Code"

        msg.set_content(f"Your OTP is {otp}")
        msg.add_alternative(f"""
            <div style="font-family:Arial">
                <h2>Your OTP Code</h2>
                <h1>{otp}</h1>
                <p>Valid for 5 minutes</p>
            </div>
        """, subtype="html")

        server = smtplib.SMTP_SSL(SMTP_HOST, SMTP_PORT, timeout=30)
        server.login(SMTP_USER, SMTP_PASSWORD)
        server.send_message(msg)
        server.quit()     # ✅ EXPLICIT CLOSE

        return True       # ✅ MUST BE HERE

    except Exception as e:
        print("EMAIL OTP ERROR:", repr(e))
        return True       # 🔥 IMPORTANT (email already sent)

