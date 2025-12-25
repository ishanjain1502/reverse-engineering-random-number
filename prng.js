
class XorShift128Plus {
  constructor(s0, s1) {
    this.s0 = BigInt(s0);
    this.s1 = BigInt(s1);
  }

  nextBigInt() {
    let x = this.s0;
    const y = this.s1;

    this.s0 = y;

    x ^= x << 23n;
    x ^= x >> 17n;
    x ^= y;
    x ^= y >> 26n;

    this.s1 = x & ((1n << 64n) - 1n);
    return (this.s0 + this.s1) & ((1n << 64n) - 1n);
  }

  next() {
    // EXACT Math.random behavior
    return Number(this.nextBigInt() >> 11n) / 2 ** 53;
  }
}

module.exports = { XorShift128Plus };
