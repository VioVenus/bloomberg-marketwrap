# Bloomberg MarketWrap Scraper & Gmail Draft Creator

This project automates the daily retrieval of the Bloomberg "Market Wrap" article and creates a draft in your Gmail account.

## Prerequisites

- Bloomberg paid subscription.
- Python 3.11+
- A Google Cloud project with the Gmail API enabled and an OAuth 2.0 Client ID.

## Initial Setup

Follow these steps once to set up the project locally and configure GitHub Actions.

### 1. Clone Repo and Install Dependencies

```bash
git clone <repository_url>
cd bloomberg-marketwrap
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
pip install -r requirements.txt
playwright install chromium
```

### 2. Get Gmail OAuth Refresh Token

Run the script to get the `refresh_token`. Ensure you have your `client_secrets.json` from Google Cloud Console ready. The script requires it (temporarily put it in the root directory).

```bash
python scripts/gmail_get_refresh_token.py
```
This will open a browser window for you to log in to Google and authorize the application (ensure you use the `shuye1668@gmail.com` account and allow composing drafts). Once authorized, the console will print a `refresh_token`.

### 3. Login to Bloomberg and Save Session State

Run the following script to manually log into Bloomberg and save your session.

```bash
python scripts/login_and_save_state.py
```
A browser window will open. Go through the login process including 2FA/Captcha. Once logged in successfully, the script will save the session state to `auth/storage_state.json`.

### 4. Encode Storage State to Base64

Convert the saved session state file to a Base64 string.

**On Unix (Linux/macOS):**
```bash
base64 -i auth/storage_state.json > auth/storage_state.b64
```

**On Windows (Command Prompt):**
```cmd
certutil -encode auth\storage_state.json auth\storage_state.b64
```
(Open `auth\storage_state.b64` and copy the contents, ignoring the `-----BEGIN CERTIFICATE-----` and `-----END CERTIFICATE-----` lines.)

### 5. Configure GitHub Secrets

Go to your GitHub repository Settings -> Secrets and variables -> Actions. Add the following repository secrets:

- `BLOOMBERG_STORAGE_STATE`: The base64 encoded string from step 4.
- `GMAIL_CLIENT_ID`: Your Google OAuth Client ID.
- `GMAIL_CLIENT_SECRET`: Your Google OAuth Client Secret.
- `GMAIL_REFRESH_TOKEN`: The refresh token obtained in step 2.

### 6. Verify Workflow

Push the code to GitHub. Go to the "Actions" tab, select the "Daily Market Wrap Scraper" workflow, and run it manually using "Run workflow" (workflow_dispatch) to verify it works.

## Handling Session Expiry

If you receive a draft indicating that the session expired, you need to renew your Bloomberg login session:
1. Run `python scripts/login_and_save_state.py` locally and log in again.
2. Re-encode the new `auth/storage_state.json` to Base64.
3. Update the `BLOOMBERG_STORAGE_STATE` secret in GitHub.
