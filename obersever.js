const { XorShift128Plus } = require("./prng");

const secret = new XorShift128Plus(
  0x123456789abcdef0n,
  0x0fedcba987654321n
);

const observed = [];
for (let i = 0; i < 5; i++) {
  observed.push(secret.next());
}

console.log(observed);
