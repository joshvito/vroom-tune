# Signal chain
In order of signal

1. Ford factory headunit color 8" color touchscreen model
  - with volume at 17

2. LOC DS18 MTLOC4 https://ds18.com/products/mtloc4
  - RCA Output is 2.5v Pk-Pk with head unit volume at 17 playing 1k Hz sine wave

3. Soundstream Premium Bass Processor BX-LOC 4https://soundstream.com/products/bx-loc4
  - Used for the bass restoration/adding subwoofer in future
  - Front full-range output feeds the DSP; bass restoration affects only the
    sub output (verified by user measurement), so it is not in the noise path.

4. PRV Audio DSP2.4X  https://prvaudio.com/products/dsp-2-4x-4-channel-digital-signal-processor-car-audio-dsp/
  - Master Output volume 100%
  - Channel gains at 0db fronts(Outputs 1,2), -2db rears (Outputs 3,4)
  - no limiter set
  - Rear (Outputs 3,4) HPF 276Hz LR24

5. Soundstream Picasso Nano PN4.3500DX https://soundstream.com/products/pn4-3500dx
  - with volume at 17 on head unit, playing 1k Hz sine wave
  - Front channel gain about 50-55%
  - Front channel output voltage on DMM 10.5-11v
  - Rear channel gain about 33%

6. Front Speakers: Pioneer TS-Z65CH https://usa.pioneer/products/ts-z65ch
6. Rear Speakers: Pioneer TS-A1681F https://usa.pioneer/products/ts-a1681f

# Power / Ground
  - 4-GA Power cable ran from battery to distribution block next to amp.
  - 4-GA Ground cable ran from chassis to distribution block next to amp.
  -  Resistance between battery ground, and distribution block ground is .01 Ohm.
  - 8-GA power/ground ran from distribution block to amp (<1ft)
  - 8-GA power/ground ran from distribution block to fuse block
  - 16-GA power/ground ran from fuse block to each
    - head unit + DS18 LOC chained off same power/ground run
    - Soundstream Bass processor (1 amp fuse)
    - PRV DSP (1 amp fuse)

# LOC history (corrected Dec 26 2026)
- DS18 MTLOC4 has been installed and unchanged through all December 2026
  measurements (Dec 23, Dec 24, Dec 26 captures). All of this month's captures
  use the same DS18 MTLOC4.
- Earlier captures (e.g. Aug 19 2026 Harman hybrid) used a cheaper 4-channel
  LOC (Amazon ASIN B0GX9RGTF1), which may have rolled off bass and/or treble.
  Thus only comparisons to the Aug-era data cross a LOC change; Dec 23/24/26
  are same-LOC (though gain staging changed Dec 24 and EQ changed).
- Check DS18 MTLOC4 settings remain fixed: input impedance/load selector
  (20 / 60 / 20k ohm), input select (2ch/4ch), level matching controls, auto
  turn-on mode, and ground isolation (200 ohm / isolated / grounded), plus
  clip LED behavior.
- DS18 MTLOC4 specs: 10 Hz-20 kHz, <0.01% THD, ~4:1 conversion ratio, up to
  11 V preamp output, selectable input impedance, no bass boost.

# Measurements
Source: headunit volume at 17
 - playing 1k Hz sine wave test tone (0db)

- LOC DS18 Output Voltage 2.66v Pk-Pk
- Soundstream Bass Processor Output 2v Pk-Pk
- PRV DSP Outputs1,2 (front) 1.4v Pk-Pk (Gain set to 0db)
- PRV DSP Outputs3,4 (rear) 1.12v Pk-Pk (Gain set to -2db)
- Soundstream Amp Front Output 26.6v Pk-Pk
- Soundstream Amp Rear Output 11.6v Pk-Pk

# Gain-staging update (Dec 24 2026, B&W v3)
- At head-unit volume 17, BX-LOC4 output was raised to 3.72 Vpp (DSP input).
- DSP outputs at volume 17: channels 1/2 (front) 3.12 Vpp, channels 3/4
  (rear) 2.56 Vpp.
- DSP outputs clean up to head-unit volume 20: front 5.28 Vpp, rear 4.28 Vpp
  (DSP absolute max is 5.6 Vpp; only ~0.5 dB headroom at volume 20).
- Amp gain reduced; front output ~30 Vpp at volume 17, rear slightly less.
- Result: B&W 803 D3 v3 tune now has no objectionable noise — only a barely
  audible low hiss (source paused, engine/blower off). Increased clean input
  into DSP + reduced amp gain improved SNR ~6 dB.
- Caution: do not exceed volume 20 without rechecking DSP output/clipping;
  1 kHz sine does not exercise the v3 +9 dB input PEQ at 160 Hz + graphic
  boosts. Verify DSP saturation/output indicators with bass-heavy music and
  consider setting the DSP limiter.

# Next gain-staging action (after DSP noise localized)
- DSP internal noise is independent of RCA input; raising clean input voltage
  improves signal-to-noise relative to that noise.
- Current DSP input = BX-LOC4 front output = 2.0 Vpp (0.71 V RMS) at HU vol 17.
- DSP max input = 5.6 Vpp (2.0 V RMS). Aim for 4.0 Vpp (1.41 V RMS) at DSP
  input with 0 dB 1 kHz sine at vol 17 (+6 dB over current), keeping >=2.9 dB
  headroom; never exceed 5.6 Vpp at max volume. Verify DSP input saturation
  LED off and MTLOC4/BX-LOC4 clip LEDs off.
- DSP output will roughly double (front 1.4 -> ~2.8 Vpp, rear 1.12 -> ~2.2 Vpp),
  still below 5.6 Vpp max. Reduce amp gains to restore the original max levels
  at vol 17 (front ~26.6 Vpp, rear ~11.6 Vpp; recheck with 1 kHz sine and keep
  amp clipping LEDs off). Expected ~6 dB improvement in the DSP noise floor
  relative to music, but still not enough for +8.5/+7.2 dB treble boosts.

# B&W V4 measurement note (Dec 26 2026)
- V4 applied and measured at 1:28-1:29 PM (3 moving-mic captures, vol 17).
- All December 23/24/26 captures are same DS18 MTLOC4 chain. Only Aug 19
  baseline predates the DS18 swap.

# B&W V5 measurement note (Dec 26 2026)
- V5 applied cumulatively on V4 and measured 2:00:29-2:01:39 PM (3 moving-mic
  captures, vol 17): input PEQ 160 +12 Q3.0, graphic 63 +2.7, 2500 +1.8,
  6300 +11.0; V4 values retained (100 -9.2, 250 -12.0, 4000 -12.0,
  10000 +4.0). Only 100 (-4.3) and 4000 (-3.5) remain out of tolerance.
- V6 candidate: cut graphic 100 -9.2 -> -11.5 and graphic 6300 +11.0 -> +9.0;
  predicts all bands inside tolerance. Keep volume <=20 and verify DSP
  headroom/noise after applying.

# B&W V6 measurement note (Dec 26 2026)
- V6 measured 4:35:44-4:37:12 PM (4 captures, 3 unique; #2/#3 duplicates;
  repeatability max 1.86 dB at 630 Hz). Applied cuts 100 (-2.3 dB) and 6300
  (-2.0 dB); absolute-response check agrees (100 -2.4, 6300 -2.5 dB vs V5).
- A narrow ~1.09-1.11 kHz +6 dB peak dominates the 1 kHz anchor in V6
  (+3.2 dB above smooth 800-1250 Hz shoulders). Raw exact-1 kHz residuals
  therefore look ~3 dB globally positive and show 7 bands out of tolerance.
  Robust residual using the smooth shoulder anchor puts all 14 non-artifact
  bands inside tolerance (100 ~-1.0, 4000 ~-1.0, 6300 +2.3 edge).
- Do not add broad EQ for this capture. Re-measure 3-5 independent moving-mic
  captures over a larger head-volume path with 1/3-octave/band averaging;
  treat narrow 1 kHz comb features as measurement artifacts.

# Harman v4 update note (Dec 26 2026)
- Current-chain Harman v4 (main deliverable `dsp24x_eq_suggestions.txt`) is
  based on today's Harman v3 captures #0/#1 (moving-mic, volume 17, same DS18
  MTLOC4 chain). Input PEQ 160 Hz +12.0 Q3.0 (at limit), graphic 100 -4.1,
  160 -8.2, 250 -5.1, 2500 +6.3, 4000 -11.4, 6300 +9.0, 10k +0.1, 16k -1.3,
  with 25 +4.6, 40 +1.2, 63 +1.3, 400 -0.1, 630 -3.8, 1600 +2.1 (1k 0);
  output PEQs unchanged (front 5600 -5 Q2.0, rear 160 -6 Q1.5), gains
  unchanged 0/0/-8/-8 dB.
- Headroom watch: keep volume <=20 (only ~0.5 dB DSP output margin at volume
  20 on the Dec 24 1 kHz test). Shared input PEQ +12 plus HF boosts may
  increase noise/clipping risk; consider limiter ~-6 dB and verify with
  bass-heavy music. Re-measure 2-3 moving-mic captures at volume 17 after
  applying and average them before further trimming.
