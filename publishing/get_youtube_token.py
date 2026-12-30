"""One-time helper: get a YouTube refresh token for automatic uploads.

Run this ON YOUR OWN COMPUTER (not in GitHub Actions):

    pip install google-auth-oauthlib
    python publishing/get_youtube_token.py path/to/client_secret.json

A browser window opens; sign in with the Google account that owns your
YouTube channel and click Allow. The script prints three values to save as
GitHub secrets: YOUTUBE_CLIENT_ID, YOUTUBE_CLIENT_SECRET, YOUTUBE_REFRESH_TOKEN.
Never commit client_secret.json or these values to the repository.
"""

import json
import sys

from google_auth_oauthlib.flow import InstalledAppFlow

SCOPES = ["https://www.googleapis.com/auth/youtube.upload"]


def main():
    if len(sys.argv) != 2:
        sys.exit("Usage: python publishing/get_youtube_token.py client_secret.json")

    flow = InstalledAppFlow.from_client_secrets_file(sys.argv[1], SCOPES)
    credentials = flow.run_local_server(port=0, prompt="consent", access_type="offline")

    with open(sys.argv[1], encoding="utf-8") as file:
        client = json.load(file)
    client = client.get("installed") or client.get("web") or {}

    print("\nSave these three values as GitHub repository secrets:\n")
    print("YOUTUBE_CLIENT_ID     =", client.get("client_id"))
    print("YOUTUBE_CLIENT_SECRET =", client.get("client_secret"))
    print("YOUTUBE_REFRESH_TOKEN =", credentials.refresh_token)


if __name__ == "__main__":
    main()
