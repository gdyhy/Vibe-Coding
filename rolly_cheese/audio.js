// Procedural Foley & Cartoon SFX Engine for xQc's Rolly Cheese Game

class SoundEngine {
  constructor() {
    this.ctx = null;
    this.muted = false;
    this.noiseBuf = null;
    this.rollGain = null;
    this.rollFilter = null;
    this.windGain = null;
    this.chargeOsc = null;
    this.chargeGain = null;
  }

  ensureCtx() {
    if (this.muted) return null;
    if (!this.ctx) {
      const AC = window.AudioContext || window.webkitAudioContext;
      if (!AC) return null;
      this.ctx = new AC();
      this._buildNoiseBuffer();
      this._initLoops();
    }
    if (this.ctx.state === 'suspended') {
      this.ctx.resume().catch(() => {});
    }
    return this.ctx;
  }

  _buildNoiseBuffer() {
    const sr = this.ctx.sampleRate;
    const len = sr * 2;
    const buf = this.ctx.createBuffer(1, len, sr);
    const data = buf.getChannelData(0);
    let last = 0;
    for (let i = 0; i < len; i++) {
      const white = Math.random() * 2 - 1;
      last = (last + 0.08 * white) / 1.08;
      data[i] = last * 2.5;
    }
    this.noiseBuf = buf;
  }

  _initLoops() {
    if (!this.ctx || !this.noiseBuf) return;

    // 1. Filtered noise wooden/material rolling Foley
    const rollSrc = this.ctx.createBufferSource();
    rollSrc.buffer = this.noiseBuf;
    rollSrc.loop = true;
    const rollFilter = this.ctx.createBiquadFilter();
    rollFilter.type = 'bandpass';
    rollFilter.frequency.value = 180;
    rollFilter.Q.value = 1.6;
    const rollGain = this.ctx.createGain();
    rollGain.gain.value = 0;
    rollSrc.connect(rollFilter);
    rollFilter.connect(rollGain);
    rollGain.connect(this.ctx.destination);
    rollSrc.start();
    this.rollFilter = rollFilter;
    this.rollGain = rollGain;

    // 2. High-altitude gentle wind breeze
    const windSrc = this.ctx.createBufferSource();
    windSrc.buffer = this.noiseBuf;
    windSrc.loop = true;
    const windFilter = this.ctx.createBiquadFilter();
    windFilter.type = 'lowpass';
    windFilter.frequency.value = 320;
    const windGain = this.ctx.createGain();
    windGain.gain.value = 0.018;
    windSrc.connect(windFilter);
    windFilter.connect(windGain);
    windGain.connect(this.ctx.destination);
    windSrc.start();
    this.windGain = windGain;

    // 3. Subtle spring/wood creak during charge
    const chargeOsc = this.ctx.createOscillator();
    chargeOsc.type = 'triangle';
    chargeOsc.frequency.value = 140;
    const chargeGain = this.ctx.createGain();
    chargeGain.gain.value = 0;
    chargeOsc.connect(chargeGain);
    chargeGain.connect(this.ctx.destination);
    chargeOsc.start();
    this.chargeOsc = chargeOsc;
    this.chargeGain = chargeGain;
  }

  setMuted(m) {
    this.muted = !!m;
    if (!this.ctx) return;
    const t = this.ctx.currentTime;
    if (this.rollGain) this.rollGain.gain.setTargetAtTime(0, t, 0.04);
    if (this.windGain) this.windGain.gain.setTargetAtTime(this.muted ? 0 : 0.018, t, 0.06);
    if (this.chargeGain) this.chargeGain.gain.setTargetAtTime(0, t, 0.04);
  }

  updateRollLoop(speed, grounded, wheelKey = 'cheese') {
    if (!this.ctx || !this.rollGain || this.muted) return;
    const t = this.ctx.currentTime;
    if (!grounded || speed < 0.45) {
      this.rollGain.gain.setTargetAtTime(0, t, 0.05);
      return;
    }
    const norm = Math.min(1, speed / 14);
    const baseFreq = (wheelKey === 'cap' || wheelKey === 'tin') ? 420 : wheelKey === 'donut' ? 140 : 210;
    this.rollFilter.frequency.setTargetAtTime(baseFreq + norm * 320, t, 0.05);
    this.rollGain.gain.setTargetAtTime(0.03 + norm * 0.06, t, 0.05);
  }

  updateChargeLoop(chargeRatio, isCharging) {
    if (!this.ctx || !this.chargeGain || this.muted) return;
    const t = this.ctx.currentTime;
    if (!isCharging) {
      this.chargeGain.gain.setTargetAtTime(0, t, 0.03);
      return;
    }
    this.chargeOsc.frequency.setTargetAtTime(150 + chargeRatio * 240, t, 0.03);
    this.chargeGain.gain.setTargetAtTime(0.025 + chargeRatio * 0.02, t, 0.03);
  }

  playJump(chargeRatio = 0) {
    const ctx = this.ensureCtx();
    if (!ctx) return;
    const t = ctx.currentTime;
    // Bouncy spring pop
    const osc = ctx.createOscillator();
    const gain = ctx.createGain();
    osc.type = 'sine';
    osc.frequency.setValueAtTime(190 + chargeRatio * 70, t);
    osc.frequency.exponentialRampToValueAtTime(480 + chargeRatio * 260, t + 0.14);
    gain.gain.setValueAtTime(0.14, t);
    gain.gain.exponentialRampToValueAtTime(0.001, t + 0.17);
    osc.connect(gain);
    gain.connect(ctx.destination);
    osc.start(t);
    osc.stop(t + 0.18);

    // Cute mouse squeak on charged jump
    if (chargeRatio > 0.35) {
      const sq = ctx.createOscillator();
      const sqG = ctx.createGain();
      sq.type = 'sine';
      sq.frequency.setValueAtTime(1250, t + 0.02);
      sq.frequency.exponentialRampToValueAtTime(1750, t + 0.09);
      sqG.gain.setValueAtTime(0.045, t + 0.02);
      sqG.gain.exponentialRampToValueAtTime(0.001, t + 0.11);
      sq.connect(sqG);
      sqG.connect(ctx.destination);
      sq.start(t + 0.02);
      sq.stop(t + 0.12);
    }
  }

  playLand(intensity = 0.5) {
    const ctx = this.ensureCtx();
    if (!ctx) return;
    const t = ctx.currentTime;
    // Punchy wooden-deck thud
    const osc = ctx.createOscillator();
    const gain = ctx.createGain();
    osc.type = 'sine';
    osc.frequency.setValueAtTime(125, t);
    osc.frequency.exponentialRampToValueAtTime(38, t + 0.11);
    gain.gain.setValueAtTime(Math.min(0.24, 0.07 + intensity * 0.15), t);
    gain.gain.exponentialRampToValueAtTime(0.001, t + 0.12);
    osc.connect(gain);
    gain.connect(ctx.destination);
    osc.start(t);
    osc.stop(t + 0.13);
  }

  playBoost() {
    const ctx = this.ensureCtx();
    if (!ctx) return;
    const t = ctx.currentTime;
    const osc = ctx.createOscillator();
    const gain = ctx.createGain();
    osc.type = 'triangle';
    osc.frequency.setValueAtTime(260, t);
    osc.frequency.exponentialRampToValueAtTime(920, t + 0.26);
    gain.gain.setValueAtTime(0.12, t);
    gain.gain.exponentialRampToValueAtTime(0.001, t + 0.28);
    osc.connect(gain);
    gain.connect(ctx.destination);
    osc.start(t);
    osc.stop(t + 0.3);
  }

  playCheckpoint() {
    const ctx = this.ensureCtx();
    if (!ctx) return;
    const t = ctx.currentTime;
    [523.25, 659.25, 783.99].forEach((freq, i) => {
      const osc = ctx.createOscillator();
      const gain = ctx.createGain();
      osc.type = 'sine';
      osc.frequency.setValueAtTime(freq, t + i * 0.07);
      gain.gain.setValueAtTime(0.11, t + i * 0.07);
      gain.gain.exponentialRampToValueAtTime(0.001, t + i * 0.07 + 0.25);
      osc.connect(gain);
      gain.connect(ctx.destination);
      osc.start(t + i * 0.07);
      osc.stop(t + i * 0.07 + 0.27);
    });
  }

  playFall() {
    const ctx = this.ensureCtx();
    if (!ctx) return;
    const t = ctx.currentTime;
    const osc = ctx.createOscillator();
    const gain = ctx.createGain();
    osc.type = 'sine';
    osc.frequency.setValueAtTime(880, t);
    osc.frequency.exponentialRampToValueAtTime(240, t + 0.32);
    gain.gain.setValueAtTime(0.11, t);
    gain.gain.exponentialRampToValueAtTime(0.001, t + 0.34);
    osc.connect(gain);
    gain.connect(ctx.destination);
    osc.start(t);
    osc.stop(t + 0.35);
  }

  playVictory() {
    const ctx = this.ensureCtx();
    if (!ctx) return;
    const t = ctx.currentTime;
    [523.25, 659.25, 783.99, 1046.5].forEach((freq, i) => {
      const osc = ctx.createOscillator();
      const gain = ctx.createGain();
      osc.type = 'sine';
      osc.frequency.setValueAtTime(freq, t + i * 0.1);
      gain.gain.setValueAtTime(0.14, t + i * 0.1);
      gain.gain.exponentialRampToValueAtTime(0.001, t + i * 0.1 + 0.45);
      osc.connect(gain);
      gain.connect(ctx.destination);
      osc.start(t + i * 0.1);
      osc.stop(t + i * 0.1 + 0.48);
    });
  }
}

export const sound = new SoundEngine();
