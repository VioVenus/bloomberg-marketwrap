import os
import base64
from email.message import EmailMessage
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build
import markdown

def create_draft(subject: str, markdown_content: str):
    """
    Creates a draft email in Gmail.
    """
    client_id = os.environ.get('GMAIL_CLIENT_ID')
    client_secret = os.environ.get('GMAIL_CLIENT_SECRET')
    refresh_token = os.environ.get('GMAIL_REFRESH_TOKEN')

    if not all([client_id, client_secret, refresh_token]):
        raise ValueError("Missing Gmail OAuth environment variables.")

    creds = Credentials(
        token=None,
        refresh_token=refresh_token,
        token_uri='https://oauth2.googleapis.com/token',
        client_id=client_id,
        client_secret=client_secret
    )

    service = build('gmail', 'v1', credentials=creds)

    html_content = markdown.markdown(markdown_content)

    message = EmailMessage()
    message.set_content(markdown_content) # Plain text fallback
    message.add_alternative(html_content, subtype='html')

    message['To'] = 'shuye1668@gmail.com'
    message['From'] = 'shuye1668@gmail.com'
    message['Subject'] = subject

    encoded_message = base64.urlsafe_b64encode(message.as_bytes()).decode()
    create_message = {'message': {'raw': encoded_message}}

    try:
        draft = service.users().drafts().create(userId='me', body=create_message).execute()
        print(f"Draft created successfully. Draft ID: {draft['id']}")
        return draft
    except Exception as error:
        print(f"An error occurred while creating draft: {error}")
        raise
