const csrfToken = document.querySelector('meta[name="csrf-token"]').content;
const messages = document.getElementById('messages');
const form = document.getElementById('chat-form');
const promptBox = document.getElementById('prompt');
const sendButton = document.getElementById('send');
const statusBox = document.getElementById('status');
const modelSelect = document.getElementById('model');

function addMessage(role, text) {
  const article = document.createElement('article');
  article.className = `message ${role}`;
  const label = document.createElement('div');
  label.className = 'message-label';
  label.textContent = role === 'user' ? 'You' : 'Assistant';
  const content = document.createElement('div');
  content.className = 'message-content';
  content.textContent = text;
  article.append(label, content);
  messages.querySelector('.welcome')?.remove();
  messages.append(article);
  article.scrollIntoView({ behavior: 'smooth', block: 'nearest' });
  return article;
}

async function checkModels() {
  try {
    const response = await fetch('/api/models');
    const data = await response.json();
    if (!data.models.length) {
      statusBox.textContent = 'Ollama is offline or no models are installed. See the setup guide in README.';
      statusBox.classList.add('warning');
      modelSelect.disabled = true;
      return;
    }
    modelSelect.replaceChildren(...data.models.map((name) => {
      const option = document.createElement('option');
      option.value = name;
      option.textContent = name;
      option.selected = name === data.default;
      return option;
    }));
    modelSelect.disabled = false;
    statusBox.textContent = `${data.models.length} local model${data.models.length === 1 ? '' : 's'} available`;
    statusBox.classList.remove('warning');
  } catch {
    statusBox.textContent = 'Could not check Ollama status.';
    statusBox.classList.add('warning');
  }
}

form.addEventListener('submit', async (event) => {
  event.preventDefault();
  const message = promptBox.value.trim();
  if (!message || sendButton.disabled) return;
  addMessage('user', message);
  promptBox.value = '';
  sendButton.disabled = true;
  const waiting = addMessage('assistant', 'Thinking…');
  waiting.classList.add('pending');
  try {
    const response = await fetch('/api/chat', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json', 'X-CSRF-Token': csrfToken },
      body: JSON.stringify({ message, model: modelSelect.value }),
    });
    const data = await response.json();
    if (!response.ok) throw new Error(data.error || 'The request failed.');
    waiting.querySelector('.message-content').textContent = data.reply;
    waiting.classList.remove('pending');
  } catch (error) {
    waiting.querySelector('.message-content').textContent = error.message;
    waiting.classList.remove('pending');
    waiting.classList.add('error-message');
  } finally {
    sendButton.disabled = false;
    promptBox.focus();
  }
});

promptBox.addEventListener('keydown', (event) => {
  if (event.key === 'Enter' && !event.shiftKey) {
    event.preventDefault();
    form.requestSubmit();
  }
});

document.getElementById('clear-chat').addEventListener('click', async () => {
  if (!window.confirm('Delete your saved chat history? This cannot be undone.')) return;
  const response = await fetch('/api/clear', { method: 'POST', headers: { 'X-CSRF-Token': csrfToken } });
  if (response.ok) window.location.reload();
});

checkModels();
