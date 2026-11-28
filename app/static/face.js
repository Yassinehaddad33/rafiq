// RAFIK's animated face: a calm round companion that shows what the call is doing.
// States: idle, ringing, listening, thinking, speaking, alert. Written for RAFIK.
class RafikFace {
  constructor(canvas) {
    this.c = canvas; this.ctx = canvas.getContext("2d");
    this.state = "idle"; this.level = 0; this.target = 0; this.t = 0; this.blink = 0; this.nextBlink = 2;
    this.resize(); addEventListener("resize", () => this.resize());
    requestAnimationFrame(ts => this.frame(ts));
  }
  resize() {
    const r = this.c.getBoundingClientRect(), d = devicePixelRatio || 1;
    this.c.width = Math.max(1, r.width * d); this.c.height = Math.max(1, r.height * d);
    this.ctx.setTransform(d, 0, 0, d, 0, 0); this.w = r.width; this.h = r.height;
  }
  set(state) { this.state = state; if (!this.w) this.resize(); }
  pulse(v = 1) { this.target = Math.max(this.target, v); }
  frame(ts) {
    const dt = Math.min(0.05, (ts - (this.last || ts)) / 1000); this.last = ts; this.t += dt;
    if (!this.w) this.resize();
    if (this.state === "speaking") this.target = Math.max(this.target, 0.35 + 0.65 * Math.abs(Math.sin(this.t * 11) * Math.sin(this.t * 4.3)));
    this.level += (this.target - this.level) * Math.min(1, dt * 14); this.target *= Math.pow(0.02, dt);
    this.nextBlink -= dt; if (this.nextBlink <= 0) { this.blink = 1; this.nextBlink = 2.5 + Math.random() * 3; }
    this.blink = Math.max(0, this.blink - dt * 7);
    this.draw(); requestAnimationFrame(t => this.frame(t));
  }
  draw() {
    const { ctx, w, h, t, state } = this; ctx.clearRect(0, 0, w, h);
    const cx = w / 2, cy = h / 2, R = Math.min(w, h) * 0.32;
    const palette = {
      idle: ["#14b8a6", "#0f766e"], ringing: ["#2dd4bf", "#0f766e"], listening: ["#34d399", "#047857"],
      thinking: ["#60a5fa", "#1d4ed8"], speaking: ["#2dd4bf", "#0f766e"], alert: ["#f87171", "#b91c1c"]
    }[state] || ["#14b8a6", "#0f766e"];
    const rings = state === "ringing" ? 3 : (state === "listening" || state === "alert") ? 2 : 1;
    for (let i = 0; i < rings; i++) {
      const p = ((t * (state === "ringing" ? 0.9 : 0.45)) + i / rings) % 1;
      ctx.beginPath(); ctx.arc(cx, cy, R * (1.05 + p * 0.55), 0, Math.PI * 2);
      ctx.strokeStyle = palette[0] + Math.round((1 - p) * 90).toString(16).padStart(2, "0"); ctx.lineWidth = 3; ctx.stroke();
    }
    const breathe = 1 + Math.sin(t * 1.6) * 0.015 + this.level * 0.04;
    const g = ctx.createRadialGradient(cx - R * 0.35, cy - R * 0.45, R * 0.1, cx, cy, R * 1.1);
    g.addColorStop(0, palette[0]); g.addColorStop(1, palette[1]);
    ctx.beginPath(); ctx.arc(cx, cy, R * breathe, 0, Math.PI * 2); ctx.fillStyle = g; ctx.fill();
    let lookX = 0, lookY = 0;
    if (state === "thinking") { lookX = Math.cos(t * 2) * R * 0.06; lookY = -R * 0.08; }
    if (state === "listening") lookX = Math.sin(t * 0.8) * R * 0.03;
    const eyeH = R * 0.16 * (1 - this.blink * 0.9) * (state === "alert" ? 0.75 : 1), eyeW = R * 0.11;
    ctx.fillStyle = "#fff";
    for (const s of [-1, 1]) {
      ctx.beginPath(); ctx.ellipse(cx + s * R * 0.33 + lookX, cy - R * 0.15 + lookY, eyeW, Math.max(1.5, eyeH), 0, 0, Math.PI * 2); ctx.fill();
      if (state === "alert") { ctx.strokeStyle = "#fff"; ctx.lineWidth = 3; ctx.beginPath(); ctx.moveTo(cx + s * R * 0.48, cy - R * 0.33); ctx.lineTo(cx + s * R * 0.2, cy - R * 0.43); ctx.stroke(); }
    }
    ctx.strokeStyle = "#fff"; ctx.fillStyle = "rgba(255,255,255,.95)"; ctx.lineWidth = R * 0.06; ctx.lineCap = "round";
    const my = cy + R * 0.3, mw = R * 0.32;
    if (state === "speaking" && this.level > 0.08) {
      ctx.beginPath(); ctx.ellipse(cx, my, mw * (0.7 + this.level * 0.2), R * 0.05 + this.level * R * 0.16, 0, 0, Math.PI * 2); ctx.fill();
    } else if (state === "thinking") {
      ctx.beginPath(); ctx.moveTo(cx - mw * 0.5, my); ctx.lineTo(cx + mw * 0.5, my); ctx.stroke();
      for (let i = 0; i < 3; i++) { const a = t * 3 + i * 2.1; ctx.beginPath(); ctx.arc(cx + Math.cos(a) * R * 1.25, cy + Math.sin(a) * R * 1.25, 4, 0, Math.PI * 2); ctx.fillStyle = palette[0]; ctx.fill(); }
    } else if (state === "alert") {
      ctx.beginPath(); ctx.moveTo(cx - mw * 0.6, my + R * 0.05); ctx.quadraticCurveTo(cx, my - R * 0.06, cx + mw * 0.6, my + R * 0.05); ctx.stroke();
    } else {
      ctx.beginPath(); ctx.moveTo(cx - mw, my - R * 0.04); ctx.quadraticCurveTo(cx, my + R * 0.16, cx + mw, my - R * 0.04); ctx.stroke();
    }
  }
}
