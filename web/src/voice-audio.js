const POLL_MS = 50;
const SPEECH_LEVEL = 0.003;
const END_PAUSE_MS = 1600;
const WAIT_FOR_SPEECH_MS = 12000;

export async function playVoice(context, path, options, signal) {
  const response = await fetch(path, { ...options, signal });
  if (!response.ok) throw new Error("The voice reply could not play. You can still read it.");
  const buffer = await context.decodeAudioData(await response.arrayBuffer());
  signal.throwIfAborted();

  const source = context.createBufferSource();
  source.buffer = buffer;
  source.connect(context.destination);
  await new Promise((resolve, reject) => {
    function abort() {
      source.stop();
      reject(signal.reason);
    }
    source.onended = () => {
      signal.removeEventListener("abort", abort);
      source.disconnect();
      resolve();
    };
    signal.addEventListener("abort", abort, { once: true });
    source.start();
  });
}

export async function captureVoice(context, { signal, maxSeconds, deviceId, onListening, onSound, onLevel }) {
  const stream = await navigator.mediaDevices.getUserMedia({
    audio: {
      echoCancellation: true, noiseSuppression: true, autoGainControl: true,
      ...(deviceId ? { deviceId: { exact: deviceId } } : {}),
    },
  });

  try {
    signal.throwIfAborted();
    if (context.state === "suspended") await context.resume();
    signal.throwIfAborted();
    const recorder = new MediaRecorder(stream);
    const input = context.createMediaStreamSource(stream);
    const analyser = context.createAnalyser();
    input.connect(analyser);
    const samples = new Float32Array(analyser.fftSize);
    const chunks = [];
    let timer;
    let durationTimer;
    let consecutiveLoud = 0;
    let lastSpeech = null;
    let noSpeech = false;
    let peak = 0;

    try {
      return await new Promise((resolve, reject) => {
        function stop() {
          if (recorder.state === "recording") {
            clearInterval(timer);
            recorder.stop();
          }
        }
        function abort() {
          stop();
          reject(signal.reason);
        }
        signal.addEventListener("abort", abort, { once: true });
        recorder.ondataavailable = ({ data }) => { if (data.size) chunks.push(data); };
        recorder.onerror = () => {
          signal.removeEventListener("abort", abort);
          reject(new Error("Recording stopped unexpectedly. Try the microphone again."));
        };
        recorder.onstop = () => {
          signal.removeEventListener("abort", abort);
          if (noSpeech || lastSpeech === null) {
            reject(new Error(peak < 0.0002
              ? "No microphone signal. Choose a different input below, check that it’s unmuted, then try again."
              : "Your voice was too quiet or too brief. Move closer and say the full job title or answer when the meter appears."));
          }
          else if (!chunks.length) reject(new Error("The microphone produced an empty recording."));
          else resolve(new Blob(chunks, { type: recorder.mimeType || chunks[0].type }));
        };
        try {
          recorder.start();
        } catch (error) {
          signal.removeEventListener("abort", abort);
          reject(error);
          return;
        }
        const started = performance.now();
        timer = setInterval(() => {
          const now = performance.now();
          analyser.getFloatTimeDomainData(samples);
          const meanSquare = samples.reduce((total, sample) => total + sample * sample, 0) / samples.length;
          const rms = Math.sqrt(meanSquare);
          peak = Math.max(peak, rms);
          onLevel?.(Math.min(100, Math.round(100 * Math.log1p(rms * 500) / Math.log1p(50))));
          const loud = rms >= SPEECH_LEVEL;
          consecutiveLoud = loud ? consecutiveLoud + 1 : 0;
          if (lastSpeech === null && consecutiveLoud >= 3 && now - started >= 300 && !signal.aborted) {
            lastSpeech = now;
            onSound?.();
          }
          if (loud && lastSpeech !== null) lastSpeech = now;
          if (lastSpeech !== null && now - lastSpeech >= END_PAUSE_MS) stop();
          if (lastSpeech === null && now - started >= WAIT_FOR_SPEECH_MS) {
            noSpeech = true;
            stop();
          }
        }, POLL_MS);
        durationTimer = setTimeout(stop, maxSeconds * 1000);
        onListening(stop, stream.getAudioTracks()[0]?.label);
      });
    } finally {
      clearInterval(timer);
      clearTimeout(durationTimer);
      input.disconnect();
      analyser.disconnect();
    }
  } finally {
    stream.getTracks().forEach((track) => track.stop());
  }
}
