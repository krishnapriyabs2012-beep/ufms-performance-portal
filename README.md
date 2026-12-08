# UFMS Performance Portal

## Run Locally
1. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```
2. Start the dashboard:
   ```bash
   streamlit run app.py
   ```

## AI Keys (Gemini or ChatGPT)
- Open **AI API Key Settings** in the app's left sidebar to choose **Gemini** or **ChatGPT (OpenAI)** and paste your API key for the session, or add `GEMINI_API_KEY` / `OPENAI_API_KEY` to `.streamlit/secrets.toml`.
- If no API key is entered, the app automatically falls back to built-in rule-based outputs.

## Deploy on Streamlit Community Cloud
1. Upload `app.py`, `requirements.txt`, `README.md`, and `.gitignore` to a GitHub repository (do not upload `.streamlit/secrets.toml`).
2. Create a new app on https://share.streamlit.io pointing to `app.py`.
