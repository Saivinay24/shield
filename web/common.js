export const $ = (id) => document.getElementById(id);
export const rupees = (n) => "\u20B9" + n.toLocaleString("en-IN");

export async function api(token, method, path, body) {
  const raw = body instanceof ArrayBuffer || ArrayBuffer.isView(body);
  const headers = token ? { "X-Call-Token": token } : {};
  if (body && !raw) headers["Content-Type"] = "application/json";
  const r = await fetch(path, { method, headers, body: raw ? body : body && JSON.stringify(body) });
  if (!r.ok) {
    const detail = (await r.json().catch(() => ({}))).detail;
    throw new Error(typeof detail === "string" ? detail : "That did not work. Try again.");
  }
  return r;
}

/** Keep one screen in step with the call. Reconnects until the call has ended. */
export function follow(token, onState, onEnd) {
  const ws = new WebSocket(`${location.protocol === "https:" ? "wss" : "ws"}://${location.host}/ws`);
  let ended = false;
  ws.onopen = () => ws.send(token);
  ws.onmessage = (e) => onState(JSON.parse(e.data));
  ws.onclose = (e) => {
    ended = e.code === 4404 || e.code === 1000;
    ended ? onEnd() : setTimeout(() => follow(token, onState, onEnd), 1000);
  };
}

/** Colour and headline for the payment, shared by every screen. */
export function paymentLook(s) {
  if (s.payment === "released") return ["go", "Released"];
  if (s.payment === "blocked") return ["stop", "Stopped"];
  if (!s.answered) return ["calm", ""];
  return [s.voice === "likely_cloned" ? "stop" : "held", "Held"];
}
