'use strict';
// Deterministic 32-bit PRNG (Mulberry32) with integer basis-point helpers
// for cross-platform bit-exact simulation replay.
class PRNG {
  constructor(seed = 1985) {
    this.state = (Number(seed) >>> 0) || 1;
  }
  nextUint32() {
    let t = (this.state += 0x6d2b79f5);
    t = Math.imul(t ^ (t >>> 15), t | 1);
    t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
    return ((t ^ (t >>> 14)) >>> 0);
  }
  nextFloat() {
    return this.nextUint32() / 4294967296;
  }
  nextInt(min, max) {
    if (max <= min) return min;
    return min + (this.nextUint32() % (max - min + 1));
  }
  // Basis points: 0..10000 (e.g. 2500 = 25.00%)
  chanceBps(bps) {
    if (bps <= 0) return false;
    if (bps >= 10000) return true;
    return (this.nextUint32() % 10000) < bps;
  }
  pick(arr) {
    return arr.length ? arr[this.nextUint32() % arr.length] : null;
  }
}

module.exports = { PRNG };
