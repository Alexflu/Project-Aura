// Deliberate dwell, not a single-frame command. Gaps and low confidence reset it.
export class PalmHold {
  constructor() { this.reset(); }
  reset() { this.since = null; this.last = null; }
  update(score, now) {
    if (!Number.isFinite(score) || score < .8 || !Number.isFinite(now) ||
        (this.last !== null && (now <= this.last || now - this.last > 500))) {
      this.reset();
      return 0;
    }
    this.last = now;
    if (this.since === null) this.since = now;
    return Math.min(1, (now - this.since) / 1200);
  }
}
