const recBtn = document.getElementById('recBtn');
const clearBtn = document.getElementById('clearBtn');
const gif = document.getElementById('talkingGif');
const player = document.getElementById('player');
const userTextEl = document.getElementById('userText');
const botTextEl = document.getElementById('botText');

let mediaRecorder = null;
let chunks = [];
let recording = false;

function setTalking(on) {
  if (on) gif.classList.remove('stopped');
  else gif.classList.add('stopped');
}

// --- GIF-поведение: по умолчанию один кадр (PNG),
// при воспроизведении — анимированный GIF.
const GIF_SRC   = '/static/talking.gif';
const STILL_SRC = '/static/talking-still.png';

// по умолчанию — стоп-кадр
gif.src = STILL_SRC;

function showTalking(on) {
  if (on) {
    gif.src = `${GIF_SRC}?t=${Date.now()}`; // restart анимации каждый раз
  } else {
    gif.src = STILL_SRC;
  }
}

// --- гифка реагирует ТОЛЬКО на состояние аудио-плеера ---
['play', 'playing'].forEach(ev =>
  player.addEventListener(ev, () => setTalking(true))
);

['pause', 'ended', 'abort', 'emptied', 'error', 'stalled', 'suspend', 'waiting'].forEach(ev =>
  player.addEventListener(ev, () => setTalking(false))
);

// --- гифка реагирует ТОЛЬКО на состояние аудио-плеера ---
['play', 'playing'].forEach(ev => player.addEventListener(ev, () => showTalking(true)));
['pause', 'ended', 'abort', 'emptied', 'error', 'stalled', 'suspend', 'waiting']
  .forEach(ev => player.addEventListener(ev, () => showTalking(false)));

// очистка UI
clearBtn.addEventListener('click', () => {
  userTextEl.textContent = '—';
  botTextEl.textContent = '—';
  player.pause();
  player.src = '';
  setTalking(false);
  player.pause();
  player.src = '';
  showTalking(false);
});

// по умолчанию гифка заморожена
setTalking(false);

recBtn.addEventListener('click', async () => {
  if (!recording) {
    // старт записи
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
      const mime = MediaRecorder.isTypeSupported('audio/webm;codecs=opus')
        ? 'audio/webm;codecs=opus'
        : (MediaRecorder.isTypeSupported('audio/webm') ? 'audio/webm' : '');

      mediaRecorder = new MediaRecorder(stream, mime ? { mimeType: mime } : undefined);
      chunks = [];

      mediaRecorder.ondataavailable = (e) => { if (e.data && e.data.size > 0) chunks.push(e.data); };
      mediaRecorder.onstop = async () => {
        const blob = new Blob(chunks, { type: mime || 'audio/webm' });

        // НЕ крутим гифку во время обработки — только текстовые статусы
        userTextEl.textContent = '…распознаю…';
        botTextEl.textContent = '…генерирую ответ…';
        setTalking(false);
        showTalking(false);

        const fd = new FormData();
        fd.append('audio_file', blob, 'recording.webm');

        try {
          const resp = await fetch('/v1/talk', { method: 'POST', body: fd });
          if (!resp.ok) throw new Error(`HTTP ${resp.status}`);
          const json = await resp.json();

          userTextEl.textContent = json.user_text || '—';
          botTextEl.textContent = json.bot_text || '—';

          // установим новый src и попытаемся автопроиграть
          const audioUrl = new URL(json.audio_url, window.location.origin).toString();
          player.src = audioUrl;

          // гифка оживёт только при фактическом событии play/playing
          try { await player.play(); } catch { /* автоплей мог запретиться — ок */ }
        } catch (err) {
          console.error(err);
          userTextEl.textContent = 'Ошибка отправки/обработки';
          botTextEl.textContent = '—';
          setTalking(false);
          showTalking(false);
        }
      };

      mediaRecorder.start();
      recording = true;
      recBtn.textContent = '■ Стоп';
      recBtn.classList.remove('record');
      recBtn.classList.add('stop');
      setTalking(false);
      showTalking(false);
    } catch (err) {
      console.error(err);
      alert('Нет доступа к микрофону');
    }
  } else {
    // стоп записи
    recording = false;
    recBtn.textContent = '● Запись';
    recBtn.classList.remove('stop');
    recBtn.classList.add('record');
    mediaRecorder.stop();
    mediaRecorder.stream.getTracks().forEach(t => t.stop());
  }
});
