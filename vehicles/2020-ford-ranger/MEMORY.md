# Car Audio Tune — Project Memory

## Goal
Extract the REW RTA measurement data from a Ford Ranger audio system and derive
EQ suggestions to match the in-car "Harman" target curve, implemented on a
PRV Audio DSP 2.4X (2-in / 4-out digital processor).

## Data
- Source file: `2020-ford-ranger-rta-measurements-bb.mdat` (324,310 bytes),
  a Java-serialized REW `.mdat`, captured 2026-08-16, 48 kHz.
- 5 RTA captures (moving-microphone method, ~115+ averages, 1/48 octave):
  | # | id        | desc      | RMS  | notes |
  |---|-----------|-----------|------|-------|
  | 0 | baseline  | ambient noise, NO sound playing (noise-floor reference) | 72.7 | not used for EQ |
  | 1 | front left  | FL speaker at driver position | 83.3 | |
  | 2 | rear right  | RR speaker at driver position | 83.2 | |
  | 3 | rear left   | RL speaker at driver position | 81.0 | |
  | 4 | front right | FR speaker at driver position | 82.9 | |
- Each measurement: `isFromRTA=True`, `ppo=96` (points/octave), 1216 points,
  3.66-23640 Hz, freq = startFreq*logStep^i, logStep=2^(1/96). `rawValues == splValues`.
- No EQ was applied when measured (all 28 filter slots = type NONE).
- Baseline (#0) doubles as the noise floor: speaker bands are all >8 dB above it
  (25 Hz tightest at +8.3 dB), so the low end is valid.

## Parser (javastream.py)
Minimal Java ObjectInputStream stream walker. Key REW quirks handled:
- Arrays: `75 <classdesc> [0x70 if TC_REFERENCE] <4-byte len> <data>` (peek logic).
- Enum constant names are TC_STRING (`74 00 04 NONE`), not raw mod-UTF.
- Classdesc superclass can be a TC_REFERENCE (e.g. `71 00 7e 00 4a` -> java.lang.Enum).
- Nested `[[` arrays read as n inner object reads.
- Events tagged with class+field context (`.ctx()`), primitive values captured
  for classes in `Reader.peek`, object-array elements tagged `Name[i]`.

Run (from this vehicle dir, e.g. `vehicles/2020-ford-ranger/`):
- `python ../../tools/javastream.py <file>.mdat` -> out.txt event log
- `python ../../tools/extract.py data/REW-data/<file>.mdat measurements.pkl` ->
  measurements.pkl (per-measurement dicts: prims, spl, raw, filters keyed by
  index, label, freq grid)
- `python ../../tools/export_csv.py measurements.pkl` -> rta_data/ (per-measurement
  CSV/JSON + octave-band table)
- `python ../../tools/make_plot.py measurements.pkl` -> rta_data/plot.svg

## EQ methodology
- Driver-position total = incoherent POWER SUM of the 4 speakers
  (RTA is magnitude-only, no phase): `10*log10(sum 10^(spl/10))`.
- Target (classic in-car Harman / Audiofrog / Andy Wehmeyer):
  +9 dB 20-60 Hz -> taper to 0 by 160 Hz -> flat 160 Hz-3 kHz ->
  gentle rolloff to -6 dB @ 20 kHz.
- EQ(band) = target(b) - total(b) + total(1 kHz). Anchored at 1 kHz.
- DSP 2.4X limits: graphic EQ = 15 bands (input, shared), ISO 2/3-octave
  25/40/63/100/160/250/400/630/1000/1600/2500/4000/6300/10000/16000 Hz,
  +-12 dB. Parametric EQ = 1 per output (freq/gain/Q, +-12 dB, Q 0.4-10).

## Recommended EQ (driver-position power-sum total)
15-band graphic EQ (input): +6.7 @25, +6.1 @40, +4.2 @63, +2.9 @100,
-11.6 @160, -8.6 @250, -5.7 @400, -3.3 @630, 0 @1k, +2.8 @1.6k, +2.9 @2.5k,
-4.8 @4k, -8.8 @6.3k, -8.8 @10k, -5.9 @16k.
Key structure: rear speakers own the 160-250 Hz hump (RR 65.6, RL 61.5,
FR 60.7 vs FL 53.7 @160); fronts own the 4-6.3 kHz peak; all share a
1.6 kHz dip. Baseline was noise, excluded from EQ.

## 4 testable options in dsp24x_eq_suggestions.txt
1. Full (boosts to +6.7 dB).
2. Hybrid: graphic + per-output PEQ (rear 160 Hz -6 dB Q1.5; front 5.6 kHz -5 dB Q2.0).
3. All-cut: shift down 6.7 dB (max boost -> 0), output gain +6.7 dB; some bands
   clamp at -12 (residuals finished with rear 160 -6 / front 8k -4 PEQ).
4. Limited-boost (max +3 dB): shift down 3.7 dB, output gain +3.7 dB; only
   160 Hz residual (-3.3) - close with PEQ 160 -3.5 Q1.5.
   Table 4b per-speaker PEQ (on top of Table 4, residuals after global EQ):
   RR 160 -8 Q1.5 | RL 200 -6 Q1.5 | FR 160 -5 Q1.5 | FL 100 +5 Q1.0 (opt).
   Optional: RL 4k +6 Q1.8, FR 16k -4 Q2.0.

## Hybrid #2 verification (Aug 18 2026)
Applied option 2 (PEQ rear 160 Hz -6 dB Q1.5 + front 5600 Hz -5 dB Q2.0 +
its graphic EQ table), re-measured each driver + combined front/rear.
Source: `data/REW-data/2020-ford-ranger-rta-measurements-hybrid.mdat`
(388,169 B). Capture order: FR, FL, RR, RL, FR+FL, RR+RL. Extracted to
`analysis/measurements_hybrid.pkl` (6 measurements).
- Residual EQ range improved: -11.6..+6.7 -> -9.4..+2.1 dB.
  25/160/6300 now on target; most bands within +/-3 dB.
- 40/63 Hz OVERCORRECTED (cabin resonance excited by the bass boost):
  four-speaker power sum residual -8.7/-9.4, full-capture (FR+FL & RR+RL)
  residual -10.8/-8.8. ACTION: set graphic EQ 40 Hz -> -4 dB, 63 Hz -> -5 dB;
  keep 25 Hz +6.7. Re-measure and re-verify.
- 160 Hz: full-capture residual +0.5 vs single-driver power sum -4.5 ->
  rear PEQ is working; no further cut (single-driver sums overestimate the
  rear hump in the real combined signal).
- Consistency: FR+FL capture vs FR/FL power sum within ~+/-3 dB; RR+RL runs
  -6.9 dB low @160 and -4.6 dB @400 vs pair sum.
- Front/rear 25 Hz gap in individual captures (rears ~10-17 dB lower) does
  not appear in the full-capture total (-1.0) - fronts carry sub-bass.

## 40/63 correction verification (Aug 18 2026, iteration 2)
Applied 40 -> -4, 63 -> -5 (per iteration 1 action), re-measured with an
ALL4 capture added. Source: `data/REW-data/2020-ford-ranger-rta-measurements-
hybrid2.mdat` (452,057 B, committed). Capture order: FR, FL, RR, RL, FR+FL,
RR+RL, ALL4. Extracted to `analysis/measurements_hybrid2.pkl` (7 measurements).
- Mids/highs (250-16000 Hz) DONE: within ~+/-3 dB by both four-speaker power
  sum and the ALL4 capture.
- The 40/63 cut OVERSHOT: ALL4 residual +8.4/+7.0 (four-spk +11.9/+8.2) ->
  measured below target. Response at 40-63 Hz moves ~1.7x the EQ change
  (slope -1.7); cabin mode amplifies boosts/cuts nonlinearly.
- 25 Hz swung +1.1 -> +13.3 and 100 Hz +2.9 -> +6.0 with NO EQ change there ->
  25-100 Hz not repeatable between sessions (~10 dB variance). Don't chase a
  single session's bass residuals.
- ACTION: set 40 Hz -> +1, 63 Hz -> +1 (interpolated midpoint of the two
  measured points). Keep 25 Hz +6.7, 100 Hz +2.9. Re-measure; take 2-3 repeat
  full-system captures and accept +/-5 dB tolerance at 25-63 Hz if they bounce.
- Consistency: ALL4 vs power sum within ~+/-3.8 dB (worst: 40 +3.8, 160 -3.5).

## 40/63 -> +1 verification (Aug 19 2026, iteration 3 - CONVERGED)
Applied 40 -> +1, 63 -> +1 (kept 25 +6.7, 100 +2.9). Source: `data/REW-data/
2020-ford-ranger-rta-measurements-hybrid3.mdat`, same 7-capture order
(FR, FL, RR, RL, FR+FL, RR+RL, ALL4). Extracted to
`analysis/measurements_hybrid3.pkl` (7 measurements).
- CONVERGED: every band within ~+/-5 dB of target (most +/-3) by both the
  four-speaker power sum and ALL4 capture; ALL4 vs powsum within +3.5/-3.1
  on all bands. 25-63 Hz region stabilized (no 10 dB cross-session swings).
- ALL4 residual: 25 +2.7, 40 -4.9, 63 -1.9, 100 +3.1, 160 +1.7, 630 +3.9,
  1600/2500 +2.6/+2.8, rest within ~+/-2.4.
- OPTIONAL final trim: 40 Hz is -4.9 below target (ALL4). Mode is steep
  (slope ~-1.7 to -2.7). If desired, set 40 Hz -> +3 and do one confirm run;
  may overshoot, current setting within tolerance. Otherwise done.

## 40 Hz -> +3 verification (Aug 19 2026, iteration 4)
Applied the (incorrect) round-3 trim: 40 Hz +1 -> +3. Source:
`data/REW-data/2020-ford-ranger-rta-measurements-hybrid4.mdat`, same
7-capture order. Extracted to `analysis/measurements_hybrid4.pkl`.
- CORRECTION: negative residual = measured ABOVE target (needs CUT). Round 3's
  -4.9 was hot, not below target; the +3 boost was the wrong direction.
  Round 4: 40 Hz = -6.2 (ALL4) / -3.6 (four-spk), even hotter.
- 40 Hz readings are NOT monotonic with setting: +8.4 @ -4, -4.9 @ +1,
  -6.2 @ +3 -> dominated by run-to-run variance; no clean model fits.
- Everything else converged and stable within ~+/-4 dB (630 +3.8, 2500 +2.6).
- ACTION: set 40 Hz back to +1 (or 0). Take 2-3 repeat ALL4 captures first to
  measure the run-to-run bounce at 40 Hz; if it swings >~5 dB, treat as
  within tolerance and stop iterating.

## B&W 803 D3 target companion (Dec 23 2026)
Added a third target under the same hybrid treatment (same per-output PEQs:
rear 160 Hz -6 dB Q1.5; front 5600 Hz -5 dB Q2.0), anchored at 1 kHz.
- Source: Bowers & Wilkins 803 D3 Estimated In-Room Response from the
  Spinorama vendor measurement set (origin Vendors-Bowers & Wilkins, format
  webplotdigitizer), normalized to 0 dB @ 1 kHz. Data/service: Spinorama /
  Pierre Aubert; CC BY-NC-SA 4.0 (attribution required, non-commercial).
  Measurement-derived approximation, not an official B&W target.
- Digitized band values (dB rel. 1 kHz): 25 -0.6, 40 -0.6 (both held from
  the ~40.5 Hz graph edge), 63 +2.1, 100 +3.1, 160 +2.9, 250 +2.2,
  400 +0.6, 630 +0.9, 1000 0, 1600 +1.3, 2500 -1.2, 4000 +0.2,
  6300 +0.8, 10000 +2.1, 16000 -0.5.
- Hybrid graphic (dB): 25 -2.9, 40 -3.5, 63 -2.3, 100 +1.7, 160 -2.6,
  250 -1.8, 400 -2.4, 630 -1.1, 1000 0, 1600 +3.3, 2500 +0.8, 4000 -0.9,
  6300 -0.9, 10000 +1.9, 16000 +1.8. Range -3.5..+3.3 dB, no clamping.
- Derivation mirrors flat: B&W hybrid = Harman hybrid - Harman target + B&W
  target. See `dsp24x_eq_suggestions_bw803d3.txt` and dense curve file
  `data/REW-data/BowersWilkins_803D3_REW.txt`.
- 25/40 Hz target bands are approximate (below graph edge); 25-63 Hz remains
  +/-5 dB tolerance due to cabin variance.

## B&W hybrid initial verification (Dec 23 2026)
Non-trimmed B&W hybrid graphic EQ loaded in a new DSP memory slot; 2 full-system
RTA captures at listening position in
`data/REW-data/2020-ford-ranger-rta-measurements-bw_hybrid-nov 4trims.mdat`
(1:59:15 PM / 2:00:10 PM, 55 s apart). Captures are highly repeatable (band
differences mostly <0.5 dB, max 1.6 dB @630 Hz).
- Mean residual vs B&W target (anchored 1 kHz; negative = measured hot):
  25 -1.9, 40 -2.8, 63 -1.9, 100 -6.0, 160 +6.8, 250 -6.0, 400 -2.3,
  630 -1.1, 1000 0, 1600 +0.9, 2500 -0.1, 4000 -4.4, 6300 +8.0,
  10000 +5.3, 16000 +2.5.
- Bass 25-63 Hz is close (within ~+/-3 dB; 25/40 targets approximate).
- Mids/highs are not: peaks around 100/250/4k, deep dips at 160/6.3k/10k,
  with comb-like 1/6-octave peaks/notches (e.g. ~88 Hz +10 dB, ~177 Hz -6 dB).
  Theoretical B&W hybrid from the Aug 16 baseline should stay within ~+/-4.5 dB,
  so +/-8 dB swings are not explained by the target change or bass variance.
- ACTION (updated after user verification): user confirmed the new memory slot
  kept the per-output PEQs (rear 160 -6 Q1.5; front 5600 -5 Q2.0), delays,
  phase, routing, etc. User also confirmed both captures used the moving-mic
  method. Treat residuals as real.
- NEXT ITERATION candidate: adjust only bands outside +/-3 dB mids/highs
  tolerance; leave 25-63 Hz unchanged (bass tolerance/approx targets) and
  leave 400/630/1600/2500/16000 unchanged (within +/-3 dB).
  Current + residual at the six out-of-tolerance bands:
  100 +1.7 -> -4.3, 160 -2.6 -> +4.2, 250 -1.8 -> -7.8,
  4000 -0.9 -> -5.3, 6300 -0.9 -> +7.1, 10000 +1.9 -> +7.2.
  New graphic: 25 -2.9, 40 -3.5, 63 -2.3, 100 -4.3, 160 +4.2, 250 -7.8,
  400 -2.4, 630 -1.1, 1k 0, 1.6k +3.3, 2.5k +0.8, 4k -5.3, 6.3k +7.1,
  10k +7.2, 16k +1.8. Range -7.8..+7.2 dB (fits +/-12); boosts at
  160/6.3k/10k are large — watch headroom/limiter and re-measure 2-3 ALL4
  moving-mic captures before further changes.

## B&W hybrid V2 verification (Dec 23 2026)
Source: `data/REW-data/2020-ford-ranger-rta-measurements-bw_hybrid-v2.mdat`
(3 captures: #0 = V1 recheck at 4:11:47 PM; #1/#2 = V2 set at 4:19:01/4:19:36
PM, moving-mic full-system at listening position). V1 recheck agrees with
earlier V1 residuals within ~1 dB mostly (max 2.2 dB @630 Hz). V2 repeats agree
within <=0.9 dB (max @4 kHz).
- V2 mean residual vs B&W target (anchored 1 kHz; negative = measured hot):
  25 -0.1, 40 -1.0, 63 +1.8, 100 -1.7, 160 +9.1, 250 -1.5, 400 +1.0,
  630 +1.5, 1000 0, 1600 +0.3, 2500 +0.2, 4000 -4.7, 6300 +1.4,
  10000 -1.7, 16000 +1.4.
- 13/15 bands now within +/-3 dB; V2 fixed 100/250/6.3k/10k. Remaining:
  160 Hz still low (+9.1), 4 kHz still hot (-4.7). Graphic 160 boost in V2
  was canceled by adjacent 100/250 cuts; 6.3k boost spilled into 4k.
- NEXT (V3 candidate): keep V2 graphic except 4000 -5.3 -> -10.0 and
  6300 +7.1 -> +8.5. Add unused input PEQ at 160 Hz +9 dB Q3.0 (expects to
  fill 140-198 Hz dip with ~1 dB spill at 100/250; they stay within +/-3).
  New graphic: 25 -2.9, 40 -3.5, 63 -2.3, 100 -4.3, 160 +4.2, 250 -7.8,
  400 -2.4, 630 -1.1, 1k 0, 1.6k +3.3, 2.5k +0.8, 4k -10.0, 6.3k +8.5,
  10k +7.2, 16k +1.8. Output PEQs unchanged (rear 160 -6 Q1.5; front 5600
  -5 Q2.0). Graphic range -10.0..+8.5; input PEQ +9 within limits. Watch
  input clipping/limiter; re-measure 2-3 moving-mic ALL4 captures.

## Distortion report — B&W tune (Dec 24 2026)
User reports high-pitched distortion with the B&W tune; switching back to the
Harman curve tune eliminates it. User confirmed the loaded B&W slot is V3
(input PEQ 160 Hz +9 dB Q3.0 active).
- Likely causes: (a) if V3 loaded, input PEQ 160 Hz +9 dB Q3.0 stacks with
  graphic 160 +4.2 — that is +18.7 dB at 160 Hz relative to Harman's -5.5,
  risking input/midbass clipping; (b) V2/V3 treble boosts 6.3 kHz +8.5
  (+12.5 dB vs Harman -4), 10 kHz +7.2 (+11.2 dB vs Harman -4), 16 kHz +1.8;
  rear outputs don't get the front 5600 PEQ, so they see the full boost;
  (c) general headroom/clipping (check input/output saturation LEDs).
- ACTION: HOLD B&W v3/high treble boosts at loud volume; do isolation tests at
  moderate level: turn input PEQ off if V3; restore Harman treble (1.6k +2,
  2.5k +2, 4k -4, 6.3k -4, 10k -4, 16k -3) to see if distortion stops; lower
  source/master 6-8 dB to test headroom. Do not keep running +7/+8.5 dB treble
  boosts — tweeter/amp damage possible. A safer B&W variant may need Harman
  treble rolloff or much smaller presence boosts with 6+ dB headroom.
- CONFIRMED noise floor (Dec 24 2026): DSP output gains were used for test 3.
  Harman-slot baseline gains are +0 dB front / -2 dB rear (rear amps also set
  lower; rears used for reflection with delay). Setting B&W v3 treble to
  Harman levels (6300 -4, 10000 -4, 16000 -3) made noise all but gone, on par
  with Harman. Test conditions: source paused, engine off, blower off. Noise
  heard in all speakers, less in front woofers (tweeters/full-range reproduce
  HF). Amp gain ~50% front, ~33% rear. Front speaker output 11 V AC at volume
  17 (normal listening 10-12). Conclusion: fixed electronic noise floor
  (source/DSP/amp) amplified ~12 dB more by B&W HF boosts than Harman HF cuts.
  Need signal chain to optimize gain staging/noise; cap B&W HF boosts and
  accept some 6.3-10 kHz target residual or reduce upstream noise first.
- TEST RESULTS (Dec 24 2026): noise does NOT change with the volume dial.
  Test 1 (input PEQ 160 Hz +9 off): no change. Test 2 (6300 +2.0, 10000 +2.0,
  16000 0): lower noise floor, not gone. Test 3 (front/rear lowered to -9/-11
  dB): lower, still present. This is NOT signal clipping/limiter: it behaves
  like a volume-independent high-frequency noise floor amplified by the
  6.3/10 kHz boosts (+12.5/+11.2 dB vs Harman). Reassess as noise-floor issue,
  not transient distortion. Need source/ground isolation (source muted/off,
  engine off vs on, RPM-synchronous whine? DSP-only with RCA unplugged) and a
  test with treble at Harman values while keeping B&W mids/bass. Input PEQ 160
  is ruled out as the distortion cause; keep it off for now (headroom).

## Noise localized to DSP itself (Dec 24 2026)
User set DSP back to B&W v3 to hear noise clearly and tested:
- Unplugging DSP RCA inputs did NOT affect the noise (rules out head unit,
  DS18 MTLOC4, BX-LOC4, and RCA pickup as sources).
- Turning DSP outputs OFF removed the noise (rules out amp self-noise; amp
  stays powered but receives no signal).
- Conclusion: the noise floor is generated inside the PRV DSP 2.4X
  (input/ADC/digital processing before the output mute) and is amplified by
  the B&W +8.5/+7.2 dB HF boosts relative to Harman's -4 dB cuts. It is not
  clipping, not the input PEQ, not the bass processor, and not upstream noise.
- Practical implication: cannot fix by bypassing LOC/bass processor or gain
  staging upstream. Avoid large HF boosts; either cap B&W treble near
  Harman/neutral, check DSP power/ground/shield quality, or use a lower-noise
  DSP. Test ladder: start at Harman treble (-4/-4/-3) for noise parity, then
  raise 6300/10000/16000 in ~1 dB steps until noise becomes audible. Keep
  input PEQ OFF for now. A specific unit defect is still possible if noise is
  unusually loud even with flat/Harman treble; compare with another DSP/bench
  supply if convenient.

## Signal-chain review and noise action plan (Dec 24 2026)
Reviewed `signal-chain.md`:
- Factory 8" head unit -> DS18 MTLOC4 (2.5 V out at HU vol 17, 1 kHz sine)
  -> Soundstream BX-LOC4 bass processor/line driver -> PRV DSP2.4X (master
  100%, out +0 dB FR / -2 dB RR, no limiter, rear HPF unspecified) ->
  Soundstream PN4.3500DX (front gain ~50-55%, 10.5-11 V at front speakers at
  vol 17; rear gain ~33%) -> Pioneer TS-Z65CH front, TS-A1681F rear.
- Power/ground uses a 4-GA battery/chassis feed to a distribution block with
  0.01 ohm to battery ground, 8-GA to amp, 16-GA fused feeds to HU/LOC, bass
  processor, DSP; star ground is good.
- Concerns: two active line-converter/processor stages in series. BX-LOC4 is
  a digital bass restoration processor + line driver (up to 9 V out), kept
  for bass restoration/future subwoofer. BX-LOC4 may be redundant for the
  current 4-speaker system and its active stage a noise suspect, though user
  verified bass restoration affects only the sub output — the DSP is fed by
  the front full-range output, so bass restoration is NOT in the noise path.
  MTLOC4 has per-channel gain, clip LED, input load (20/60/20k) and ground
  isolation (ISO/GND) switch; check those too.
- Voltage measurements at HU vol 17, 1 kHz 0 dB sine (Dec 24 2026; updated
  signal-chain.md): MTLOC4 out 2.66 Vpp (0.94 V RMS), BX-LOC4 out 2.0 Vpp
  (0.71 V RMS), DSP front out 1.4 Vpp (0.495 V RMS, gain 0 dB), rear out
  1.12 Vpp (0.396 V RMS, -2 dB), amp front out 26.6 Vpp (9.4 V RMS), rear out
  11.6 Vpp (4.1 V RMS). DSP max I/O is 5.6 Vpp so input has ~9 dB headroom;
  no clipping. Front amp voltage gain ~19x (25.6 dB; ~22 W into 4 ohm, far
  below 170 W rating) and rear ~10.4x (20.3 dB). Rear HPF 276 Hz LR24.
  Correction: earlier "2.5 V" was peak-to-peak, not RMS; no DSP input
  overload. Since treble EQ changes the noise (while amp noise would be
  post-EQ and unaffected), the noise enters before/at the DSP EQ: HU/LOC/
  BX-LOC4/DSP input stage. Bypass BX-LOC4 and unplug DSP RCAs to localize.
- Diagnostic order: (1) measure 1 kHz sine levels at MTLOC4 out, BX-LOC4
  full-range out, DSP in/out at max/normal volume with processing off and
  keep DSP input <= ~2 V RMS, no saturation LED; (2) temporarily bypass
  BX-LOC4 (MTLOC4 -> DSP) and listen for noise; (3) unplug DSP RCA inputs to
  separate source/LOC noise from DSP/amp; (4) test amp vs DSP gain staging;
  (5) only then use a capped-HF B&W variant (Harman-level treble removed the
  noise; raise HF boosts only as far as noise allows).

## Noise resolved by gain staging; B&W v3 usable (Dec 24 2026)
At HU vol 17, BX-LOC4 output raised to 3.72 Vpp (DSP input); DSP outputs
3.12 Vpp front (ch1/2) and 2.56 Vpp rear (ch3/4). DSP outputs clean up to vol
20 at 5.28/4.28 Vpp (5.6 Vpp max; ~0.5 dB headroom at vol 20). Amp gain
reduced: front ~30 Vpp at vol 17, rear slightly less. Running full B&W v3
tune, noise is gone except barely audible low hiss (source paused, engine and
blower off). Keep volume <=20 unless rechecking; 1 kHz test doesn't exercise
v3 +9 dB input PEQ 160 Hz + graphic boosts, so verify saturation with
bass-heavy music/limiter. User confirmed the loaded v3 tune includes the input PEQ
160 Hz +9 dB Q3.0. NEXT: capture 2-3 moving-mic ALL4 RTA measurements of v3
to verify 160/4k residual fix and finalize B&W curve.

## DSP input headroom / SNR improvement plan (Dec 24 2026)
DSP internal noise is fixed relative to RCA input (unplugging RCAs did not
change it), so raising clean upstream signal into the DSP and reducing amp
gain afterward improves SNR relative to DSP noise. Current DSP input 2.0 Vpp
(0.71 V RMS) at HU vol 17; DSP max 5.6 Vpp (2.0 V RMS). Target 4.0 Vpp
(1.41 V RMS) at vol 17 with 0 dB 1 kHz sine (+6 dB), leaving ~2.9 dB headroom
and checking DSP input saturation / LOC+LOC clip LEDs. DSP output doubles
(front 1.4->~2.8 Vpp, rear 1.12->~2.2 Vpp) still under 5.6 Vpp; lower amp
gains to restore original 26.6 Vpp front / 11.6 Vpp rear at vol 17. Expected
~6 dB less DSP noise at same music level; still requires capped B&W treble.

## Verification: B&W v3 measured (file named v4) (Dec 24 2026)
Source: `data/REW-data/2020-ford-ranger-rta-measurements-bw_hybrid-v4.mdat`
(file named v4 but user confirms it is the v3 tune with input PEQ 160 +9 dB).
3 moving-mic captures 4:07:39, 4:08:12, 4:08:49 PM (33-37 s apart); repeat
differences <=1.4 dB at the 15 bands. Extracted to
`analysis/measurements_bw_v4.pkl`.

Mean residual vs B&W target (anchored 1 kHz; positive = measured BELOW target
/ needs boost, negative = measured hot):
25 +5.2, 40 +6.2, 63 +8.4, 100 -1.0, 160 +1.3, 250 -2.1, 400 +2.7,
630 +2.3, 1000 0.0, 1600 +2.4, 2500 +5.3, 4000 +1.1, 6300 +5.3,
10000 +0.5, 16000 +4.3.

Findings:
- V3 fixes worked: 160 Hz residual +9.1 -> +1.3; 4000 Hz residual -4.7 ->
  +1.1 (both inside +/-3). Input PEQ 160 +9 active and effective.
- Remaining out-of-tolerance (mids/highs +/-3): 2500 +5.3, 6300 +5.3,
  16000 +4.3. Bass tolerance +/-5: 25 +5.2 borderline, 40 +6.2, 63 +8.4.
- MEASUREMENT CAVEAT: v4 was captured at head-unit volume 15 vs 17 for v2,
  which explains the ~6 dB lower overall 1 kHz SPL (~63.5 vs ~69.6 dB) if
  head-unit gain is ~3 dB/step. Relative response at UNCHANGED bands still
  dropped 5-7 dB in 25-63 Hz, ~5 dB at 2500, ~3 dB at 16000, while 160/4000
  moved as expected; check Ford loudness/speed-comp EQ and amp bass boost
  @45Hz, plus mic path/session bass variance, before retuning bass.
  6300 worsened -3.9 dB despite +1.4 boost, likely spill from the 4000 cut
  (-4.7). Bass discrepancy may be mic-path/session variance (historically
  ~10 dB in 25-63 Hz), different measurement volume/head-unit loudness, or
  amp bass-boost/crossover change. Verify capture conditions or repeat a
  session before retuning bass; tentative next highs: raise 2500 and 16000,
  and manage 4000/6300 overlap (6300 max +12 clamps ~+3.5 of +5.3 residual).

## Cross-check: Harman vs B&W WIP at volume 17 (Dec 26 2026)
Source: `data/REW-data/2020-ford-ranger-rta-measurements-harmon-vs-803d3.mdat`
(4 captures, user says all at volume 17, full-spectrum pink noise; settings
noted by user in `../../20261226-notes.md`). Extracted to
`/tmp/opencode/measurements_harmon_vs_803d3.pkl` (not committed):
- #0 12:04:21 PM and #1 12:05:34 PM: Harman profile.
- #2 12:30:25 PM and #3 12:31:04 PM: B&W WIP (V3) profile.
Notes settings: Harman input PEQ off, output PEQs 5600 -5 Q2.0 (front) and
160 -6 Q1.5 (rear), gains 0/0/-8/-8 dB, graphic 25 +6.7, 40 +1.1, 63 +1.0,
100 +2.9, 160 -5.5, 250 -4.0, 400 -3.0, 630 -2.5, 1k 0, 1.6k +2.0, 2.5k
+1.8, 4k -2.0, 6.3k -4.0, 10k -4.0, 16k -3.0. B&W input PEQ 160 +9.0 Q3.0,
same output PEQs, gains 0/0/-11/-11 dB, graphic 25 -2.9, 40 -3.5, 63 -2.3,
100 -4.3, 160 +4.2, 250 -7.8, 400 -2.4, 630 -1.1, 1k 0, 1.6k +3.3, 2.5k
+0.8, 4k -10.0, 6.3k +8.5, 10k +7.2, 16k +1.8.

Repeatability within each pair is fair (Harman max 3.2 dB at 63 Hz; B&W max
3.1 dB at 2500 Hz), but the two profiles also differ by 3 dB in rear output
gain (-8 vs -11 dB), so the comparison is not purely EQ.

B&W mean residual vs B&W target (anchored 1 kHz; + = below target / needs
boost, - = measured hot):
25 +1.0, 40 +2.3, 63 +4.0, 100 -4.9, 160 -0.5, 250 -5.3, 400 -1.0,
630 +0.1, 1k 0, 1.6k +0.8, 2.5k +2.6, 4k -3.1, 6.3k +1.2, 10k -3.2,
16k +0.6.
- Bass is now inside the +/-5 tolerance at volume 17 (25/40/63 all inside;
  63 +4.0 is close to the edge) instead of the low volume-15 readings.
- 160 Hz (-0.5), 2500 (+2.6), 6300 (+1.2), 16000 (+0.6) are good.
- Out of tolerance in this capture: 100 (-4.9), 250 (-5.3), 4000 (-3.1),
  10000 (-3.2).
- Compared with Dec 23 B&W v2 at the same volume 17, unchanged bands moved
  by ~3-4 dB at 100/250 and ~2.4 dB at 2500 (room-mode/mic-path or protocol
  differences), while 160 improved by ~9.6 dB with the input PEQ.

Harman mean residual vs Harman target (same sign convention):
25 -4.8, 40 -4.2, 63 -2.6, 100 -8.7, 160 +6.3, 250 -4.1, 400 +1.2,
630 +0.6, 1k 0, 1.6k +1.0, 2.5k +4.4, 4k +1.5, 6.3k +12.9, 10k +10.2,
16k +6.3.
- This is far from the historically measured Harman hybrid response
  (e.g. hybrid3/4 ALL4 was near target at 6.3-10 kHz), and it shows a
  strong 100 Hz peak and 160 Hz dip. The profile-to-profile deltas are
  broadly consistent with the very broad graphic filters (and bass mode
  nonlinearity), but the absolute responses look like a different
  measurement condition/position from the Dec 23-24 moving-mic sessions.

PROTOCOL CONFIRMED (user, Dec 26): all 4 captures used the moving-mic method
around the driver's head position. So the Dec 26 B&W residuals are valid for
the current chain.

LOC NOTE (corrected by user, Dec 26): the DS18 MTLOC4 has not changed since
installed and was used for ALL December 2026 measurements (Dec 23, Dec 24,
Dec 26 captures). Earlier captures (e.g. Aug 19 Harman hybrid) used a cheaper
4-channel LOC (Amazon ASIN B0GX9RGTF1) that may have rolled off bass/treble.
So Dec 23/24/26 are same-LOC and cross-session B&W differences are session/
mic/EQ-overlap, not LOC. Only Aug comparisons cross a LOC change (plus Dec 24
gain-staging changes), so the Aug Harman slot cannot be used as current-chain
baseline; a Harman companion would need retuning with the DS18 chain. Keep
DS18 settings fixed (input impedance 20/60/20k, 2ch/4ch input, level,
isolation, clip LED).

Because old captures used a different LOC, size the V4 cut from the Dec 26
current-chain B&W residuals only (not the old sessions):
- Dec 26 B&W out of tolerance: 100 -4.9, 250 -5.3, 4000 -3.1, 10000 -3.2.
- 25-63 inside +/-5, 160 -0.5, 2500 +2.6, 6300 +1.2, 16000 +0.6.

V4 candidate (applied and measured Dec 26 1:28 PM): keep input PEQ 160 +9 Q3.0,
output PEQs and rear gain unchanged; adjust only out-of-tolerance bands:
  100  -4.3 -> -9.2   (cut 4.9; full correction)
  250  -7.8 -> -12.0  (cut 4.2, -12 limit; ~1 dB residual remains)
  4000 -10.0 -> -12.0 (cut 2.0, -12 limit; ~1 dB residual remains)
  10000 +7.2 -> +4.0  (cut 3.2; full correction)
  6300 +8.5 -> +9.5   (optional +1 to offset spill from 4k/10k cuts)
Leave 25-63, 160, 400, 630, 1600, 2500, 16000 unchanged. Because noise floor
still improves with less HF boost, the 10k reduction is also favorable; watch
headroom (only ~0.5 dB DSP output headroom at vol 20 on 1 kHz test) and keep
vol <=20. Re-measure 2-3 moving-mic captures after applying; if 100/250 move
back due room variance, trim them slightly.

## Verification: B&W V4 measured (Dec 26 2026, 3 moving-mic captures)
Source: `data/REW-data/2020-ford-ranger-rta-measurements-803d3v4.mdat`
(3 captures 1:28:18, 1:29:03, 1:29:36 PM; repeatability excellent, max pair
difference 1.19 dB at the 15 bands; 1 kHz ~63.5-64.1 dB SPL). Extracted to
`/tmp/opencode/measurements_803d3v4.pkl`. Measured with DS18 MTLOC4 (same as
all December captures). Notes file still showed V3 values; V4 was inferred
as applied: 100 -9.2, 250 -12.0, 4000 -12.0, 10000 +4.0, 6300 +9.5 (optional
+1 included), input PEQ 160 +9 Q3.0 unchanged.

V4 mean residual vs B&W target (anchored 1 kHz; + = measured below target /
needs boost, - = measured hot):
25 +3.7, 40 +4.4, 63 +8.2, 100 +1.2, 160 +4.8, 250 +0.7, 400 +2.8,
630 +3.3, 1000 0.0, 1600 +2.1, 2500 +3.4, 4000 -0.2, 6300 +3.6,
10000 +0.4, 16000 +2.2.

- V4 fixes worked: 100 -4.9 -> +1.2; 250 -5.3 -> +0.7; 4000 -3.1 -> -0.2;
  10000 -3.2 -> +0.4 (all inside tolerance now).
- BUT cutting 100/250 by 4-5 dB pulled down their neighbors via the very
  broad graphic filters (same spill seen in Dec 23 v1->v2): 63 +4.0 -> +8.2
  (out of bass +/-5), 160 -0.5 -> +4.8 (out), 400 -1.0 -> +2.8, 630 +0.1 ->
  +3.3 (just out). 6300 +1.2 -> +3.6 despite +1 boost because 4k/10k cuts
  spilled into it; 2500 +2.6 -> +3.4; 16000 +0.6 -> +2.2.
- Current out of tolerance: 63 +8.2, 160 +4.8, 630 +3.3, 2500 +3.4,
  6300 +3.6.

V5 candidate (designed using broad-overlap model fitted to Dec23 v1->v2 and
Dec26 v3->v4 data; filters behave ~Q0.7-0.8 wide, so re-measure):
- Input PEQ 160: +9.0 -> +12.0 dB (max) Q3.0: +3 dB narrow at 160, minimal
  neighbor spill.
- Graphic 63: -2.3 -> +2.7 (+5.0). This lifts 63 into tolerance and spills
  ~+3 dB into 160, helping 160; also lifts 40/100/25.
- Graphic 2500: +0.8 -> +1.8 (+1.0).
- Graphic 6300: +9.5 -> +11.0 (+1.5; leave 1 dB below +12 for noise/headroom).
- Leave 100 -9.2, 250 -12.0, 4000 -12.0, 10000 +4.0, 400 -2.4, 630 -1.1,
  1600 +3.3, 16000 +1.8, bass 25/40 unchanged.
Predicted residuals (model): all inside +/-3 mids/highs and +/-5 bass; 630
remains ~+3.2 (do not chase 0.2 dB with a band next to the 1 kHz anchor),
2500 ~+2.2, 6300 ~+2.2, 160 within ~+1.3, 63 ~+3.2, 100 ~-1.4. Watch DSP
headroom with +12 input PEQ 160 and +5 graphic 63 boost (check saturation/
limiter with bass-heavy music, vol <=20); slightly more 6300 hiss possible.

## Verification: B&W V5 measured (Dec 26 2026, 3 moving-mic captures)
Source: `data/REW-data/2020-ford-ranger-rta-measurements-803d3v5.mdat`
(2:00:29, 2:01:02, 2:01:39 PM; repeatability max 1.28 dB at 1600 Hz; 1 kHz
~61.6-62.2 dB SPL). Extracted to `/tmp/opencode/measurements_803d3v5.pkl`.
V5 was applied cumulatively on V4 (not a reset to V3): input PEQ 160 +12
Q3.0, graphic 63 +2.7, 2500 +1.8, 6300 +11.0, with V4 values otherwise
(100 -9.2, 250 -12.0, 4000 -12.0, 10000 +4.0, etc.).

V5 mean residual vs B&W target (anchored 1 kHz; + = below target/needs boost,
- = measured hot):
  band  residual   |  band  residual
   25    -2.6      |  1600    -0.6
   40    -2.9      |  2500    +1.0
   63    +0.3      |  4000    -3.5
  100    -4.3      |  6300    +0.2
  160    -0.6      | 10000    -2.3
  250    -2.0      | 16000    +0.2
  400    +0.1      |
  630    +0.9      |
 1000     0.0      |

Residual changes V4 -> V5: 25 -6.3, 40 -7.3, 63 -8.0, 100 -5.5, 160 -5.3,
250 -2.7, 400 -2.7, 630 -2.4, 1k 0, 1600 -2.7, 2500 -2.4, 4000 -3.4,
6300 -3.4, 10000 -2.6, 16000 -2.0.

- V5 fixed the previous V4 spill: 63 +8.2 -> +0.3, 160 +4.8 -> -0.6,
  400 +2.8 -> +0.1, 630 +3.3 -> +0.9, 2500 +3.4 -> +1.0, 6300 +3.6 -> +0.2,
  16000 +2.2 -> +0.2.
- The measured shifts match the expected cumulative V5 boosts plus a broad
  ~2.3 dB session/1 kHz offset (almost all bands moved hotter relative to
  1 kHz) and larger-than-modeled bass spill at 25/40. Bass 25/40 are now hot
  (-2.6/-2.9) but still inside +/-5.
- Outstanding out-of-tolerance bands: 100 -4.3 and 4000 -3.5 only.
  100 shifted hot because the +5 dB 63 Hz boost spills into 100; 4000 is
  already at the -12 dB graphic limit and shifted hot from 2500/6300 boost
  spill (+6300 boost also pulls 4 kHz up through broad filter overlap).

V6 candidate (minimal trim from V5; keep input PEQ 160 +12 Q3.0, output PEQs
and gains unchanged):
  100 graphic:  -9.2 -> -11.5  (extra cut 2.3; can go to -12.0 max if needed)
  6300 graphic: +11.0 -> +9.0  (extra cut 2.0; lowers 4000 spill and HF noise)
Leave 63 +2.7, 160 input PEQ +12, 250 -12.0, 4000 -12.0, 10000 +4.0,
2500 +1.8, 25 -2.9, 40 -3.5, 400 -2.4, 630 -1.1, 1600 +3.3, 16000 +1.8,
and all other bands unchanged.

Predicted V6 residuals (Q~0.7 broad-overlap model): 25 -2.4, 40 -2.2,
63 +2.1, 100 -1.6, 160 +1.2, 250 -1.3, 400 +0.3, 630 +0.9, 1k 0, 1600 -0.5,
2500 +1.4, 4000 -2.3, 6300 +2.1, 10000 -1.3, 16000 +0.3 -- all inside
tolerance. 4000 cannot be cut directly (already at -12 graphic limit, and
the output PEQ 5600 -5 Q2.0 must remain target-independent); trimming 6300
is the clean path. If 4000 is still hot on remeasure, also trim 2500 +1.8 ->
+0.8 (-1.0 dB). Re-measure 2-3 moving-mic captures at volume 17 after V6;
watch DSP headroom/limiter with input PEQ +12 and 63 boost (vol <=20) and
confirm noise does not rise with the 100 cut / 6300 reduction (latter should
slightly lower HF hiss).

## Verification: B&W V6 measured (Dec 26 2026, 4 captures / 3 unique)
Source: `data/REW-data/2020-ford-ranger-rta-measurements-803d3v6.mdat`
(4:35:44-4:37:12 PM). Captures #2 and #3 are byte-identical duplicates;
3 unique captures remain, with max pair difference 1.86 dB at 630 Hz.
Extracted to `/tmp/opencode/measurements_803d3v6.pkl`. V6 was applied as
specified: graphic 100 -9.2 -> -11.5 (cut 2.3) and 6300 +11.0 -> +9.0
(cut 2.0), with input PEQ 160 +12 Q3.0 and all other V5 settings unchanged.
Absolute-response check supports this: vs V5, 100 Hz dropped 2.4 dB and
6300 Hz dropped 2.5 dB, matching the intended cuts; most other bands changed
by ~1-2 dB or less except a large narrow 1 kHz-region feature.

### Important measurement artifact at 1 kHz (V6)
V6 captures show a consistent narrow ~+6 dB peak near 1.09-1.11 kHz. In V5
the 1 kHz region had instead a dip near 1.05 kHz and a peak near 1.25 kHz.
The exact 1 kHz band average is +3.2 dB above the smooth interpolation of
the 800 Hz and 1250 Hz shoulders (V4 bias +1.0 dB, V5 bias -1.0 dB), so the
exact-1 kHz anchor is biased high for V6 and shifts ALL other residuals
positive by ~3 dB. This is a spatial/moving-mic comb or head/seat reflection
artifact, not an EQ change (V6 only touched 100 and 6300 Hz).

Raw V6 mean residual anchored at exact 1 kHz (band-averaged, + = below target,
- = measured hot):
  band  residual   |  band  residual
   25    +1.8      |  1600    +3.1
   40    +0.4      |  2500    +3.6
   63    +4.1      |  4000    +2.2
  100    +2.2      |  6300    +5.5
  160    +2.2      | 10000    +2.2
  250    +3.0      | 16000    +3.6
  400    +5.3      |
  630    +3.9      |
 1000     0.0      |
At face value this shows 7 bands out of tolerance, but it is dominated by the
1 kHz anchor peak. Do NOT apply broad cuts/boosts to chase this capture.

Robust residual using a smooth 1 kHz anchor interpolated between the 800 and
1250 Hz shoulders (removes the narrow 1 kHz-region comb bias; all bands
except the artifact at 1 k are within tolerance):
  band  residual   |  band  residual
   25    -1.4      |  1600    -0.0
   40    -2.7      |  2500    +0.5
   63    +0.9      |  4000    -1.0
  100    -1.0      |  6300    +2.3
  160    -0.9      | 10000    -1.0
  250    -0.1      | 16000    +0.4
  400    +2.1      |
  630    +0.8      |

(Robust residuals recomputed relative to the smooth anchor; the 1 kHz band
itself is the artifact peak and excluded from the tolerance list.)

Conclusion: V6 fixed the V5 outliers (100 -4.3 -> about -1.0 robust;
4000 -3.5 -> -1.0 robust) and all 14 non-artifact bands are inside tolerance.
6300 is the closest to the edge at +2.3 dB (inside +/-3). Do not add more EQ
until a clean re-measurement confirms it. Optional only after confirmation:
nudge 6300 +9.0 -> +9.5 (+0.5 dB) if repeated captures still show ~+2.3 or
higher; otherwise leave V6 as final.

### Measurement protocol recommendation
- Take 3-5 independent moving-mic captures and average them, varying the
  microphone path across a larger volume around the driver's head (front/back,
  left/right, up/down); avoid repeating the same narrow trajectory.
- Watch for narrow ~1 kHz comb peaks/dips; compare exact-1 kHz normalized
  residuals against a smooth 800-1250 Hz shoulder anchor and treat only
  broad, repeatable deviations as EQ targets.
- Consider 1/3-octave RTA smoothing / band averaging for tuning decisions;
  keep volume 17, same pink noise, same mic orientation and seat/headrest
  position so sessions remain comparable.

## Comparison: last Harman measurement vs Dec 26 Harman capture (Dec 26 2026)
Capture identification:
- Today's Harman-profile captures matching the Harman block in
  `20261226-notes.md` (input PEQ off; graphic 25 +6.7, 40 +1.1, 63 +1.0,
  100 +2.9, 160 -5.5, 250 -4.0, 400 -3.0, 630 -2.5, 1k 0, 1.6k +2.0,
  2.5k +1.8, 4k -2.0, 6.3k -4.0, 10k -4.0, 16k -3.0; output PEQs
  5600 -5 Q2.0 front / 160 -6 Q1.5 rear; gains 0/0/-8/-8 dB):
  `data/REW-data/2020-ford-ranger-rta-measurements-harmon-vs-803d3.mdat`
  #0 (12:04:21 PM) and #1 (12:05:34 PM). They repeat well (1/6-oct band
  spreads max 1.17 dB at 1 kHz; interp max 2.35 dB at 1 kHz).
- #2/#3 in the same file (12:30:25/12:31:04 PM) measure the notated 803 D3
  v3 settings, not Harman. `2020-ford-ranger-rta-measurements-803d3v4/v5/v6.mdat`
  are later B&W iterations and are not the notated settings or Harman.
- Last prior Harman measurement: `2020-ford-ranger-rta-measurements-hybrid4.mdat`
  #6 ALL4 (Aug 19 2026 7:28:07 PM). Historical chain used the old cheap LOC
  and pre-Dec-24 gain staging; its 40 Hz graphic was +3 (today +1.1; matches
  the measured ~2 dB 40 Hz shift), other notes values within ~0.5 dB.
  Hybrid3 ALL4 (Aug 19, 40 Hz +1) agrees with hybrid4 within ~1 dB at most
  bands, so the Aug shape was repeatable on that chain.

Residual vs the Harman target (interp bands anchored at 1 kHz; + = measured
below target/needs boost, - = measured hot):
  band | hybrid4 ALL4 | today Harman | shape change today-old (dB)
   25  |    +1.8      |    -4.8      |  +6.6
   40  |    -6.2      |    -4.2      |  -2.1
   63  |    -2.5      |    -2.6      |  +0.1
  100  |    +1.9      |    -8.7      | +10.6
  160  |    +1.2      |    +6.3      |  -5.1
  250  |    +0.8      |    -4.1      |  +4.9
  400  |    +1.7      |    +1.2      |  +0.5
  630  |    +3.8      |    +0.6      |  +3.2
 1000  |     0.0      |     0.0      |   0.0
 1600  |    +2.0      |    +1.0      |  +1.0
 2500  |    +2.6      |    +4.4      |  -1.8
 4000  |    -1.1      |    +1.5      |  -2.6
 6300  |    +0.8      |   +12.9      | -12.1
 10000 |    -1.7      |   +10.2      | -11.9
 16000 |    -2.1      |    +6.3      |  -8.4

- Old (hybrid4) was essentially converged: only 40 Hz -6.2 hot (known
  variance band) and 630 +3.8 slightly hot; everything else within ~+/-3.
- Today's Harman capture is far off target: out of tolerance at 100 (-8.7),
  160 (+6.3), 250 (-4.1), 2500 (+4.4), 6300 (+12.9), 10000 (+10.2),
  16000 (+6.3); 25-63 Hz are inside +/-5.
- Dominant shape changes vs Aug: 6300/10000/16000 are down 12.1/11.9/8.4 dB
  relative to 1 kHz, 100 is up 10.6 dB, 160 down 5.1, 250 up 4.9, 25 up 6.6.
  These dwarf the 40 Hz setting difference and gain/rear-balance changes.
  Today's 12:04/12:05 Harman pair is repeatable, so this is not random noise;
  it is a chain/session/profile difference between the Aug old-LOC Harman
  baseline and today's DS18/current-gain-staging setup (or the loaded Harman
  slot/source differs from what was expected). Old Aug Harman cannot be used
  as current-chain baseline; if a Harman tune for the current chain is wanted,
  retune from today's Dec 26 Harman capture after confirming the loaded slot,
  input PEQ off, output gains -8/-8 and source/mic conditions.

## Harman v4 current-chain update (Dec 26 2026)
Applied to the main deliverable `dsp24x_eq_suggestions.txt` (CURRENT
RECOMMENDATION section at top). Designed from today's Harman v3 captures #0/#1
in `data/REW-data/2020-ford-ranger-rta-measurements-harmon-vs-803d3.mdat`
(12:04:21/12:05:34 PM, moving-mic around driver's head, head-unit volume 17),
with the Harman settings in `../../20261226-notes.md`. Captures #2/#3 in that
file are B&W v3, not Harman; B&W V6 remains the latest B&W tune.

Today's Harman v3 baseline residual vs Harman target (anchored 1 kHz,
+ = below target/needs boost, - = hot). Methods: point interp (`i`), 1/6-oct
power band average (`b`), smooth 800/1250 Hz shoulder anchor (`s`):
  band |  i     b     s
   25  | -4.8  -6.2  -7.7
   40  | -4.2  -6.5  -8.0
   63  | -2.6  -4.2  -5.7
  100  | -8.7  -9.3 -10.7
  160  | +6.3  +3.2  +1.7
  250  | -4.1  -3.5  -5.0
  400  | +1.2  +1.4  -0.1
  630  | +0.6  -0.2  -1.7
 1000  |  0.0   0.0   0.0
 1600  | +1.0  +0.1  -1.4
 2500  | +4.4  +4.5  +3.0
 4000  | +1.5  +2.3  +0.8
 6300  | +12.9 +12.2 +10.8
 10000 | +10.2 +9.1  +7.6
 16000 | +6.3  +4.9  +3.5
Pair repeatability is good on 1/6-oct bands (max 1.17 dB at 1 kHz), but the
exact-1 kHz interpolated value differs 2.35 dB (#1 65.7 vs #0 63.3 dB) because
of the ~1 kHz response peak; treat ~1–2 dB anchor/session uncertainty as
normal. The smooth shoulder anchor sits ~1.5 dB below the 1/6-oct 1 kHz band
average, so candidate design used i/b/center and checked smooth separately.

V4 candidate (all settings in dB):
  Graphic: 25 +4.6, 40 +1.2, 63 +1.3, 100 -4.1, 160 -8.2, 250 -5.1,
           400 -0.1, 630 -3.8, 1000 0, 1600 +2.1, 2500 +6.3, 4000 -11.4,
           6300 +9.0, 10000 +0.1, 16000 -1.3.
  Input PEQ: 160 Hz, +12.0 dB, Q 3.0 (was OFF).
  Output PEQs (target-independent, unchanged): front 5600 Hz -5.0 dB Q2.0,
  rear 160 Hz -6.0 dB Q1.5. Channel gains unchanged 0/0/-8/-8 dB; master 100%;
  rear HPF 276 Hz LR24 unchanged.
  Changes from v3: 25 -2.1, 40 +0.1, 63 +0.3, 100 -7.0, 160 -2.7, 250 -1.1,
  400 +2.9, 630 -1.3, 1600 +0.1, 2500 +4.5, 4000 -9.4, 6300 +13.0,
  10000 +4.1, 16000 +1.7.

Why this shape:
- Harman v3 was hot at 100 Hz (-9 dB) and 250 (-4), low at 160 (+3 to +6),
  and very low at 6300/10000/16000 (+12/+9/+5). The shared graphic bands are
  broad (validated effective Q ~0.66–0.7); cutting 100/250 spills heavily into
  160, so the narrow shared input PEQ at 160 +12 is needed while the broad
  160 graphic is cut to -8.2. That keeps 160 on target without another broad
  boost spilling everywhere. 4000 is cut broadly (-11.4) to offset spill from
  the 2500/6300/10000 boosts; 2500 is raised to +6.3 because that 4000 cut
  overlaps 2500; 6300 +9 and 10000 +0.1 raise the HF back to the Harman shelf.
- Multiple solutions fit the bands because the broad filters are
  ill-conditioned; this one was selected to fit i/b/center/smooth scenarios
  across Q 0.55–0.85 while keeping changes moderate and inside +/-12 dB.
  All graphic values are within limits (closest 4000 -11.4); input PEQ is at
  the +12 dB limit (Q3.0 within 0.4–10).

Predicted residual vs Harman target at Q 0.7 (result = baseline - model
prediction; + = still below target, - = hot):
  band | interp | bandavg | smooth | center
   25  |  -1.2  |  -2.6   |  -4.1  |  -1.9
   40  |  +0.0  |  -2.3   |  -3.8  |  -1.1
   63  |  +3.7  |  +2.1   |  +0.6  |  +2.9
  100  |  -0.4  |  -1.0   |  -2.4  |  -0.7
  160  |  +2.4  |  -0.7   |  -2.2  |  +0.9
  250  |  -1.3  |  -0.7   |  -2.2  |  -1.0
  400  |  +1.9  |  +2.1   |  +0.6  |  +2.0
  630  |  +1.1  |  +0.3   |  -1.2  |  +0.7
 1000  |   0.0  |   0.0   |   0.0  |   0.0
 1600  |  -0.3  |  -1.2   |  -2.7  |  -0.7
 2500  |  +2.7  |  +2.8   |  +1.3  |  +2.8
 4000  |  -1.2  |  -0.4   |  -1.9  |  -0.8
 6300  |  +2.8  |  +2.1   |  +0.7  |  +2.5
10000  |  +0.2  |  -0.9   |  -2.4  |  -0.3
16000  |  +2.3  |  +0.9   |  -0.5  |  +1.6
All 14 non-1k bands are inside tolerance (+/-3 mids/highs, +/-5 bass) for
interp/bandavg/center across Q 0.6–0.85, and for smooth at Q >= 0.66 (tightest
smooth 25/40 about -4 dB, still inside +/-5). At Q 0.55 smooth 4000 is -3.8
(outside model's validated Q range). Dense (between-band) predictions still
show a narrow ~+6 dB dip residual near 500 Hz that cannot be fixed with these
broad 15 graphic bands without breaking 400/630; leave it as measurement/
location fine structure. Bass 25–63 Hz remains the least repeatable region.

Headroom/noise: keep head-unit volume <=20; Dec 24 test had only ~0.5 dB DSP
output margin at volume 20 on a 1 kHz sine. Input PEQ is at +12 dB and
2500/6300 are boosted, while 25/40/100 are cut. Consider limiter ~-6 dB,
check DSP/amp clipping on bass-heavy music, and expect possible mild HF hiss
increase with restored 6.3–16 kHz level. Gains unchanged (0/0/-8/-8) so
front/rear balance stays as measured; if more margin is needed, trim all gains
or master equally and re-level at volume 17.

Next verification: apply v4, confirm loaded slot, output PEQs, input PEQ
160 +12 Q3.0, gains 0/0/-8/-8, rear HPF 276 Hz, then take 2–3 independent
moving-mic captures at volume 17 with pink noise, engine/HVAC off. Average
captures; use 1/6-oct band averages or 1/3-oct smoothing and compare exact-1k
vs 800/1250 shoulder anchor. Re-measure before chasing small residuals.

## Files
- `../../tools/javastream.py` - REW mdat stream walker (shared)
- `../../tools/extract.py` - pulls measurements out of an mdat into measurements.pkl
- `../../tools/eq_target.py` - target/EQ math (power sum; harman, flat, bw803d3 targets)
- `../../tools/export_csv.py`, `../../tools/make_plot.py` - deliverables
- `data/REW-data/` - raw .mdat captures + REW EQ exports
  - `Harman_0db_REW.txt` - existing Harman target curve
  - `BowersWilkins_803D3_REW.txt` - B&W 803 D3 Estimated In-Room Response,
    normalized 0 dB @ 1 kHz (digitized from Spinorama, CC BY-NC-SA 4.0)
- `analysis/` - measurements.pkl, per-measurement CSV/JSON, octave bands, plot.svg (gitignored)
- `dsp24x_eq_suggestions.txt` - FINAL DELIVERABLE (current-chain Harman v4
  recommendation at top; original Aug all-4-options + per-speaker PEQ below)
- `dsp24x_eq_suggestions_flat.txt` - flat-target hybrid companion
- `dsp24x_eq_suggestions_bw803d3.txt` - B&W 803 D3-target hybrid companion
- `../../docs/DSP2.4X-Manual-2021.pdf` / `../../docs/dsp24x.txt` - PRV 2.4X manual (EQ capabilities)
- `../../tools/reference/measdata_fields.txt` - MeasData 128-field table
- `../../tools/reference/ois.java`, `oos.java`, `osc.java`, `../../tools/peek_mdat.py`,
  `../../tools/readall_mdat.py` - earlier diagnostics

## Notes / caveats
- Verify after programming: re-measure the 4 speakers at driver position
  (moving mic), power-sum, iterate to +-3 dB of target.
- Bass boost also lifts road/engine rumble (noise is LF-heavy).
- Watch headroom: boosts to +6-7 dB -> limiter ~-6 dB or use option 3/4.
- RTA is magnitude-only: always power-sum, never complex-sum, the speakers.
