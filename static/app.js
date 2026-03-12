const promptInput = document.getElementById('prompt');
const durationInput = document.getElementById('duration');
const fpsInput = document.getElementById('fps');
const durationValue = document.getElementById('durationValue');
const fpsValue = document.getElementById('fpsValue');
const generateBtn = document.getElementById('generateBtn');
const progressText = document.getElementById('progressText');
const progressBar = document.getElementById('progressBar');
const errorBox = document.getElementById('error');
const thumbWrap = document.getElementById('thumbWrap');
const thumbnail = document.getElementById('thumbnail');
const videoPlayer = document.getElementById('videoPlayer');
const downloadBtn = document.getElementById('downloadBtn');
const galleryGrid = document.getElementById('galleryGrid');
const refreshGallery = document.getElementById('refreshGallery');

let currentJobId = null;
let pollTimer = null;

durationInput.addEventListener('input', () => {
  durationValue.textContent = durationInput.value;
});

fpsInput.addEventListener('input', () => {
  const allowed = [6, 12, 24];
  let value = Number(fpsInput.value);
  value = allowed.reduce((prev, curr) =>
    Math.abs(curr - value) < Math.abs(prev - value) ? curr : prev
  );
  fpsInput.value = value;
  fpsValue.textContent = String(value);
});

function setError(message = '') {
  if (!message) {
    errorBox.textContent = '';
    errorBox.classList.add('hidden');
    return;
  }
  errorBox.textContent = message;
  errorBox.classList.remove('hidden');
}

async function startGeneration() {
  setError();
  const prompt = promptInput.value.trim();
  if (!prompt) {
    setError('Please enter a prompt first.');
    return;
  }

  generateBtn.disabled = true;
  progressBar.style.width = '0%';
  progressText.textContent = 'Starting generation...';
  thumbWrap.classList.add('hidden');
  videoPlayer.classList.add('hidden');
  downloadBtn.classList.add('hidden');

  try {
    const response = await fetch('/start-generation', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        prompt,
        duration: Number(durationInput.value),
        fps: Number(fpsInput.value)
      })
    });
    const data = await response.json();
    if (!response.ok) throw new Error(data.error || 'Failed to start generation.');

    currentJobId = data.job_id;
    if (pollTimer) clearInterval(pollTimer);
    pollTimer = setInterval(pollStatus, 1200);
  } catch (error) {
    generateBtn.disabled = false;
    setError(error.message);
    progressText.textContent = 'Generation failed.';
  }
}

async function pollStatus() {
  if (!currentJobId) return;

  try {
    const response = await fetch(`/job-status/${currentJobId}`);
    const data = await response.json();
    if (!response.ok) throw new Error(data.error || 'Could not load status.');

    progressText.textContent = data.progress_text || data.status;
    const progress = data.total_frames
      ? Math.round((data.generated_frames / data.total_frames) * 100)
      : 0;
    progressBar.style.width = `${Math.min(progress, 100)}%`;

    if (data.thumbnail) {
      thumbnail.src = data.thumbnail;
      thumbWrap.classList.remove('hidden');
    }

    if (data.status === 'error') {
      clearInterval(pollTimer);
      pollTimer = null;
      currentJobId = null;
      generateBtn.disabled = false;
      setError(data.error_message || 'Generation failed.');
      return;
    }

    if (data.status === 'done') {
      clearInterval(pollTimer);
      pollTimer = null;
      currentJobId = null;
      generateBtn.disabled = false;
      videoPlayer.src = data.video_url;
      videoPlayer.classList.remove('hidden');
      downloadBtn.href = data.download_url;
      downloadBtn.classList.remove('hidden');
      await loadGallery();
    }
  } catch (error) {
    clearInterval(pollTimer);
    pollTimer = null;
    currentJobId = null;
    generateBtn.disabled = false;
    setError(error.message);
  }
}

async function loadGallery() {
  try {
    const response = await fetch('/gallery');
    const items = await response.json();
    if (!response.ok) throw new Error('Failed to load gallery.');

    if (!items.length) {
      galleryGrid.innerHTML = '<p>No videos generated yet.</p>';
      return;
    }

    galleryGrid.innerHTML = items.map((item) => `
      <article class="gallery-item">
        ${item.thumbnail ? `<img src="${item.thumbnail}" alt="${item.name}">` : ''}
        <div class="meta">
          <div>${item.name}</div>
          <small>${item.created_at}</small><br/>
          <a class="btn" href="${item.download_url}" download>Download</a>
        </div>
      </article>
    `).join('');
  } catch (error) {
    galleryGrid.innerHTML = `<p class="error">${error.message}</p>`;
  }
}

generateBtn.addEventListener('click', startGeneration);
refreshGallery.addEventListener('click', loadGallery);
loadGallery();
