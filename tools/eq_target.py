import pickle, math, bisect, sys

if len(sys.argv) < 2 or len(sys.argv) > 3:
    sys.exit("usage: python eq_target.py <measurements.pkl> [harman|flat|bw803d3]")
ms = pickle.load(open(sys.argv[1], "rb"))
target_name = sys.argv[2].lower() if len(sys.argv) == 3 else "harman"
if target_name not in ("harman", "flat", "bw803d3"):
    sys.exit("unknown target %r (choose harman, flat, or bw803d3)" % target_name)
bands = [25, 40, 63, 100, 160, 250, 400, 630, 1000, 1600, 2500, 4000, 6300, 10000, 16000]
names = ["baseline", "front left", "rear right", "rear left", "front right"]

def interp_spl(m, f):
    fr, s = m["freq"], m["spl"]
    if f <= fr[0]: return s[0]
    if f >= fr[-1]: return s[-1]
    i = bisect.bisect_left(fr, f)
    x = (math.log(f) - math.log(fr[i - 1])) / (math.log(fr[i]) - math.log(fr[i - 1]))
    return s[i - 1] + (s[i] - s[i - 1]) * x

def harman_target(f):
    if f <= 60: return 9.0
    if f <= 160:
        x = (math.log(f) - math.log(60)) / (math.log(160) - math.log(60))
        return 9.0 * (1 - x)
    if f <= 3000: return 0.0
    x = (math.log(f) - math.log(3000)) / (math.log(20000) - math.log(3000))
    return -6.0 * x

# Digitized Bowers & Wilkins 803 D3 Estimated In-Room Response (Spinorama vendor
# measurement, normalized 0 dB @ 1 kHz; CC BY-NC-SA 4.0). Below the ~40.5 Hz
# graph cutoff the lowest digitized value is held, so 25/40 Hz are approximate.
BW803D3_TARGET = {
    25: -0.556, 40: -0.556, 63: 2.104, 100: 3.113, 160: 2.907,
    250: 2.185, 400: 0.625, 630: 0.859, 1000: 0.0, 1600: 1.312,
    2500: -1.236, 4000: 0.167, 6300: 0.832, 10000: 2.118, 16000: -0.451,
}

def target_at(f):
    if target_name == "harman":
        return harman_target(f)
    if target_name == "flat":
        return 0.0
    if f <= bands[0]:
        return BW803D3_TARGET[bands[0]]
    if f >= bands[-1]:
        return BW803D3_TARGET[bands[-1]]
    i = bisect.bisect_left(bands, f)
    if bands[i] == f:
        return BW803D3_TARGET[f]
    x = (math.log(f) - math.log(bands[i - 1])) / (math.log(bands[i]) - math.log(bands[i - 1]))
    return BW803D3_TARGET[bands[i - 1]] + (BW803D3_TARGET[bands[i]] - BW803D3_TARGET[bands[i - 1]]) * x

# per-speaker SPL at bands
speaker = [[interp_spl(m, b) for b in bands] for m in ms[1:5]]  # FL, RR, RL, FR

# power sum (incoherent) -> total driver-position response
total = [10 * math.log10(sum(10 ** (sp[i] / 10.0) for sp in speaker)) for i in range(15)]
# arithmetic mean for comparison
mean = [sum(sp[i] for sp in speaker) / 4.0 for i in range(15)]
# baseline (m0) if it is the full-system measurement
base = [interp_spl(ms[0], b) for b in bands]

def eq_for(spl):
    i1k = bands.index(1000)
    off = spl[i1k]
    return [round(target_at(b) - v + off, 1) for b, v in zip(bands, spl)]

if target_name != "harman":
    print("target:", target_name)
print("band     FL    RR    RL    FR  | power total  pwr EQ   | mean total  base(m0)")
for i, b in enumerate(bands):
    pwr = total[i]
    peq = eq_for(total)[i]
    print("%4d   %5.1f %5.1f %5.1f %5.1f | %6.1f   %6.1f  | %6.1f   %6.1f"
          % (b, speaker[0][i], speaker[1][i], speaker[2][i], speaker[3][i],
             pwr, peq, mean[i], base[i]))

peq = eq_for(total)
meq = eq_for(mean)
beq = eq_for(base)
print()
print("power-sum EQ range: %.1f..%.1f  |  mean EQ range: %.1f..%.1f  |  baseline EQ range: %.1f..%.1f"
      % (min(peq), max(peq), min(meq), max(meq), min(beq), max(beq)))
