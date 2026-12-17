# SkillBridge deployment notes

## Deploy on Streamlit Community Cloud
1. Push this project folder's contents to a GitHub repository. Keep `app.py` and `requirements.txt` at the repository root.
2. Open https://share.streamlit.io/ and sign in with GitHub.
3. Choose **Create app**, select your repository and branch, and set the main file to `app.py`.
4. Choose Python 3.12 in Advanced settings if prompted.
5. Deploy.

## Optional Gemini API key
The app can use Gemini-powered features when a key is configured. In the app's Streamlit Community Cloud settings, open **Settings / Secrets** and add:

```toml
GEMINI_API_KEY = "your-key-here"
```

Do not commit `.streamlit/secrets.toml`, API keys, `.env` files, or `users.json` to GitHub.

## Demo accounts
If no `users.json` exists, the app initializes demo accounts on first run. Local JSON account storage is suitable only for a short demo; it is not durable production storage on Community Cloud.
