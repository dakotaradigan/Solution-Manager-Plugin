"""Email, kept in memory so tests can read it."""

OUTBOX = []


def send_email(to, subject, body):
    OUTBOX.append({"to": to, "subject": subject, "body": body})
