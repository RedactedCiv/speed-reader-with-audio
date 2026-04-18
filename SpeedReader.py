"""
SpeedReader.py — Flask backend for the Speed Reader app
--------------------------------------------------------
Responsibilities:
  1. Serve the single-page UI (static/index.html)
  2. Extract readable text from URLs and uploaded files
  3. Proxy text-to-speech requests to xAI's Grok TTS API
  4. Manage the xAI API key securely via the OS keychain

The server only binds to 127.0.0.1 (localhost), so it is unreachable
from other machines on the network.
"""

from flask import Flask, request, jsonify, send_from_directory, Response
import os, io, re, json
import keyring, keyring.errors

app = Flask(__name__, static_folder="static", template_folder="static")


# ── Keychain constants ─────────────────────────────────────────────────────
# These two strings are the "service name" and "account name" under which
# the xAI API key is stored in the OS keychain (Keychain on macOS,
# Credential Manager on Windows, GNOME Keyring / KWallet on Linux).
_SERVICE = "SpeedReader"
_ACCOUNT = "xai_api_key"

# Path to the old plain-text config file from a previous version of the app.
# Used only during the one-time migration at startup (see _migrate_legacy).
_LEGACY_CONFIG = os.path.join(os.path.dirname(os.path.abspath(__file__)), "config.json")


# ── API key helpers ────────────────────────────────────────────────────────

def _migrate_legacy():
    """
    One-time migration: if a plain-text config.json exists from a previous
    version of the app, copy the API key into the OS keychain and delete
    the file so the key is no longer stored unencrypted on disk.
    This runs automatically at startup and does nothing if the file is absent.
    """
    if not os.path.exists(_LEGACY_CONFIG):
        return
    try:
        with open(_LEGACY_CONFIG) as f:
            old = json.load(f)
        key = old.get("xai_api_key", "").strip()
        # Only write to keychain if there isn't already a key there
        if key and not keyring.get_password(_SERVICE, _ACCOUNT):
            keyring.set_password(_SERVICE, _ACCOUNT, key)
            print("Migrated API key from config.json → Keychain.")
        os.remove(_LEGACY_CONFIG)
        print("Deleted plain-text config.json.")
    except Exception as e:
        print(f"Warning: could not migrate config.json: {e}")


def get_api_key() -> str:
    """Retrieve the xAI API key from the OS keychain. Returns '' if not set."""
    return (keyring.get_password(_SERVICE, _ACCOUNT) or "").strip()


def set_api_key(key: str):
    """
    Save or delete the xAI API key in the OS keychain.
    Passing an empty string removes the key entirely.
    """
    if key:
        keyring.set_password(_SERVICE, _ACCOUNT, key)
    else:
        # Delete the entry if it exists; ignore the error if it doesn't
        try:
            keyring.delete_password(_SERVICE, _ACCOUNT)
        except keyring.errors.PasswordDeleteError:
            pass


# Run migration once when the module loads (i.e., on every server start)
_migrate_legacy()


# ── Text cleaning helpers ──────────────────────────────────────────────────

def clean_text(text: str) -> str:
    """
    Normalize whitespace in extracted text:
    - Standardize all line endings to \n
    - Collapse runs of spaces/tabs into a single space
    - Collapse runs of 3+ blank lines down to 2
    """
    text = re.sub(r"\r\n|\r", "\n", text)       # normalize line endings
    text = re.sub(r"[ \t]+", " ", text)          # collapse horizontal whitespace
    text = re.sub(r"\n{3,}", "\n\n", text)       # max two consecutive blank lines
    return text.strip()


def extract_pdf(file_bytes: bytes) -> str:
    """
    Extract plain text from a PDF given its raw bytes.
    Uses pdfplumber to iterate over pages and join their text content.
    """
    import pdfplumber
    parts = []
    with pdfplumber.open(io.BytesIO(file_bytes)) as pdf:
        for page in pdf.pages:
            t = page.extract_text()
            if t:
                parts.append(t)
    return clean_text("\n\n".join(parts))


def extract_url(url: str) -> str:
    """
    Fetch a URL and extract its main article text.
    Steps:
      1. Download the page HTML with a browser-like User-Agent header
         (some sites block requests without one)
      2. Pass HTML through readability-lxml to strip navigation/ads/boilerplate
      3. Parse the cleaned HTML with BeautifulSoup to get plain text
    """
    from readability import Document
    import requests as req
    from bs4 import BeautifulSoup

    headers = {
        "User-Agent": (
            "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
            "AppleWebKit/537.36 (KHTML, like Gecko) "
            "Chrome/124.0 Safari/537.36"
        )
    }
    resp = req.get(url, headers=headers, timeout=15)
    resp.raise_for_status()                        # raises on 4xx / 5xx responses
    doc = Document(resp.text)                      # readability: strips non-article content
    soup = BeautifulSoup(doc.summary(), "html.parser")
    return clean_text(soup.get_text(separator=" "))


# ── Routes ─────────────────────────────────────────────────────────────────

@app.route("/")
def index():
    """Serve the main single-page UI."""
    return send_from_directory("static", "index.html")


@app.route("/config", methods=["GET"])
def route_get_config():
    """
    Tell the frontend whether an API key is already saved.
    The key itself is never returned — only a boolean flag.
    This lets the UI show 'Key saved ✓' without ever exposing the secret.
    """
    return jsonify({"has_key": bool(get_api_key())})


@app.route("/config", methods=["POST"])
def route_set_config():
    """
    Save (or clear) the xAI API key in the OS keychain.
    Expects JSON body: { "xai_api_key": "xai-..." }
    Passing an empty string removes the key.
    """
    data = request.get_json(force=True)
    key = (data or {}).get("xai_api_key", "").strip()
    set_api_key(key)
    return jsonify({"ok": True, "has_key": bool(key)})


@app.route("/tts-grok", methods=["POST"])
def tts_grok():
    """
    Proxy a text-to-speech request to xAI's Grok TTS API and return
    the resulting MP3 audio to the browser.

    Why proxy instead of calling xAI directly from the browser?
    - The API key must stay server-side and never be sent to the frontend.
    - This route retrieves the key from the keychain, attaches it to the
      outbound request, and streams the audio response back.

    xAI TTS endpoint: POST https://api.x.ai/v1/tts
    Request fields:
      - text     : the words to speak (max ~15,000 characters)
      - voice_id : one of eve, ara, rex, sal, leo
      - language : BCP-47 code (e.g. "en") or "auto" for auto-detection
    Returns: audio/mpeg binary stream

    Note: playback speed is NOT controlled here — the browser adjusts
    audio.playbackRate client-side based on the WPM setting so that no
    extra API call is needed when the user changes speed mid-read.
    """
    import requests as req

    data  = request.get_json(force=True)
    text  = (data or {}).get("text", "").strip()
    voice = (data or {}).get("voice", "eve")   # frontend sends voice name; mapped to voice_id below

    if not text:
        return jsonify({"error": "No text provided"}), 400

    api_key = get_api_key()
    if not api_key:
        return jsonify({"error": "No xAI API key saved. Add it in Settings."}), 400

    try:
        resp = req.post(
            "https://api.x.ai/v1/tts",
            headers={
                "Authorization": f"Bearer {api_key}",
                "Content-Type": "application/json",
            },
            json={"text": text, "voice_id": voice, "language": "auto"},
            timeout=20,
        )
        resp.raise_for_status()
        # Return the raw MP3 bytes directly to the browser
        return Response(resp.content, mimetype="audio/mpeg")
    except req.exceptions.HTTPError as e:
        # Surface the xAI error message (truncated) to help the user diagnose issues
        return jsonify({"error": f"xAI API error {e.response.status_code}: {e.response.text[:200]}"}), 502
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route("/extract-url", methods=["POST"])
def route_extract_url():
    """
    Fetch and extract article text from a URL.
    Expects JSON body: { "url": "https://..." }
    Returns: { "text": "..." }
    """
    data = request.get_json(force=True)
    url = (data or {}).get("url", "").strip()
    if not url:
        return jsonify({"error": "No URL provided"}), 400
    try:
        text = extract_url(url)
        return jsonify({"text": text})
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route("/upload", methods=["POST"])
def route_upload():
    """
    Accept a file upload and extract its plain text.
    Supported formats:
      - .pdf  → pdfplumber extraction
      - anything else → decoded as UTF-8, falling back to latin-1 / cp1252
    Returns: { "text": "..." }
    """
    f = request.files.get("file")
    if not f:
        return jsonify({"error": "No file provided"}), 400

    fname = f.filename or ""
    raw = f.read()   # read entire file into memory

    try:
        if fname.lower().endswith(".pdf"):
            text = extract_pdf(raw)
        else:
            # Try common encodings in order; stop at the first one that works
            for enc in ("utf-8", "latin-1", "cp1252"):
                try:
                    text = clean_text(raw.decode(enc))
                    break
                except UnicodeDecodeError:
                    continue
            else:
                return jsonify({"error": "Could not decode file"}), 400

        return jsonify({"text": text})
    except Exception as e:
        return jsonify({"error": str(e)}), 500


# ── Entry point ────────────────────────────────────────────────────────────

if __name__ == "__main__":
    os.makedirs("static", exist_ok=True)
    print("Speed Reader running at http://localhost:5050")
    # debug=False keeps the server stable; host=127.0.0.1 restricts to localhost only
    app.run(host="127.0.0.1", port=5050, debug=False)
