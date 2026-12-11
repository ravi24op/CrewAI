# VacAIgent Trip Planner

Run with Python 3.12 and `streamlit run trip-planner-web/streamlit_app.py` from the repository root.

Visitors can use the Jaipur demo without keys or bring a Gemini or OpenAI API key. Serper search and Browserless page reading are optional. Current prices, opening hours and availability should be verified before booking.

## Optional owner sign-in

Create a Google OAuth web client and use the deployed Streamlit callback as an authorized redirect URI. If the OAuth app is in testing, add the owner account as a test user. Paste the following with your own private values in **Streamlit → App settings → Secrets**. Generate a strong random cookie secret locally (for example, `python -c "import secrets; print(secrets.token_urlsafe(48))"`). Never commit real values.

```toml
[auth]
redirect_uri = "https://ravi24op-trip-planner.streamlit.app/oauth2callback"
cookie_secret = "PASTE_A_LONG_RANDOM_SECRET"
client_id = "YOUR_GOOGLE_OAUTH_CLIENT_ID"
client_secret = "YOUR_GOOGLE_OAUTH_CLIENT_SECRET"
server_metadata_url = "https://accounts.google.com/.well-known/openid-configuration"

[owner]
allowed_emails = ["YOUR_GOOGLE_EMAIL"]
GEMINI_API_KEY = "YOUR_GEMINI_API_KEY"
# OPENAI_API_KEY = "YOUR_OPENAI_API_KEY"
# SERPER_API_KEY = "YOUR_SERPER_API_KEY"
# BROWSERLESS_API_KEY = "YOUR_BROWSERLESS_API_KEY"
```

Only signed-in accounts on the allowlist with a verified Google email and an unexpired identity token can use saved keys. Saved-key requests are best-effort limited to 10 per account per UTC day and a 30-second cooldown per process. Restarts reset these controls; configure provider-side budgets and quotas separately. Leaving auth unconfigured preserves the existing visitor workflow.
