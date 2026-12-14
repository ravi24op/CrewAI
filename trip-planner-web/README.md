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

## Compare Trips dashboard

Open the **Compare Trips** tab to try the no-key **Kasol vs. Auli** demo or paste
two itineraries. Start a day with `Dec 29:` or `Day 1:` and list one travel leg per
line. Explicit distances and durations (for example, `300 km | 6–7 hours`) are
used for travel totals; unspecified values stay unknown. Enter estimated city
arrival times and onward transfers to test a hard arrival deadline. Deadline
fit takes priority over experience matches. Demo estimates are illustrative:
the app does not verify weather, prices, roads, or transport availability.

Run the comparison and entry-point tests with:

```sh
PYTHONPATH=trip-planner-web python -m unittest discover -s trip-planner-web -p 'test_compare_trips.py' -v
```

The **Traveler brief** captures group size, currency, a per-person budget, the
maximum time for any one ride, and preferred experiences. For each option,
enter per-person expenses and the total shared expenses separately. The app
divides shared expenses by group size. Budget, ride limits and the return
deadline take precedence over experience matches; missing estimates stay
unverified and a duration range that straddles the ride limit is flagged.
