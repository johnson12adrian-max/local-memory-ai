# Local Memory — browser edition

A private-feeling two-profile AI chat that runs as a static web page. No Python, Ollama, server, account, or app install is required. The AI model runs on your device using WebGPU; chat history is saved in your browser's local storage.

## Use it in your browser

1. Open the live GitHub Pages site for this repository (once Pages is enabled, it will be `https://johnson12adrian-max.github.io/local-memory-ai/`).
2. Click **Load the on-device AI**. The first visit downloads the model (about 350 MB); later visits can reuse the browser's cached copy.
3. Choose **You** or **Person 2** to keep separate chat histories on this browser.

Use a current WebGPU-capable browser, such as a recent Chrome or Edge. The model is downloaded from the WebLLM model host and runs locally afterward. A network connection is needed for the page, library, and initial model download. Your chat text is not sent to an AI server by this page.

### Publish with GitHub Pages

In the repository, open **Settings → Pages**, choose **Deploy from a branch**, select `main` and `/ (root)`, then save. GitHub will publish the root `index.html` at the URL above. No build step is needed.

## Privacy and limitations

- This is a browser-only edition; it does not share accounts or chat between devices. The two profiles are convenient separation, not secure logins. Anyone with access to this browser profile can inspect its local storage.
- Clearing site data in your browser also deletes saved chats. Use **Clear chat** to delete one profile's history.
- The first model download is large, and response speed depends on your device. If WebGPU is unavailable or your device runs out of memory, try a supported desktop browser/device.
- The original Flask/Ollama version is still available in `app.py` for users who want a locally hosted server and Ollama integration. The static browser edition is the root `index.html`.

## License

MIT. See [LICENSE](LICENSE).
