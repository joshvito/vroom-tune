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

# Measurements
Source: headunit volume at 17
 - playing 1k Hz sine wave test tone (0db)

- LOC DS18 Output Voltage 2.66v Pk-Pk
- Soundstream Bass Processor Output 2v Pk-Pk
- PRV DSP Outputs1,2 (front) 1.4v Pk-Pk (Gain set to 0db)
- PRV DSP Outputs3,4 (rear) 1.12v Pk-Pk (Gain set to -2db)
- Soundstream Amp Front Output 26.6v Pk-Pk
- Soundstream Amp Rear Output 11.6v Pk-Pk

