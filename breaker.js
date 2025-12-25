// breaker.js
const { init } = require("z3-solver");
const { XorShift128Plus } = require("./prng");
(async () => {
  const { Context } = await init();
  const { Solver, BitVec, Eq, Extract, Concat } = new Context("break");

  // Unknown internal state - 64-bit bitvectors
  let s0 = BitVec.const("s0", 64);
  let s1 = BitVec.const("s1", 64);

  function step(s0, s1) {
    let t = s0;
    const newS0 = s1;

    // t ^= t << 23
    t = t.xor(t.shl(23n));
    // t ^= t >> 17  (logical shift right)
    t = t.xor(t.lshr(17n));
    // t ^= s1
    t = t.xor(s1);
    // t ^= s1 >> 26
    t = t.xor(s1.lshr(26n));

    const newS1 = t;
    // out = newS0 + newS1
    const out = newS0.add(newS1);

    return [newS0, newS1, out];
  }

  const solver = new Solver();

  // Pasted the random observed output that i got from browser in the same sequenece
  const observed = [
  0.736070642860816,
  0.22410706946921777
]

  for (const r of observed) {
    const [ns0, ns1, out] = step(s0, s1);
    s0 = ns0;
    s1 = ns1;

    const leaked = BigInt(Math.floor(r * 2 ** 53));

    // Extract top 53 bits: out >> 11 (bits 63 down to 11)
    const top53 = Extract(63, 11, out);

    solver.add(
      Eq(top53, BitVec.val(leaked, 53))
    );
  }

  const result = await solver.check();
  if (result !== "sat") {
    throw new Error("Failed to recover state: " + result);
  }

  const model = solver.model();
  
  // Get the original s0 and s1 as need to re-create the constants to query
  const s0Const = BitVec.const("s0", 64);
  const s1Const = BitVec.const("s1", 64);
  
  const recoveredS0 = model.eval(s0Const).value();
  const recoveredS1 = model.eval(s1Const).value();

  console.log("Recovered s0:", recoveredS0);
  console.log("Recovered s1:", recoveredS1);

  const cracked = new XorShift128Plus(
    BigInt(recoveredS0),
    BigInt(recoveredS1)
  );

  
console.log("Next Math.random():", cracked.next());
})();
