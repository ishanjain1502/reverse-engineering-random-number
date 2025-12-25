#!/usr/bin/env python3
"""
XorShift128+ PRNG state recovery using Z3 solver.
Recovers internal state from observed Math.random() outputs.
"""
from z3 import *

def xs128p_step(s0, s1):
    """One step of XorShift128+ PRNG (symbolic or concrete)"""
    t = s0
    new_s0 = s1

    t ^= (t << 23) & 0xFFFFFFFFFFFFFFFF  # Mask to 64 bits for concrete values
    t ^= LShR(t, 17) if is_bv(t) else (t >> 17)
    t ^= s1
    t ^= LShR(s1, 26) if is_bv(s1) else (s1 >> 26)

    new_s1 = t
    out = (new_s0 + new_s1) & 0xFFFFFFFFFFFFFFFF if not is_bv(new_s0) else (new_s0 + new_s1)

    return new_s0, new_s1, out


def symbolic_xs128p_step(s0, s1):
    """One step of XorShift128+ PRNG (symbolic version for Z3)"""
    t = s0
    new_s0 = s1

    # t ^= t << 23
    t = t ^ (t << 23)
    # t ^= t >> 17 (logical shift right)
    t = t ^ LShR(t, 17)
    # t ^= s1
    t = t ^ s1
    # t ^= s1 >> 26
    t = t ^ LShR(s1, 26)

    new_s1 = t
    out = new_s0 + new_s1

    return new_s0, new_s1, out


def recover_state(observed_values):
    """
    Recover XorShift128+ internal state from observed Math.random() outputs.
    
    Args:
        observed_values: List of observed Math.random() outputs (floats in [0, 1))
    
    Returns:
        Tuple of (s0, s1) - the recovered internal state
    """
    solver = Solver()

    # Unknown internal state - 64-bit bitvectors
    s0 = BitVec("s0", 64)
    s1 = BitVec("s1", 64)

    for r in observed_values:
        # Step the PRNG
        ns0, ns1, out = symbolic_xs128p_step(s0, s1)
        s0, s1 = ns0, ns1

        # Convert observed float to the leaked top 53 bits
        leaked = int(r * (2 ** 53))

        # Extract top 53 bits: out >> 11 (bits 63 down to 11)
        top53 = Extract(63, 11, out)

        solver.add(top53 == leaked)

    if solver.check() != sat:
        raise RuntimeError("Failed to recover state")

    model = solver.model()
    
    # Get original s0 and s1
    s0_sym = BitVec("s0", 64)
    s1_sym = BitVec("s1", 64)
    
    recovered_s0 = model.eval(s0_sym).as_long()
    recovered_s1 = model.eval(s1_sym).as_long()

    return recovered_s0, recovered_s1


class XorShift128Plus:
    """XorShift128+ PRNG implementation for verification"""
    
    def __init__(self, s0, s1):
        self.s0 = s0 & 0xFFFFFFFFFFFFFFFF
        self.s1 = s1 & 0xFFFFFFFFFFFFFFFF
    
    def next_raw(self):
        """Generate next raw 64-bit value"""
        t = self.s0
        s1 = self.s1
        
        self.s0 = s1
        t ^= (t << 23) & 0xFFFFFFFFFFFFFFFF
        t ^= (t >> 17)
        t ^= s1
        t ^= (s1 >> 26)
        self.s1 = t
        
        return (self.s0 + self.s1) & 0xFFFFFFFFFFFFFFFF
    
    def next(self):
        """Generate next Math.random()-style value in [0, 1)"""
        raw = self.next_raw()
        # Top 53 bits converted to double
        return (raw >> 11) / (2 ** 53)


if __name__ == "__main__":
    # Paste observed Math.random outputs here
    observed = [ 0.7212895558674994, 0.3928428954097096 ]

    print("Observed values:", observed)
    print("Recovering state...")

    s0, s1 = recover_state(observed)

    print(f"Recovered s0: {s0} (0x{s0:016x})")
    print(f"Recovered s1: {s1} (0x{s1:016x})")

    # Verify by recreating the PRNG and predicting next values
    cracked = XorShift128Plus(s0, s1)
    
    # Skip the observed values (they were used to recover state)
    for _ in observed:
        cracked.next()

    print("\nPredicted next Math.random() values:")
    for i in range(5):
        print(f"  {i + 1}: {cracked.next()}")

