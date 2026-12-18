import os
import smtplib
from email.message import EmailMessage


def send_vacancy_application_notification(*, recipient: str, applicant_user_id: int,
                                          applicant_login: str, vacancy_title: str,
                                          resume_url: str) -> str:
    """Send application notice using stdlib EmailMessage/smtplib.

    SMTP config uses SMTP_HOST, SMTP_PORT, SMTP_USERNAME, SMTP_PASSWORD,
    SMTP_FROM, SMTP_USE_SSL and SMTP_STARTTLS environment variables.
    Returns 'sent' or 'not_configured'. Delivery errors raise to the caller
    so the API can report that the application was saved but email failed.
    """
    host = os.getenv('SMTP_HOST')
    sender = os.getenv('SMTP_FROM') or os.getenv('SMTP_USERNAME')
    if not host or not sender:
        return 'not_configured'

    port = int(os.getenv('SMTP_PORT', '465' if os.getenv('SMTP_USE_SSL') == 'true' else '587'))
    use_ssl = os.getenv('SMTP_USE_SSL', 'true' if port == 465 else 'false').lower() == 'true'
    starttls = os.getenv('SMTP_STARTTLS', 'true' if not use_ssl else 'false').lower() == 'true'
    username = os.getenv('SMTP_USERNAME')
    password = os.getenv('SMTP_PASSWORD')

    message = EmailMessage()
    message['Subject'] = f'Новый отклик на вакансию: {vacancy_title}'
    message['From'] = sender
    message['To'] = recipient
    message.set_content(
        f"ID Пользователя: {applicant_user_id}\n"
        f"Логин: {applicant_login}\n"
        f"Ссылка на резюме: {resume_url}\n"
    )

    if use_ssl:
        smtp_factory = smtplib.SMTP_SSL
    else:
        smtp_factory = smtplib.SMTP
    with smtp_factory(host, port, timeout=15) as smtp:
        if starttls and not use_ssl:
            smtp.starttls()
        if username:
            smtp.login(username, password or '')
        smtp.send_message(message)
    return 'sent'
