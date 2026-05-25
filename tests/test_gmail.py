import pytest
import os
from unittest.mock import patch, MagicMock
from src.gmail_draft import create_draft

@patch('src.gmail_draft.build')
@patch('src.gmail_draft.Credentials')
def test_create_draft(mock_credentials, mock_build):
    # Setup environment variables
    os.environ['GMAIL_CLIENT_ID'] = 'test_client_id'
    os.environ['GMAIL_CLIENT_SECRET'] = 'test_client_secret'
    os.environ['GMAIL_REFRESH_TOKEN'] = 'test_refresh_token'

    mock_service = MagicMock()
    mock_build.return_value = mock_service
    mock_drafts = MagicMock()
    mock_service.users().drafts.return_value = mock_drafts
    mock_create = MagicMock()
    mock_drafts.create.return_value = mock_create
    mock_create.execute.return_value = {'id': 'draft_123'}

    subject = "Test Draft"
    markdown_content = "# Hello World\nThis is a test."

    result = create_draft(subject, markdown_content)

    assert result == {'id': 'draft_123'}
    mock_drafts.create.assert_called_once()
    args, kwargs = mock_drafts.create.call_args
    assert kwargs['userId'] == 'me'
    assert 'body' in kwargs
    assert 'message' in kwargs['body']
    assert 'raw' in kwargs['body']['message']

    # Cleanup
    del os.environ['GMAIL_CLIENT_ID']
    del os.environ['GMAIL_CLIENT_SECRET']
    del os.environ['GMAIL_REFRESH_TOKEN']

def test_create_draft_missing_env():
    # Ensure env vars are missing
    for k in ['GMAIL_CLIENT_ID', 'GMAIL_CLIENT_SECRET', 'GMAIL_REFRESH_TOKEN']:
        if k in os.environ:
            del os.environ[k]

    with pytest.raises(ValueError):
        create_draft("Test", "Content")
