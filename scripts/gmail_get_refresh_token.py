import os
import google_auth_oauthlib.flow

SCOPES = ['https://www.googleapis.com/auth/gmail.compose']

def main():
    if not os.path.exists('client_secrets.json'):
        print("Error: client_secrets.json not found in the current directory.")
        print("Please download it from Google Cloud Console and place it here.")
        return

    flow = google_auth_oauthlib.flow.InstalledAppFlow.from_client_secrets_file(
        'client_secrets.json', SCOPES)

    credentials = flow.run_local_server(port=0)

    print("\n--- OAuth Setup Complete ---")
    print(f"Refresh Token: {credentials.refresh_token}")
    print("----------------------------\n")
    print("Please save this refresh token as the GMAIL_REFRESH_TOKEN secret in GitHub.")

if __name__ == '__main__':
    main()
