/**
 * 纯 Web Audio API 北宋声景合成器 (零外部音频文件)
 * - 汴河流水潺潺声 (随玩家与河道距离实时衰减)
 * - 东郊虫鸣微风 vs 城内市井低语 (随玩家所在分区自动混合)
 * - 地面材质感知脚步声 (wood / stone / dirt)
 */
import { getWaterSignedDistance } from './terrain.js';

export class SongSoundscape {
  constructor() {
    this.ctx = null;
    this.masterGain = null;
    this.waterGain = null;
    this.marketGain = null;
    this.windGain = null;
    this.muted = false;
    this.initialized = false;
  }

  unlock() {
    if (this.initialized) {
      if (this.ctx && this.ctx.state === 'suspended') {
        this.ctx.resume();
      }
      return;
    }
    const AudioCtx = window.AudioContext || window.webkitAudioContext;
    if (!AudioCtx) return;

    this.ctx = new AudioCtx();
    this.masterGain = this.ctx.createGain();
    this.masterGain.gain.value = this.muted ? 0 : 0.45;
    this.masterGain.connect(this.ctx.destination);

    // 粉红噪声缓冲 (4 秒循环)
    const sr = this.ctx.sampleRate;
    const len = sr * 4;
    const noiseBuf = this.ctx.createBuffer(1, len, sr);
    const data = noiseBuf.getChannelData(0);
    let b0 = 0, b1 = 0, b2 = 0;
    for (let i = 0; i < len; i++) {
      const white = Math.random() * 2 - 1;
      b0 = 0.997 * b0 + white * 0.029;
      b1 = 0.985 * b1 + white * 0.032;
      b2 = 0.950 * b2 + white * 0.048;
      data[i] = (b0 + b1 + b2 + white * 0.12) * 0.28;
    }

    // 1. 汴河水声通道 (带通 420Hz)
    const waterSrc = this.ctx.createBufferSource();
    waterSrc.buffer = noiseBuf;
    waterSrc.loop = true;
    const waterFilter = this.ctx.createBiquadFilter();
    waterFilter.type = 'bandpass';
    waterFilter.frequency.value = 420;
    waterFilter.Q.value = 0.7;
    this.waterGain = this.ctx.createGain();
    this.waterGain.gain.value = 0.04;
    waterSrc.connect(waterFilter).connect(this.waterGain).connect(this.masterGain);
    waterSrc.start();

    // 2. 春日微风通道 (低通 260Hz)
    const windSrc = this.ctx.createBufferSource();
    windSrc.buffer = noiseBuf;
    windSrc.loop = true;
    const windFilter = this.ctx.createBiquadFilter();
    windFilter.type = 'lowpass';
    windFilter.frequency.value = 260;
    this.windGain = this.ctx.createGain();
    this.windGain.gain.value = 0.05;
    windSrc.connect(windFilter).connect(this.windGain).connect(this.masterGain);
    windSrc.start();

    // 3. 汴京市井人气通道 (带通 750Hz)
    const marketSrc = this.ctx.createBufferSource();
    marketSrc.buffer = noiseBuf;
    marketSrc.loop = true;
    const marketFilter = this.ctx.createBiquadFilter();
    marketFilter.type = 'bandpass';
    marketFilter.frequency.value = 720;
    marketFilter.Q.value = 1.1;
    this.marketGain = this.ctx.createGain();
    this.marketGain.gain.value = 0.02;
    marketSrc.connect(marketFilter).connect(this.marketGain).connect(this.masterGain);
    marketSrc.start();

    this.initialized = true;
  }

  setMuted(muted) {
    this.muted = !!muted;
    if (this.masterGain && this.ctx) {
      this.masterGain.gain.setTargetAtTime(
        this.muted ? 0 : 0.45,
        this.ctx.currentTime,
        0.08
      );
    }
    return this.muted;
  }

  toggleMute() {
    return this.setMuted(!this.muted);
  }

  updateSpatial(x, z) {
    if (!this.initialized || !this.ctx || this.muted) return;
    const now = this.ctx.currentTime;

    // 河道距离衰减
    const dWater = Math.max(0, getWaterSignedDistance(x, z));
    const waterLevel = Math.max(0.01, 0.16 * Math.exp(-dWater / 18));
    this.waterGain.gain.setTargetAtTime(waterLevel, now, 0.25);

    // 西进城内市井氛围渐强
    const urbanRatio = Math.min(1, Math.max(0, (80 - x) / 170));
    this.marketGain.gain.setTargetAtTime(0.015 + urbanRatio * 0.08, now, 0.35);
    this.windGain.gain.setTargetAtTime(0.075 - urbanRatio * 0.04, now, 0.35);
  }

  playFootstep(material) {
    if (!this.initialized || !this.ctx || this.muted) return;
    const now = this.ctx.currentTime;
    const osc = this.ctx.createOscillator();
    const gain = this.ctx.createGain();

    if (material === 'wood') {
      osc.type = 'triangle';
      osc.frequency.setValueAtTime(145 + Math.random() * 20, now);
      osc.frequency.exponentialRampToValueAtTime(68, now + 0.07);
      gain.gain.setValueAtTime(0.07, now);
      gain.gain.exponentialRampToValueAtTime(0.001, now + 0.08);
    } else if (material === 'stone') {
      osc.type = 'sine';
      osc.frequency.setValueAtTime(240 + Math.random() * 30, now);
      osc.frequency.exponentialRampToValueAtTime(110, now + 0.045);
      gain.gain.setValueAtTime(0.05, now);
      gain.gain.exponentialRampToValueAtTime(0.001, now + 0.055);
    } else {
      osc.type = 'sine';
      osc.frequency.setValueAtTime(95 + Math.random() * 15, now);
      osc.frequency.exponentialRampToValueAtTime(48, now + 0.065);
      gain.gain.setValueAtTime(0.04, now);
      gain.gain.exponentialRampToValueAtTime(0.001, now + 0.07);
    }

    osc.connect(gain).connect(this.masterGain);
    osc.start(now);
    osc.stop(now + 0.09);
  }
}
