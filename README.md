# LocalProof AI

A small private chat app that runs open-source language models locally through [Ollama](https://ollama.com/). It keeps a separate persistent chat history for each of at most **two accounts**. Bring a model you choose; the app does not download, train, or own a model itself.

## What you need

- Python 3.10+
- [Ollama](https://ollama.com/download) installed and running
- A model that fits your computer's memory and hardware

The model provides its own knowledge and capabilities. It may not know current events, and responses can be inaccurate; verify important information.

## Run locally

1. Install Ollama, start it, and download a model. Example:

   ```bash
   ollama pull llama3.2
   ```

   You may use another Ollama-compatible model. Ollama must be reachable at `http://localhost:11434` by default.

2. Set up and start the web app:

   ```bash
   python -m venv .venv
   source .venv/bin/activate  # Windows: .venv\Scripts\activate
   pip install -r requirements.txt
   cp .env.example .env       # Windows: copy .env.example .env
   python app.py
   ```

3. Open http://127.0.0.1:5000 and create the first account. Only the first two accounts can register; each sees only their own history. There is no account recovery, so keep your credentials safe.

For Windows PowerShell, activate with `.venv\Scripts\Activate.ps1`.

## Choose and customize models

The model picker lists models already installed in Ollama. Set a default in `.env` using its exact installed name, for example `OLLAMA_MODEL=llama3.2:latest`. Install another model using `ollama pull <model-name>`. To create a custom Ollama model from a Modelfile, see [Ollama's Modelfile guide](https://docs.ollama.com/modelfile), then run `ollama create my-assistant -f ./Modelfile`. Restarting the app is not necessary; the model picker refreshes its list.

This app runs inference with a model; it does not train a foundation model. You can customize an Ollama model using a Modelfile or supply a model supported by Ollama.

## Configuration

Copy `.env.example` to `.env` and set values as needed. The app reads environment variables directly; it does not load `.env` automatically, so export them in your shell or use a tool such as `python-dotenv` if desired.

| Variable | Default | Description |
| --- | --- | --- |
| `SECRET_KEY` | development-only value | Set a long random secret before use beyond a local test. |
| `OLLAMA_URL` | `http://localhost:11434` | Ollama API base URL. |
| `OLLAMA_MODEL` | empty | Optional default model name (must be installed). |
| `DATABASE_PATH` | `./localproof.sqlite3` | SQLite file path for users and chat history. |
| `HOST` | `127.0.0.1` | Bind address; keep loopback for local-only use. |
| `PORT` | `5000` | Web app port. |
| `COOKIE_SECURE` | `0` | Set to `1` only when served over HTTPS. |

Generate a key with `python -c "import secrets; print(secrets.token_hex(32))"`. For example:

```bash
export SECRET_KEY='replace-with-a-long-random-value'
export OLLAMA_MODEL='llama3.2:latest'
python app.py
```

## Privacy and security notes

- Ollama inference runs on the Ollama host; prompts are sent to the configured Ollama API. This app has no cloud AI provider integration.
- Passwords are stored as salted password hashes. Chat messages and user records are stored in the SQLite database on the app host.
- Bind to `127.0.0.1` for local use. Do not expose this development server directly to the public internet. If you need remote access, use a properly secured production WSGI server, HTTPS, firewalling, strong secrets, and carefully restrict access to the app and Ollama API.
- Anyone with access to the host or database file can access stored data. Back up or delete the SQLite database to manage stored chats and accounts.
- A two-account cap is a small-instance guardrail, not a substitute for production identity management or rate limiting.

## License

MIT. See [LICENSE](LICENSE).
