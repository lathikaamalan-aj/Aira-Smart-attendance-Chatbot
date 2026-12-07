# Aira – Smart Attendance Chatbot

Aira is an AI assistant for the **Smart Attendance** system. It helps students, faculty and admins with questions about login, face enrollment, attendance, reports, passwords and more. Aira answers **only from a knowledge base** (`information.json`) and politely declines questions outside the project.

## Features

- Chat interface with user/assistant bubbles, timestamps and a typing indicator
- Answers only from the knowledge base (focused guide, no outside knowledge)
- Understands informal wording and mixed questions, and can do attendance percentage calculations
- Automatic retry on server overload (503) and automatic fallback to a backup model on quota (429) or model-removed (404) errors
- Clickable logo on the home page that opens the chat page

## Technology Used

| Area | Technology |
|---|---|
| Language | Python 3 |
| Web UI | Streamlit, custom HTML/CSS |
| AI model | Google Gemini API (`google-genai` SDK) |
| Knowledge base | JSON (`information.json`) |
| Image handling | Pillow |
| Main project | Smart Attendance (Flask, OpenCV face recognition) |

## Project Structure

```
aira/
├── chat.py            # Streamlit app (UI + Gemini logic)
├── information.json   # Knowledge base used by Aira
├── aira.png           # Aira logo / avatar
├── requirements.txt   # Python dependencies
└── README.md
```

## Setup Instructions

### 1. Clone the repository

```bash
git clone https://github.com/<your-username>/<your-repo-name>.git
cd <your-repo-name>
```

### 2. Create a virtual environment (recommended)

```bash
python -m venv venv
venv\Scripts\activate        # Windows
source venv/bin/activate     # Linux / macOS
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Add your Gemini API key

Get a key from [Google AI Studio](https://aistudio.google.com/apikey).

- **Local run:** open `chat.py` and set the key in the config block at the top:
  ```python
  API_KEY = "your-gemini-api-key"
  ```
- **Deployment (Streamlit Community Cloud):** do not put the key in code. Change the line to
  ```python
  API_KEY = st.secrets["GEMINI_API_KEY"]
  ```
  and add `GEMINI_API_KEY = "your-gemini-api-key"` under the app's **Settings → Secrets**.

> Never commit your API key to GitHub.

### 5. Check the knowledge base

Make sure `information.json` is in the same folder as `chat.py` and is valid JSON. You can add or edit intents there; Aira reads the file when a chat starts.

### 6. Run the app

```bash
python -m streamlit run chat.py
```

Open `http://localhost:8501` in your browser and click the Aira logo to start chatting.

## Configuration

All settings are at the top of `chat.py`:

| Setting | Purpose |
|---|---|
| `API_KEY` | Gemini API key |
| `MODEL` | Main Gemini model |
| `FALLBACK_MODEL` | Backup model used when the main model is busy or out of quota |
| `KB_PATH` | Path to the knowledge base JSON |
| `LOGO_PATH` | Path to the logo image |

## Embedding in the Smart Attendance Web App

Deploy this app (for example on Streamlit Community Cloud) and add a floating button in your Flask template that opens it in an iframe:

```
https://<your-app>.streamlit.app/?page=chat&embed=true
```

## Troubleshooting

| Error | Meaning / Fix |
|---|---|
| `API key not valid` | Check `API_KEY` in `chat.py`; create a new key in AI Studio |
| `429 RESOURCE_EXHAUSTED` | Free-tier daily quota used up; Aira switches to the fallback model, or try again after the daily reset |
| `503 UNAVAILABLE` | Model is busy; Aira retries automatically |
| `404 NOT_FOUND` | Model name is removed; update `MODEL` / `FALLBACK_MODEL` |
| `streamlit.exe was blocked` | Run with `python -m streamlit run chat.py` instead |

## GitHub Repository

🔗 https://github.com/<your-username>/<your-repo-name>

## Author

Lathika Bright A J
B.E. Computer Science, Government College of Engineering, Tiruchirappalli
