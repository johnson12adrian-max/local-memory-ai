# Local Memory

A fully static, on-device AI chat that runs directly in a modern browser.

**Live site:** https://johnson12adrian-max.github.io/local-memory-ai/

## Use it

1. Open the live site and click **Load the on-device AI**.
2. Wait for the browser to download the model. The first download is about 350 MB.
3. Start chatting. Use **You** or **Person 2** for separate histories in this browser.

The app uses WebGPU and WebLLM. It does not need Ollama, Python, an API key, or a backend. The model runs on your device, and chat history is stored in this browser profile. Use a recent Chrome or Edge browser with WebGPU support. The model is fetched from WebLLM's CDN the first time, so an internet connection is needed for startup.

## GitHub Pages

This repository's Pages deployment publishes the root `index.html`. The site is served at:

https://johnson12adrian-max.github.io/local-memory-ai/

If a new version does not appear immediately after a push, wait for the Pages deployment in the Actions tab to finish, then hard-refresh the page (Ctrl+Shift+R or Cmd+Shift+R).

## Privacy

Chats are stored in local storage and do not sync between devices. Anyone using the same browser profile can see them. Clearing site data removes saved chats.

## License

MIT. See [LICENSE](LICENSE).
