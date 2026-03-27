import smtplib
from email.mime.text import MIMEText

def send_email_otp(email: str, message_text: str):
    sender_email = "jyotishionlinekerala@gmail.com"
    app_password = "lwkufpjiywfddsql"  # NO SPACES

    print("EMAIL FUNCTION CALLED")
    print("TO:", email)

    try:
        message = MIMEText(message_text)
        message["Subject"] = "Reset Your Password"
        message["From"] = sender_email
        message["To"] = email

        print("CONNECTING TO SMTP...")

        server = smtplib.SMTP("smtp.gmail.com", 587, timeout=10)
        server.starttls()
        print("TLS STARTED")

        server.login(sender_email, app_password)
        print("LOGIN SUCCESS")

        server.sendmail(sender_email, email, message.as_string())
        print("EMAIL SENT")

        server.quit()
        return True

    except Exception as e:
        print("EMAIL ERROR:", repr(e))
        return False
