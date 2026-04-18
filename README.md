# Speed Reader

A local RSVP (Rapid Serial Visual Presentation) speed reading tool built with Flask.
Runs entirely on your machine — no accounts, no cloud, no data leaving your computer.

Optional **Read Aloud** feature uses [xAI's Grok TTS API](https://x.ai) (bring your own key).

---

## Requirements

- Python 3.9 or newer
- `pip` (comes with Python)
- A modern web browser (Chrome, Safari, Firefox, Edge)

Throughout this README, replace `[FOLDER PATH]` with the absolute path to the folder where you cloned this repo. Examples:

- macOS / Linux: `/Users/yourname/projects/speed-reader-with-audio`
- Windows: `C:\Users\yourname\projects\speed-reader-with-audio`

---

## Launching the App

### Option 1 — Quick start script (recommended)

**macOS / Linux** (Terminal):

```bash
cd "[FOLDER PATH]"
bash start.sh
```

**Windows** (Command Prompt or PowerShell):

```bat
cd "[FOLDER PATH]"
start.bat
```

The script installs any missing dependencies, starts the server, and opens your browser automatically.

### Option 2 — Manual start

**macOS / Linux:**

```bash
cd "[FOLDER PATH]"
python3 SpeedReader.py
```

**Windows:**

```bat
cd "[FOLDER PATH]"
python SpeedReader.py
```

Then open **http://localhost:5050** in your browser.

**To stop the server:** press `Ctrl+C` in the Terminal / Command Prompt window.

---

## First-Time Setup

Dependencies install automatically when you run the start script. If you ever need to install them manually:

**macOS / Linux:**

```bash
cd "[FOLDER PATH]"
pip3 install -r requirements.txt
```

**Windows:**

```bat
cd "[FOLDER PATH]"
pip install -r requirements.txt
```

---

## Using the Reader

### Step 1 — Load your text (three options)

| Tab | How it works |
|---|---|
| **Paste** | Type or paste any text into the box, click "Start reading" |
| **URL** | Paste an article link, click "Fetch & read" — the app downloads and extracts the article text |
| **File** | Drag and drop a `.txt` or `.pdf` onto the zone, or click to browse, then "Start reading" |

### Step 2 — Adjust settings (optional)

- **Speed** — words per minute (WPM), from 60 to 1000. A good starting point is 250–350 WPM.
- **Words per flash** — how many words appear at once (1, 2, or 3).
- **Font size** — Small / Medium / Large / XL.
- **Read aloud (Grok)** — enables text-to-speech via the xAI API. Each word chunk is spoken as it flashes. The WPM slider controls how fast the audio plays — 150 WPM is natural speech speed; 300 WPM plays at 2× speed, and so on. Requires an xAI API key (see below).

### Step 3 — Read

The orange-highlighted letter in each word is the **Optimal Recognition Point (ORP)** — the focal anchor your eye locks onto naturally, which is the core technique behind fast reading.

### Keyboard Shortcuts

| Key | Action |
|---|---|
| `Space` | Play / Pause |
| `←` | Jump back 10 words |
| `→` | Jump forward 10 words |
| `↑` | Increase speed by 50 WPM |
| `↓` | Decrease speed by 50 WPM |
| `Esc` | Stop and return to the input screen |

Speed can also be adjusted mid-read using the slider in the controls bar.

---

## Read Aloud — xAI API Key Setup

The read-aloud feature uses [xAI's Grok TTS API](https://x.ai). You need an API key to use it.

### Getting a key

1. Go to [console.x.ai](https://console.x.ai) and sign in with your xAI / Grok account.
2. Navigate to **API Keys** and create a new key.
3. Copy the key — it starts with `xai-`.

### Saving your key in the app

1. In the Settings panel, toggle **Read aloud (Grok)** on.
2. An input field will appear — paste your `xai-…` key and click **Save**.
3. The app confirms the key is saved. You won't need to enter it again on this device.

### Where the key is stored

Your API key is saved in your operating system's native credential store — the same encrypted vault your browser uses for passwords. It is never written to any file on disk and never committed to source control.

- **macOS** → Keychain (open **Keychain Access.app** and search for `SpeedReader`)
- **Windows** → Windows Credential Manager (open **Credential Manager** → Windows Credentials and search for `SpeedReader`)
- **Linux** → GNOME Keyring or KWallet (depending on your desktop environment)

### Using the app on a different device

The keychain is local to each machine. If you run Speed Reader on another computer, simply enter your API key in Settings on that device the same way. Your key only needs to be entered once per device.

### Removing your key

To delete the key entirely, open your OS credential manager (see list above), search for `SpeedReader`, and delete the entry. Alternatively, clear the key field in Settings and save an empty value.

---

## Keeping Requirements Up to Date

To update all packages to their latest compatible versions:

**macOS / Linux:**

```bash
cd "[FOLDER PATH]"
pip3 install -r requirements.txt --upgrade
```

**Windows:**

```bat
cd "[FOLDER PATH]"
pip install -r requirements.txt --upgrade
```

To check what versions you currently have installed:

**macOS / Linux:**

```bash
pip3 show flask pdfplumber readability-lxml beautifulsoup4 requests keyring
```

**Windows:**

```bat
pip show flask pdfplumber readability-lxml beautifulsoup4 requests keyring
```

If you ever get an error on launch about a missing module, re-running the install command above will fix it.

---

## File Reference

| File | Purpose |
|---|---|
| `SpeedReader.py` | Flask server — text extraction, file parsing, TTS proxy, API key management |
| `start.sh` | One-click launch script for macOS / Linux |
| `start.bat` | One-click launch script for Windows |
| `requirements.txt` | Python package dependencies |
| `static/index.html` | The full reader UI (HTML, CSS, and JS in one file) |
| `LICENSE` | MIT License |
| `README.md` | This file |

---

## Privacy Notes

- The server only listens on `127.0.0.1` (localhost) — nothing on your network can reach it.
- PDF and text files are processed entirely in memory and never sent anywhere.
- The URL fetch feature makes a standard outbound HTTP request to the site you provide, identical to opening that page in a browser.
- The read-aloud feature sends word chunks to xAI's API over HTTPS. No other data is transmitted.
- Your xAI API key is stored in the OS keychain and never written to a file or logged.

---

## License

MIT — see [LICENSE](LICENSE).
