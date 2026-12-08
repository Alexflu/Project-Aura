import {PalmHold} from "/palm-hold.js";

const $ = id => document.getElementById(id);
const token = location.hash.slice(1);
let generation = 0, active = null, pumping = false, polling = false;
let enabled = false, gesturesInstalled = false;
const hold = new PalmHold();

async function api(path, data, extra = {}) {
  const response = await fetch(path, {
    method: data === undefined ? "GET" : "POST",
    headers: {Authorization: `Bearer ${token}`, ...(data === undefined ? {} : {"Content-Type": "application/json"}), ...extra.headers},
    body: data === undefined ? undefined : JSON.stringify(data),
    signal: AbortSignal.timeout(3000), cache: "no-store", ...extra,
  });
  const body = await response.json();
  if (!response.ok) throw new Error(body.error || `Local service: ${response.status}`);
  return body;
}

function controls() {
  for (const id of ["camera", "microphone", "refresh", "gesture", "share"]) $(id).disabled = !!active;
  $("gesture").disabled ||= !gesturesInstalled;
  $("start").disabled = !!active || !enabled || !token;
  $("stop").disabled = !active;
}

async function devices() {
  const list = await navigator.mediaDevices.enumerateDevices();
  for (const [id, kind] of [["camera", "videoinput"], ["microphone", "audioinput"]]) {
    const select = $(id), chosen = select.value;
    select.replaceChildren(new Option(`Default ${id}`, "default"), new Option("Off", "off"));
    list.filter(d => d.kind === kind && d.deviceId && d.deviceId !== "default").forEach((d, i) =>
      select.add(new Option(d.label || `${id} ${i + 1}`, d.deviceId)));
    select.value = [...select.options].some(o => o.value === chosen) ? chosen : "default";
  }
}

function stop(reason = "Stopped. Devices are off.", source = "user") {
  generation++;
  const previous = active;
  active = null;
  previous?.stream?.getTracks().forEach(track => track.stop());
  previous?.worker?.terminate();
  if (previous?.audio) void previous.audio.close().catch(() => {});
  $("preview").srcObject = null;
  $("placeholder").hidden = false;
  $("indicator").textContent = "Devices off";
  $("indicator").classList.remove("active");
  $("level").value = $("hold").value = 0;
  $("levelText").textContent = "0%";
  $("status").textContent = reason;
  hold.reset();
  controls();
  if (previous?.session) return api("/api/stop", {session: previous.session, reason: source}).catch(() => {});
}

function initGestures(state) {
  const worker = new Worker("/gesture-worker.js", {type: "module"});
  state.worker = worker;
  $("gestureInfo").textContent = "Loading local gesture model…";
  const fail = () => {
    if (active !== state) return;
    worker.terminate(); state.worker = null; state.palmScore = 0; hold.reset();
    $("hold").value = 0;
    $("gestureInfo").textContent = "Gesture detection unavailable. Use Stop devices or Escape.";
  };
  state.failGestures = fail;
  worker.onerror = event => { console.warn("Local gesture worker:", event.message); fail(); };
  worker.onmessage = ({data}) => {
    if (active !== state) return;
    if (data.type === "ready") {
      state.workerReady = true;
      $("gestureInfo").textContent = "Gesture detection ready. Hold an open palm for 1.2 seconds to stop.";
    }
    if (data.type === "error") { console.warn("Local gesture model:", data.message); fail(); }
    if (data.type === "result") {
      state.workerBusy = false;
      state.lastGestureAt = data.at;
      // A late result must not count as a continuous hand hold.
      state.palmScore = performance.now() - data.at < 500 ? data.score : 0;
      const progress = hold.update(state.palmScore, data.at);
      $("hold").value = progress;
      if (progress >= 1) void stop("Open palm detected. Capture stopped; press Start when ready.", "gesture");
    }
  };
  worker.postMessage({type: "init"});
  setTimeout(() => { if (active === state && !state.workerReady) fail(); }, 20000);
}

async function start() {
  if (active || !enabled) return;
  const op = ++generation;
  const options = {camera: $("camera").value !== "off", microphone: $("microphone").value !== "off",
    share_frames: $("share").checked, gesture_stop: $("gesture").checked};
  const state = {session: null, stream: null, sequence: 0, palmScore: 0, options};
  active = state; controls();
  $("status").textContent = "Requesting the selected devices…";
  try {
    const result = await api("/api/start", options);
    if (op !== generation) {
      await api("/api/stop", {session: result.session, reason: "user"});
      return;
    }
    state.session = result.session;
    const selected = id => $(id).value === "default" ? {} : {deviceId: {exact: $(id).value}};
    const stream = await navigator.mediaDevices.getUserMedia({
      video: options.camera ? {...selected("camera"), width: {ideal: 640}, height: {ideal: 480}, frameRate: {ideal: 15, max: 15}} : false,
      audio: options.microphone ? {...selected("microphone"), echoCancellation: true, noiseSuppression: true} : false,
    });
    if (op !== generation) { stream.getTracks().forEach(t => t.stop()); return; }
    state.stream = stream;
    stream.getTracks().forEach(t => t.addEventListener("ended", () => { if (active === state) void stop("Device disconnected. Select a device and start again."); }));
    if (options.camera) {
      $("preview").srcObject = new MediaStream(stream.getVideoTracks());
      await $("preview").play();
      if (op !== generation) return;
      $("placeholder").hidden = true;
    }
    if (options.microphone) {
      state.audio = new AudioContext();
      state.analyser = state.audio.createAnalyser();
      state.analyser.fftSize = 512;
      state.samples = new Float32Array(512);
      state.audio.createMediaStreamSource(new MediaStream(stream.getAudioTracks())).connect(state.analyser);
      await state.audio.resume(); // Never connect the microphone to speakers.
      if (op !== generation) return;
    }
    if (options.gesture_stop) initGestures(state);
    $("indicator").textContent = [options.camera && "Camera on", options.microphone && "Mic on"].filter(Boolean).join(" · ");
    $("indicator").classList.add("active");
    $("status").textContent = "Local preview active. No cloud connection.";
    await devices();
  } catch (error) {
    if (op === generation) void stop(`${error.name === "NotAllowedError" ? "Browser permission was not granted" : error.message}. Devices are off.`);
  }
}

async function pump() {
  const state = active;
  if (!state?.session || pumping) return;
  pumping = true;
  try {
    let level = 0;
    if (state.analyser) {
      state.analyser.getFloatTimeDomainData(state.samples);
      level = Math.min(1, Math.sqrt(state.samples.reduce((sum, x) => sum + x*x, 0) / state.samples.length));
    }
    $("level").value = level;
    $("levelText").textContent = `${Math.round(level * 100)}%`;
    const tracks = state.stream?.getTracks() || [];
    const live = kind => tracks.some(t => t.kind === kind && t.readyState === "live" && !t.muted);
    if (!state.lastGestureAt || performance.now() - state.lastGestureAt >= 500) {
      state.palmScore = 0; hold.reset(); $("hold").value = 0;
    }
    await api("/api/observe", {session: state.session, sequence: ++state.sequence,
      camera: live("video"), microphone: live("audio"), level: live("audio") ? level : 0, palm_score: state.palmScore});
    if (active !== state) return;
    const video = $("preview");
    if (state.workerBusy && performance.now() - state.workerSentAt > 2000) state.failGestures();
    if (state.worker && state.workerReady && !state.workerBusy && live("video") && video.readyState >= 2 && video.currentTime !== state.lastVideoTime) {
      state.workerBusy = true;
      state.workerSentAt = performance.now();
      state.lastVideoTime = video.currentTime;
      const frame = await createImageBitmap(video);
      if (active !== state) { frame.close(); return; }
      state.worker.postMessage({type: "frame", frame, at: performance.now()}, [frame]);
    }
    if (state.options.share_frames && video.readyState >= 2 && state.sequence % 2 === 0) {
      const canvas = document.createElement("canvas");
      const scale = Math.min(1, 640 / video.videoWidth, 480 / video.videoHeight);
      canvas.width = Math.max(1, Math.round(video.videoWidth * scale));
      canvas.height = Math.max(1, Math.round(video.videoHeight * scale));
      canvas.getContext("2d").drawImage(video, 0, 0, canvas.width, canvas.height);
      const jpeg = await new Promise(resolve => canvas.toBlob(resolve, "image/jpeg", .65));
      if (active !== state || !jpeg) return;
      const result = await fetch("/api/frame", {method: "POST", headers: {Authorization: `Bearer ${token}`,
        "Content-Type": "image/jpeg", "X-Aura-Session": state.session}, body: jpeg, signal: AbortSignal.timeout(3000)});
      if (!result.ok) throw new Error("Local frame sharing stopped");
    }
  } catch (error) { if (active === state) void stop(`Capture stopped: ${error.message}`); }
  finally { pumping = false; }
}

async function poll() {
  if (polling || !token) return;
  polling = true;
  const state = active;
  try {
    const status = await api("/api/status");
    enabled = status.enabled; gesturesInstalled = status.gestures_installed;
    if (state && active === state && state.session && !status.active) void stop(status.reason);
    if (!gesturesInstalled) $("gestureInfo").textContent = "Optional gesture model is not installed. Camera and microphone preview still work.";
    if (!enabled && !active) $("status").textContent = "Aura is paused. Resume Aura before starting devices.";
  } catch {
    enabled = false;
    if (active) void stop("Aura's local connection ended. Devices are off.");
    else $("status").textContent = "Local connection unavailable. Open Camera & microphone from Aura again.";
  } finally { polling = false; controls(); }
}

$("start").addEventListener("click", start);
$("stop").addEventListener("click", () => void stop());
$("refresh").addEventListener("click", () => devices().catch(e => { $("status").textContent = e.message; }));
document.addEventListener("keydown", event => { if (event.key === "Escape") void stop(); });
window.addEventListener("pagehide", () => void stop());
navigator.mediaDevices?.addEventListener("devicechange", () => { if (!active) void devices(); });
if (!token) $("status").textContent = "Open this panel using Camera & microphone in Aura Studio.";
if (!navigator.mediaDevices) $("status").textContent = "This browser does not provide local camera access.";
else void devices().catch(() => {});
controls(); void poll();
setInterval(pump, 250); setInterval(poll, 1000);
