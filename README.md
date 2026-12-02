# Mercy AI Chatbot

A responsive floating chat widget with a maroon, cream, and gold design inspired by the supplied reference. Includes HTML/CSS/JavaScript frontend, FastAPI backend, Groq-powered answers using editable ministry knowledge, and a Windows run script.

## Run in Windows / VS Code
1. Extract the ZIP and open this folder in VS Code.
2. Terminal → New Terminal. Run each command separately (do not copy the `PS ...>` prompt):

```powershell
py -3 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe scripts\download_tamil_bible.py
.\.venv\Scripts\python.exe scripts\download_english_bible.py
Copy-Item .env.example .env
```

3. Open `.env`; replace the sample value with your own Groq API key from https://console.groq.com/keys. Keep the key private.
4. Start the server:

```powershell
.\.venv\Scripts\python.exe -m uvicorn main:app --reload
```

5. Visit http://127.0.0.1:8000. Keep the terminal open. You may also double-click `run.bat`.

## API endpoints
- `GET /api/health` returns server status and whether a key is configured (never returns the key).
- `POST /api/chat` accepts `{ "message": "...", "history": [] }`.

## Customize content
Edit `data/ministry_knowledge.json` to refresh ministry information gathered from the official website and its sitemap. The file includes published contact details, service times, ministry descriptions, site sections, and blog summaries. Some website metadata conflicts or appears to contain placeholders (including Sunday opening hours versus evening fellowship, the street address, and the YouTube URL); verify those details with the ministry before relying on them.

## Bible retrieval
The chatbot retrieves Bible verses directly by reference and keywords, returning only the verse text. English queries use the public-domain World English Bible (WEBP) from eBible.org; Tamil queries use the FreeBiblesIndia translation under CC BY-SA 4.0. This is local retrieval (RAG), not model fine-tuning. Setup downloads both corpora:

```powershell
.\.venv\Scripts\python.exe scripts\download_tamil_bible.py
.\.venv\Scripts\python.exe scripts\download_english_bible.py
```

Restart the chatbot after downloading. The corpora are stored locally under `data/` and excluded from Git. The English text is the public-domain [World English Bible, 66-book edition](https://ebible.org/find/details.php?id=engwebp); its source notice is saved with the corpus. The Tamil text comes from the pinned [FreeBiblesIndia/Tamil_Bible](https://github.com/FreeBiblesIndia/Tamil_Bible) revision and is licensed under [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/). Keep its `LICENSE.md` attribution and comply with attribution and ShareAlike terms when redistributing adapted material. This is not the BSI O.V. translation from the originally shared link.

## Deploy/embed
Deploy FastAPI on a secure HTTPS host before embedding. Use a hosted iframe or adapt the widget to your site's theme; never put the Groq key in browser JavaScript. Add rate limits, abuse protection, and a privacy notice before public launch. This starter does not save conversations or submit prayer requests to staff.
