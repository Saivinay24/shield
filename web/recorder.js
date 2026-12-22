const RATE = 16000;
const tap = `registerProcessor("tap", class extends AudioWorkletProcessor {
  process(i) { if (i[0][0]) this.port.postMessage(i[0][0].slice()); return true } })`;

/** Open the microphone without the browser's voice clean-up, which would change the voice. */
export async function openMic(onSamples) {
  const stream = await navigator.mediaDevices.getUserMedia({
    audio: { channelCount: 1, echoCancellation: false, noiseSuppression: false, autoGainControl: false } });
  const ctx = new AudioContext({ sampleRate: RATE });
  await ctx.audioWorklet.addModule(URL.createObjectURL(new Blob([tap], { type: "text/javascript" })));
  const node = new AudioWorkletNode(ctx, "tap");
  node.port.onmessage = (e) => onSamples(e.data);
  ctx.createMediaStreamSource(stream).connect(node);
  return () => { stream.getTracks().forEach((t) => t.stop()); ctx.close(); };
}

export function pcm16(chunks) {
  const out = new Int16Array(chunks.reduce((n, c) => n + c.length, 0));
  let at = 0;
  for (const c of chunks) for (const x of c) out[at++] = Math.max(-1, Math.min(1, x)) * 32767;
  return out;
}

/** onOpen runs only once sound is really arriving, so nobody starts speaking too early. */
export async function record(seconds, canvas, onOpen = () => {}) {
  const chunks = [];
  let heard;
  const first = new Promise((done) => (heard = done));
  const close = await openMic((c) => { chunks.push(c); heard(); draw(canvas, chunks); });
  await first;
  onOpen();
  await new Promise((done) => setTimeout(done, seconds * 1000));
  close();
  return pcm16(chunks);
}

function draw(canvas, chunks) {
  const g = canvas.getContext("2d"), w = (canvas.width = canvas.clientWidth), h = (canvas.height = canvas.clientHeight);
  const recent = chunks.slice(-Math.floor(w / 7));
  g.fillStyle = getComputedStyle(canvas).color;
  recent.forEach((c, i) => {
    const loud = Math.min(1, Math.sqrt(c.reduce((a, x) => a + x * x, 0) / c.length) * 7);
    const bar = Math.max(4, loud * h);
    g.fillRect(i * 7, (h - bar) / 2, 4, bar);
  });
}
