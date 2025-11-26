# notifications.py
import sqlite3
from datetime import datetime
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from dotenv import load_dotenv
import os

# ✅ Load environment variables from .env file (recommended)
load_dotenv()

# 📌 Gmail credentials
# Either set these in a .env file or directly here (not recommended)
sender_email = os.getenv("EMAIL_USER") or "tryn.on.yrcloset@gmail.com"
sender_password = os.getenv("EMAIL_PASS") or "stylARpassword@2006"


# ✉️ Function to send birthday offer email
def send_birthday_offer(name, email):
    subject = "🎉 Happy Birthday! Special Offer Just for You 🎁"
    body = f"""
    Dear {name},

    Happy Birthday from AI Virtual Trial Room! 🥳
    As a special gift, enjoy an exclusive 25% OFF on your favorite outfits.

    🎈 Offer valid only for today. 
    Visit our virtual store and make your day stylish!

    Best wishes,
    Virtual Trial Room Team
    """

    # Build the email
    msg = MIMEMultipart()
    msg['From'] = sender_email
    msg['To'] = email
    msg['Subject'] = subject
    msg.attach(MIMEText(body, 'plain'))

    try:
        # Connect to Gmail SMTP
        server = smtplib.SMTP('smtp.gmail.com', 587)
        server.starttls()
        server.login(sender_email, sender_password)
        server.send_message(msg)
        server.quit()
        print(f"✅ Birthday offer sent to {email}")
    except Exception as e:
        print(f"❌ Failed to send email to {email}: {e}")


# 🕓 Function to check birthdays and send notifications
def check_and_send_birthday_notifications():
    today = datetime.now().strftime("%m-%d")  # e.g., "10-03"
    conn = sqlite3.connect("users.db")
    c = conn.cursor()
    c.execute("SELECT name, email, dob FROM users")
    users = c.fetchall()
    conn.close()

    sent_count = 0

    for name, email, dob in users:
        try:
            user_dob = datetime.strptime(dob, "%Y-%m-%d").strftime("%m-%d")
            if user_dob == today:
                send_birthday_offer(name, email)
                sent_count += 1
        except Exception as e:
            print(f"⚠️ Skipped user {email} due to invalid DOB: {e}")

    return f"✅ Birthday notifications sent to {sent_count} user(s)."
