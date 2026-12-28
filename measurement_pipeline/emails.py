import os
import smtplib
from email.message import EmailMessage

# Status emails for the monthly pipeline. Set these before running:
#   SENDER_ADDRESS: Gmail account that sends the status emails
#   NOTIFY_ADDRESS: where status emails go
# The sender's app password is read from ../email_password.txt (never commit it).
SENDER_ADDRESS = os.environ.get("SENDER_ADDRESS", "sender@example.com")
NOTIFY_ADDRESS = os.environ.get("NOTIFY_ADDRESS", "you@example.com")


def send_email(subject, message, destination):
    with open('../email_password.txt') as f:
        password = f.readline().strip()
    server = smtplib.SMTP('smtp.gmail.com', 587)
    server.starttls()
    server.login(SENDER_ADDRESS, password)

    msg = EmailMessage()
    msg.set_content(f'{message}\n')
    msg['Subject'] = subject
    msg['From'] = SENDER_ADDRESS
    msg['To'] = destination
    server.send_message(msg)
    server.quit()


if __name__ == "__main__":
    send_email("DNS Research", "Test message", NOTIFY_ADDRESS)
