#import "ieee_local.typ": ieee-preprint

#show: ieee-preprint.with(
  title: [TWS-A2DP-Modem: Repurposing Salvaged Bluetooth Earbuds as One-Way Wireless Data Front-Ends for Radio-Less Microcontrollers],
  author: "Ishant Jaiswal",
  affiliation: "Independent Researcher",
  orcid: "0009-0006-4505-3263",
  repo-url: "https://github.com/Ishu1519/TWS-A2DP-Modem",
  license-label: "CC-BY-4.0",
  preprint-status: "Preliminary Proof-of-Concept & Systems Characterization Note  ·  Unrefereed Preprint  ·  v1.0.0  ·  Dec. 22, 2026",
  abstract: [Discarded True Wireless Stereo (TWS) earbuds contain functional Bluetooth Classic radios, audio decoders, and lithium cells, yet remain difficult to repurpose for embedded data reception because their audio path uses lossy compression (SBC/AAC) and differential Bridge-Tied Load (BTL) amplifiers. This preliminary proof-of-concept and systems characterization note presents TWS-A2DP-Modem, an open-source, one-way 3-tone Frequency-Shift Keying (3-FSK) modem that turns a salvaged TWS earbud into a Bluetooth A2DP wireless front-end for radio-less microcontrollers. Using non-harmonic carriers (700, 1100, and 1700 Hz) placed within SBC Subband 0 (0–2756.25 Hz), base-3 nibble encoding (6 trits/byte), CRC-8-CCITT framing, and fixed-bin Goertzel demodulation, the receiver requires no FFT, no dynamic heap, and no Bluetooth stack. The design is characterized on an ESP32 reference platform (paced at \~5,814 Hz; 140 ms/trit; logged >95% packet delivery ratio) and validated in a pilot port on a radio-less 8-bit Arduino Uno (ATmega328P @ 16 MHz; 9,614 Hz; 320 ms/trit), consuming 5,500 B Flash (17.0%), 586 B SRAM (28.6%), and 0 B heap while decoding 4/4 pilot commands (exact 95% Clopper–Pearson CI: [39.8%, 100.0%]). We also report root-cause hardware findings from the lab notebook, an analytical aliasing and hard-clipping audit, and a recommended (not yet bench-verified) 5-component passive analog front-end for safer interfacing. All code, hardware notes, and logs are openly released for reproducible follow-on benchmarking.],
  index-terms: (
    "Bluetooth A2DP",
    "SBC codec",
    "3-FSK",
    "Goertzel algorithm",
    "embedded DSP",
    "e-waste upcycling",
    "open hardware",
  ),
  bibliography-file: "refs.bib",
)

= Introduction

Global electronic waste reached a record 62 million tonnes (Mt) in 2022, of which only 22.3% was formally collected and recycled in an environmentally sound manner; small IT and telecommunication equipment accounted for 4.6 Mt (\~22% recycled), and total global e-waste is projected to reach 82 Mt by 2030 @ewaste2024. True Wireless Stereo (TWS) earbuds represent a rapidly growing subset of this stream: a single failed cell, lost mate, or cracked shell routinely consigns a functional Bluetooth Classic SoC, crystal oscillator, antenna, audio DAC, and Class-D speaker driver to landfill.

At the same time, many legacy, educational, and ultra-low-cost microcontrollers—such as 8-bit AVR (ATmega328P) or entry-level RISC-V parts—possess an onboard analog-to-digital converter (ADC) but no native wireless radio. Prior audio-based communication systems typically rely on wired 3.5 mm headset jacks @kuo2010hijack @verma2012audiodaq @arms22softmodem @publiclabwebjack @barrow2022ventilator or open-air acoustic coupling @gerganovggwave @weeklycyrinx. Tapping the analog speaker output (`SPK1`) of a salvaged TWS earbud offers a complementary, solder-level bridge: the host phone or PC pairs through standard operating-system Bluetooth A2DP drivers, while the microcontroller demodulates narrowband tones directly via its ADC.

*Scope and Defensible Framing.* This work is strictly an _e-waste reuse and systems characterization experiment_. It does _not_ claim that a salvaged earbud is cheaper, smaller, lower-power, or more reliable than a mass-manufactured dedicated BLE module for commercial production. Nor does it provide bidirectional telemetry, SPP emulation, or cryptographic security. The present manuscript is explicitly a *preliminary proof-of-concept note* documenting verified repository code, logged bench observations, exact analytical bounds, and open engineering gaps prior to a larger multi-earbud benchmark campaign (`v1.0.0`).

*Contributions.* Separating *measured* bench results from *analytical* design analysis, this note contributes:
1. *A verified, reproducible 3-FSK/Goertzel modem* (`TWS-A2DP-Modem` @jaiswal2026twsmodem) spanning Python transmission tooling, an ESP32 reference receiver, and a standalone radio-less ATmega328P receiver with zero dynamic heap allocation.
2. *Measured engineering findings* from the development lab notebook and pilot logs: actual ESP32 `analogRead(34)` throughput (\~5,814 Hz vs. an assumed 8.0 kHz), A2DP stream-suspension startup clipping (\~300 ms), empirical GGWave failure over SBC, Goertzel spectral isolation, and a 4/4 pilot decode on Arduino Uno (with exact small-sample confidence bounds).
3. *Exact analytical signal-integrity characterization*: harmonic alias folding of 1700 Hz inside SBC Subband 0 for both sampling rates, Goertzel dominance collapse under hard clipping, and an exact nodal transfer model of a recommended 5-component passive analog front-end (AFE) that is *not yet bench-verified*.
4. *An openly licensed archival artifact* separating code (MIT), hardware docs (CERN-OHL-P-2.0), and documentation/preprint (CC-BY-4.0), accompanied by explicit statistical power targets for future validation.

= Related Work

Repurposing consumer audio interfaces for embedded data transport spans wired headset jacks, wireless headsets with external decoder ICs, air-gap acoustic modems, and sustainability-oriented hardware reuse (Table #ref(<tab-related>, supplement: none)).

*Wired Audio-Jack Modems.* HiJack @kuo2010hijack demonstrated power harvesting and Manchester-encoded data over a smartphone's 3.5 mm audio port, and AudioDAQ @verma2012audiodaq extended the headset interface to continuous analog acquisition powered from microphone bias. SoftModem @arms22softmodem and Public Lab's WebJack @publiclabwebjack brought FSK serial signaling (Bell-202-style audio tones) to Arduino and browser WebAudio hosts. Barrow et al. @barrow2022ventilator used a 3.5 mm audio link for emergency ventilator remote control during SARS-CoV-2. All four rely on a direct wired jack—increasingly absent on modern phones—and avoid lossy Bluetooth SBC/AAC psychoacoustic codecs.

*Wireless Headset Hacks.* Hobbyist designs such as the _Electronics For You_ Bluetooth headset robot @efydtmf wire a salvaged headset speaker output to a dedicated `MT8870` DTMF decoder IC feeding an `L293D` motor driver. While wireless and microcontroller-free, `MT8870` requires external crystal and decoder silicon, decodes only fixed 16-symbol dial-pad pairs (dual simultaneous tones), and provides no byte-level framing or CRC error detection.

*Acoustic Air-Gap Modems.* Libraries such as `ggwave` @gerganovggwave and `Cyrinx` @weeklycyrinx pack multi-tone FSK or adaptive OFDM waveforms across wider bandwidths for microphone-to-speaker transmission. As shown in Section V, tightly spaced multi-tone constellations suffer severe degradation when routed through Bluetooth SBC subband quantization and consumer earbud DSP limiting.

*Reuse & Sustainability Systems.* Switzer et al. @switzer2023junkyard formalized "Junkyard Computing" by repurposing discarded smartphones to reduce embodied carbon. TWS-A2DP-Modem applies the same reuse philosophy at the peripheral-radio scale: salvaging single discarded earbuds to provide low-rate wireless command reception for radio-less MCUs without dedicated RF hardware.

#place(top + center, scope: "parent", float: true)[
  #figure(
    kind: table,
    caption: [Comparison of Audio-Based Embedded Data Interfaces and Hardware Reuse Systems],
    table(
      columns: (1.42fr, 0.88fr, 0.85fr, 1.02fr, 0.88fr, 1.08fr),
      align: (left, center, center, center, center, left),
      inset: (x: 3.5pt, y: 2.8pt),
      table.header(
        [*System*], [*Transport*], [*Codec*], [*Modulation*], [*Framing / CRC*], [*Extra Silicon / Target*],
      ),
      [HiJack @kuo2010hijack], [3.5 mm jack], [Uncompressed], [Manchester], [Packetized], [Energy-harvesting PCB],
      [AudioDAQ @verma2012audiodaq], [3.5 mm jack], [Uncompressed], [Analog / bias], [Streaming], [Mic-bias powered AFE],
      [SoftModem/WebJack @arms22softmodem @publiclabwebjack], [3.5 mm jack], [Uncompressed], [2-FSK (\~1.2 kbps)], [UART bytes], [Passive RC on Arduino],
      [Barrow et al. @barrow2022ventilator], [3.5 mm jack], [Uncompressed], [Audio ctrl sig.], [Command ctrl], [Arduino shield / PCB],
      [BT Headset + MT8870 @efydtmf], [BT audio], [HFP / A2DP], [DTMF (2-tone)], [None (4-bit)], [`MT8870` + crystal IC],
      [ggwave / Cyrinx @gerganovggwave @weeklycyrinx], [Air-gap spkr/mic], [Channel dep.], [Multi-tone / OFDM], [RS / FEC], [FFT-class MCU / CPU],
      [Junkyard Computing @switzer2023junkyard], [IP / Wi-Fi], [Digital], [N/A (compute)], [Standard IP], [Discarded smartphones],
      [*TWS-A2DP-Modem*], [*BT A2DP*], [*SBC (lossy)*], [*Sparse 3-FSK*], [*CRC-8 (0x07)*], [*1–5 passives + ADC MCU*],
    ),
  ) <tab-related>
]

= Protocol & Physical-Layer Design

== End-to-End Architecture & Frame Format

Fig. #ref(<fig-arch>, supplement: none) illustrates the unidirectional signal chain and exact packet structure implemented in `pc/audio_modem.py`, `firmware/`, and `receivers/arduino-uno/packet_receiver/`. A host PC or smartphone generates 44.1 kHz PCM audio containing a single active sine tone per symbol slot, shaped with a 5 ms Hann (raised-cosine) fade at symbol edges to suppress spectral splatter. The host transmits the audio via standard Bluetooth A2DP, which applies lossy SBC compression before decoding inside the salvaged TWS earbud. The receiver samples the single-ended `SPK1` pad referenced to earbud battery `GND` (leaving `SPK2` strictly floating), evaluates three Goertzel bins, synchronizes on a 6-trit preamble, decodes length/payload/CRC-8 fields, and validates frame termination.

#place(top + center, scope: "parent", float: true)[
  #figure(
    image("figures/fig1_architecture_framing.pdf", width: 100%),
    supplement: [Fig.],
    caption: [End-to-end one-way Bluetooth A2DP data pipeline (a) and exact ternary packet frame layout (b) matching `pc/audio_modem.py`, `firmware/src/main.cpp`, and `receivers/arduino-uno/packet_receiver/packet_receiver.ino`. Dashed carrier lead/trail segments prevent A2DP stream suspension.],
  ) <fig-arch>
]

Each framed packet consists of exactly
$ N_"trits" = 6 + 6 + 6L + 6 + 1 = 19 + 6L $
ternary symbols:
- *Preamble Sync (6 trits):* Fixed array `[2, 0, 1, 0, 1, 2]` (`SYNC_PATTERN`) for frame start acquisition and symbol-clock alignment.
- *Length Field (6 trits = 1 byte):* Unsigned payload byte count `L`. Implementation limit `MAX_PAYLOAD_SIZE` is *32 bytes* on Arduino Uno (reflecting 2,048 B SRAM constraints) and *64 bytes* on the ESP32 reference firmware and `pc/audio_modem.py`.
- *Payload (6L trits = L bytes):* Arbitrary ASCII commands (e.g., `HELLO`, `PING`, `STATUS?`, `RELAY=1`, `MOTOR=120`) or binary bytes.
- *CRC-8-CCITT (6 trits = 1 byte):* Computed over the payload bytes with polynomial `0x07` and initial value `0x00` (`crc8.h`, `crc8_ccitt`, and `audio_modem.py::crc8`).
- *End Marker (1 trit):* Single Symbol 2 (`1700 Hz`) burst confirming clean frame termination.

== Sparse Non-Harmonic 3-FSK & SBC Subband 0

Three widely separated, single-active frequencies encode ternary symbols $t_i in {0, 1, 2}$:
- *Symbol 0:* `700 Hz` (fundamental; above typical earbud high-pass bass roll-off).
- *Symbol 1:* `1100 Hz` ($1.57 times f_0$; non-harmonic).
- *Symbol 2:* `1700 Hz` ($2.43 times f_0$; also serves as keep-alive carrier and end marker; $1700/1100 approx 1.55$).

Pairwise spacing is at least 400 Hz, and no carrier is an integer harmonic of another, reducing false detections from mild amplifier non-linearity. Critically, at a 44.1 kHz A2DP sample rate, the mandatory Bluetooth SBC codec partitions the 22.05 kHz Nyquist span into 8 uniform subbands of $22050 / 8 = 2756.25$ Hz each @bluetooth_a2dp. All three carriers lie entirely inside *SBC Subband 0 (0–2756.25 Hz)*, avoiding inter-subband transition filtering and receiving preferential bit allocation under SBC's loudness psychoacoustic model while only a single tone is active per symbol window.

== Base-3 Nibble Encoding & Implicit Redundancy

Each 8-bit payload/header byte is split into high and low 4-bit nibbles $N in [0, 15]$. Each nibble is encoded as 3 base-3 trits $(t_2, t_1, t_0) in {0, 1, 2}^3$:
$ N = 9 t_2 + 3 t_1 + t_0. $
Because $3^3 = 27$ ternary codewords exist for only 16 valid nibble values, *11 of 27 states (40.7%) are unused*. Although the current firmware masks the decoded nibble with `0x0F` rather than rejecting states $16..26$ explicitly, this structure exposes straightforward forward error-detection headroom for future decoder hardening with zero wire-format change.

== Timing Profiles & Exact Throughput

Two timing profiles are defined in `pc/modem_tx.py` (`PROFILES`) to match each receiver's synchronization architecture:
- *Arduino Uno (`--profile uno`):* 180 ms active tone + 140 ms guard gap = *320 ms/trit* ($3.125$ baud).
- *ESP32 (`--profile esp32`, default):* 120 ms active tone + 20 ms guard gap = *140 ms/trit* ($approx 7.14$ baud).

*Per-Target Implementation Notes.* Two minor discrepancies exist across the current codebase and are documented here rather than masked:
1. *ESP32 sampling drift:* `firmware/include/fsk_config.h` computes Goertzel coefficients for `SAMPLING_RATE_HZ = 5800.0f` (`k = 31, 49, 75` for `N = 256`), whereas `firmware/src/main.cpp` paces `analogRead` at `172 us` ($approx 5814$ Hz). Thus an `812`-sample symbol slot spans $812 / 5814 approx 139.66$ ms ($approx 0.24%$ nominal drift from 140 ms).
2. *Carrier lead/trail defaults:* `pc/audio_modem.py` (`synthesize_audio`) defaults to `0.40 s` lead / `0.20 s` trail carrier, whereas `pc/modem_tx.py` transmits `0.50 s` lead / `0.25 s` trail (`0.75 s` total) when `continuous_carrier=True`.

Table #ref(<tab-throughput>, supplement: none) and Fig. #ref(<fig-throughput>, supplement: none) report exact bare-frame durations and net payload bitrates $R(L) = 8L / ((19 + 6L) T_"sym")$, alongside transmitter air-time including the `0.75 s` lead/trail carrier in `pc/modem_tx.py`. Note that earlier informal documentation cited a single `3.2–4.5 bps` figure; exact calculation shows Uno never exceeds `4.17 bps` asymptotically, while ESP32 reaches `5.32–8.67 bps` bare-frame for `4–32 B` payloads (`9.52 bps` asymptotic).

#figure(
  kind: table,
  numbering: "I",
  caption: [Exact Frame Duration and Net Payload Bitrate (`N_trits = 19 + 6L`; Bare Frame, Excluding Optional Carrier Lead/Trail)],
  table(
    columns: (1.16fr, 0.48fr, 0.68fr, 0.62fr, 0.68fr, 0.62fr),
    align: (left, center, center, center, center, center),
    inset: (x: 2.5pt, y: 2.6pt),
    table.header(
      [*Payload `L`*], [*Trits*], [*Uno Time*], [*Uno bps*], [*ESP Time*], [*ESP bps*],
    ),
    [4 B (`PING`)], [43], [13.76 s], [2.33], [6.02 s], [5.32],
    [5 B (`HELLO`)], [49], [15.68 s], [2.55], [6.86 s], [5.83],
    [7 B (`RELAY=1`)], [61], [19.52 s], [2.87], [8.54 s], [6.56],
    [16 B], [115], [36.80 s], [3.48], [16.10 s], [7.95],
    [32 B], [211], [67.52 s], [3.79], [29.54 s], [8.67],
    [Asymptotic], [`6L`], [—], [4.17], [—], [9.52],
  ),
) <tab-throughput>

#figure(
  image("figures/fig2_throughput_curves.pdf", width: 100%),
  supplement: [Fig.],
  caption: [Net payload bitrate vs. payload length `L = 1..32` B for Arduino Uno (320 ms/trit) and ESP32 (140 ms/trit), computed in `paper/generate_figures.py`. Dotted curves include `0.75 s` carrier lead/trail from `pc/modem_tx.py`.],
) <fig-throughput>

= Hardware Interface & Receiver Implementations

== Tested Bench Hardware & BTL Safety Warning

Fig. #ref(<fig-bench>, supplement: none) shows the actual physical bench setups preserved in the repository (`docs/images/`). Both receivers use a minimal *legacy bench tap* wired directly from the earbud's positive speaker pad (`SPK1`) to the MCU ADC pin (Arduino Uno `A0` or ESP32 `GPIO 34` / `ADC1_CH6`), with earbud battery/charging `GND` tied to MCU `GND` and a single *10 kΩ pulldown resistor* from the ADC pin to `GND`. When the earbud DAC enters high-impedance idle mode, the pulldown drains residual charge and holds the idle ADC baseline near 0 V (Uno measured $V_"pp" <= 2$ counts).

#place(bottom + center, scope: "parent", float: true)[
  #figure(
    grid(
      columns: (1fr, 1fr),
      gutter: 0.16in,
      stack(
        spacing: 0.28em,
        image("figures/arduino_uno_setup.jpg", height: 2.55in),
        text(size: 7.4pt, style: "italic")[(a) Arduino Uno (ATmega328P) — Pin `A0`],
      ),
      stack(
        spacing: 0.28em,
        image("figures/esp32_reference_setup.jpg", height: 2.55in),
        text(size: 7.4pt, style: "italic")[(b) ESP32 Reference Dev Module — `GPIO 34`],
      ),
    ),
    caption: [Unedited bench photographs from repository (`docs/images/`). Both setups reflect the *actual tested* legacy wiring: salvaged `realme Buds` earbud `SPK1` tapped directly to MCU ADC with a 10 kΩ pulldown to `GND`, earbud `GND` tied to MCU `GND`, and `SPK2` left strictly floating. The recommended 5-component passive AFE (Section VI) is _not_ pictured here and has _not_ yet been bench-verified.],
    supplement: [Fig.],
  ) <fig-bench>
]

*Bridge-Tied Load (BTL) Hazard.* Consumer TWS earbuds drive speakers from differential H-bridge amplifiers powered by a single-cell lithium battery (\~3.7 V). Neither `SPK1` nor `SPK2` is ground; `SPK2` is an actively driven inverted output. *Connecting `SPK2` to MCU `GND` creates a dead short across the low-side driver*, risking permanent amplifier or battery-protection damage. `SPK2` must always remain disconnected and floating, and continuity between the chosen ground pad and battery negative must be verified with a multimeter prior to powering the MCU.

== Goertzel Receiver Architectures

Both targets avoid full FFTs by computing only three single-bin Goertzel power values:
$ s[n] = x[n] + c_k s[n-1] - s[n-2], quad c_k = 2 cos(frac(2 pi f_k, F_s)), $
$ P_k = s[N-1]^2 + s[N-2]^2 - c_k s[N-1] s[N-2]. $

*ESP32 Reference Receiver (`firmware/`).* Configured with 12-bit resolution and `ADC_11db` attenuation on `GPIO 34`, the loop tracks DC offset via a single-pole exponential estimator (`dc = 0.995 * dc + 0.005 * raw`, initialized to `2048.0f`), stores AC-centered samples in a 256-sample ring buffer (`BLOCK_SIZE = 256`, $approx 44.0$ ms window at 5,814 Hz), and uses fixed coefficients computed at `5800 Hz`. A tone is accepted only when $max(P_k) >= 1.5 times 10^6$ (`MIN_ENERGY_THRESHOLD`) and $P_"max" / P_"second" >= 2.2$ (`DOMINANCE_RATIO`, $+3.42$ dB). In `STATE_IDLE_CARRIER`, Goertzel executes every 256 samples; after preamble lock, it executes once per 812-sample symbol slot. Timeouts reset the state machine after 3,000 ms (`SYMBOL_MAX_TIMEOUT_MS`).

*Arduino Uno Non-Bluetooth Receiver (`receivers/arduino-uno/`).* To prove independence from ESP32's native radio and 32-bit FPU headroom, three standalone sketches target the 8-bit ATmega328P @ 16 MHz (`tone_detector`, `symbol_sync`, `packet_receiver`). The ADC runs at native prescaler-128 speed ($16" MHz"/128 = 125$ kHz, 13 cycles/conversion $approx 104$ µs, measured $F_s = 9614$ Hz) collecting blocks of `N_SAMPLES = 160` ($approx 16.6$ ms). Each block subtracts its mean DC value, checks $V_"pp" >= 20$ and $P_"total" > 1000.0$, and requires a single bin to hold $> 50%$ relative power. An asynchronous 3-state symbol machine (`IDLE` → `TONE` → `GAP`) handles Bluetooth jitter without fixed-rate slot drift: `TONE_CONFIRM_BLOCKS = 2` (\~33 ms) rejects clicks, `GAP_CONFIRM_BLOCKS = 2` (\~33 ms) detects inter-symbol silence, `MIN_TONE_BLOCKS = 3` (\~50 ms) rejects brief glitches, and silence exceeding 20 blocks (\~330 ms) returns to `IDLE`. Packet framing times out after 2,000 ms (`PACKET_TIMEOUT_MS`). Goertzel coefficients are hardcoded for $F_s approx 9615.38$ Hz: `COEFF_700 = 1.79447`, `COEFF_1100 = 1.50482`, `COEFF_1700 = 0.88785`.

Table #ref(<tab-resources>, supplement: none) summarizes the exact measured build footprints and parameters logged in the repository.

#figure(
  kind: table,
  numbering: "I",
  caption: [Measured Receiver Implementation Footprints and Parameters (From Repository Logs)],
  table(
    columns: (1.25fr, 1.05fr, 1.1fr),
    align: (left, center, center),
    inset: (x: 3.5pt, y: 3pt),
    table.header([*Parameter*], [*ESP32 Ref.*], [*Arduino Uno*]),
    [MCU / Native Radio], [ESP32-WROOM-32 (BT/Wi-Fi)], [ATmega328P (None)],
    [Clock / ADC], [240 MHz / 12-bit `IO34`], [16 MHz / 10-bit `A0`],
    [Measured $F_s$], [\~5,814 Hz (paced)], [9,614 Hz (free-run)],
    [Block Size `N`], [256 (\~44.0 ms)], [160 (\~16.6 ms)],
    [Timing ($T_"tone" + T_"gap"$)], [120 + 20 = 140 ms], [180 + 140 = 320 ms],
    [`MAX_PAYLOAD_SIZE`], [64 bytes], [32 bytes],
    [Idle Noise Floor], [$V_"pp" <= 12$ counts], [$V_"pp" <= 2$ counts (\<10 mV)],
    [Active Tone $V_"pp"$], [\~600 counts (\~480 mV)], [\~129 counts (\~630 mV)],
    [Flash Usage], [275,857 B (21.0%)], [5,500 B (17.0%)],
    [SRAM / RAM Usage], [22,768 B (6.9%)], [586 B (28.6%)],
    [Dynamic Heap], [Minimal FreeRTOS], [0 B (100% static)],
  ),
) <tab-resources>

= Preliminary Empirical Results

All metrics in this section come verbatim from the repository's logged artifacts (`experiments/lab_notebook.md`, `results/benchmark_summary.md`, `results/sample_logs.md`, and `docs/arduino_uno_validation.md`). No new hardware experiments were fabricated or rerun for this manuscript.

== Lab Notebook Root-Cause Findings (ESP32)

1. *ADC Sampling Rate Discrepancy (Entry 1):* Initial filter design assumed `8.0 kHz` (125 µs/sample) under FreeRTOS delays, causing a 1000 Hz tone to land near bin $k approx 44$ rather than $k = 32$. Profiling 100,000 consecutive `analogRead(34)` calls via `micros()` revealed sustained throughput of *\~5,814 Hz* (\~172 µs/sample), prompting recalculation of Goertzel coefficients for `5800.0 Hz`.
2. *Block-Size Trade-Off (Entry 2):* Evaluating $N in {128, 256, 512}$ at 5,800 Hz gave frequency resolutions $Delta f = 45.3$, $22.6$, and $11.3$ Hz with window latencies of $22$, $44.1$, and $88.2$ ms, respectively. $N = 128$ exhibited adjacent-tone leakage; $N = 512$ made transitions sluggish; $N = 256$ was selected as the engineering sweet spot.
3. *Dominance Gating (Entry 3):* Tone transitions produced ambiguous mixed-energy windows. Adding `DOMINANCE_RATIO >= 2.2` (+3.42 dB) rejected transitional windows as `SYMBOL_NONE`; under a continuous steady-state 1700 Hz tone, the primary tone maintained *99.4%* steady-state dominance.
4. *A2DP Auto-Suspend Startup Clipping (Entry 4):* Isolated packet bursts lost roughly the first *300 ms* to clipping and distortion. Oscilloscope inspection linked this to host OS A2DP teardown, SBC encoder buffer spin-up, and earbud DAC anti-pop soft-ramping. Prepending a persistent low-level 1700 Hz carrier tone kept the A2DP pipe warm and stabilized AGC.
5. *GGWave Comparison Over A2DP (Entry 5, `docs/ggwave_vs_custom_fsk.md`):* Bench tests of `ggwave` (Audible Fast and Normal profiles) over the same PC → Bluetooth A2DP → TWS → ADC path occasionally triggered preamble sync (\~50–70% intermittent acquisition) but failed full payload decoding in *over 80% of attempts* (\<20% decode success rate / >80% PER), attributed to SBC subband quantization and earbud DRC/equalization across simultaneous multi-tone subcarriers. By contrast, single-active sparse 3-FSK achieved >98% sync acquisition and >95% PDR in the repo's characterization notes.

== ESP32 Spectral Isolation & Timing Sweep (Repo Logs)

Table #ref(<tab-esp-isolation>, supplement: none) reproduces the logged ESP32 Goertzel isolation test (`N = 256`, `5800 Hz`), showing linear rejection ratios exceeding `1,000:1` across all three tones. Table #ref(<tab-esp-sweep>, supplement: none) reproduces the logged symbol-duration sweep from `results/benchmark_summary.md`. _Methodological caveat:_ the original per-packet trial counts `N` and raw CSV logs for this early sweep were not retained in the repository, so binomial confidence intervals cannot be computed for Table #ref(<tab-esp-sweep>, supplement: none); it is presented strictly as a historical design-selection record explaining the choice of `140 ms/trit` (`96.8%` PDR / `3.2%` PER).

#figure(
  kind: table,
  numbering: "I",
  caption: [Logged ESP32 Pure-Tone Spectral Isolation (`N = 256`, $F_s = 5800$ Hz; `results/benchmark_summary.md`)],
  table(
    columns: (0.72fr, 0.95fr, 0.95fr, 0.85fr),
    align: (center, center, center, center),
    inset: (x: 3.5pt, y: 3pt),
    table.header([*Tone*], [*Target Power*], [*Max Crosstalk*], [*Rejection*]),
    [700 Hz], [$1.58 times 10^10$], [$6.07 times 10^5$], [26,071 : 1],
    [1100 Hz], [$7.98 times 10^9$], [$7.46 times 10^6$], [1,069 : 1],
    [1700 Hz], [$1.63 times 10^10$], [$3.36 times 10^4$], [486,277 : 1],
  ),
) <tab-esp-isolation>

#figure(
  kind: table,
  numbering: "I",
  caption: [Logged ESP32 Symbol Duration Sweep (`results/benchmark_summary.md`; raw trial counts `N` / CSVs not archived)],
  table(
    columns: (0.95fr, 0.85fr, 0.85fr, 0.85fr),
    align: (center, center, center, center),
    inset: (x: 3pt, y: 3pt),
    table.header([*$T_"sym"$ (ms)*], [*Logged Baud*], [*PDR (%)*], [*PER (%)*]),
    [60], [16.7], [48.0%], [52.0%],
    [80], [12.5], [74.5%], [25.5%],
    [100], [10.0], [89.0%], [11.0%],
    [120], [8.3], [94.2%], [5.8%],
    [*140 (sel.)*], [*7.1*], [*96.8%*], [*3.2%*],
    [180], [5.5#super[a]], [98.5%], [1.5%],
  ),
) <tab-esp-sweep>
#text(size: 7.0pt, fill: rgb("#4B5563"))[#super[a]Verbatim from `results/benchmark_summary.md`; exact $1/0.18 = 5.56$ rounds to 5.6.]

Sample ESP32 UART captures in `results/sample_logs.md` confirm end-to-end CRC-8 decoding of `HELLO` (`0x35`), `PING` (`0x1F`), `STATUS?` (`0xD8`), `RELAY=1` (`0x9E`), and `MOTOR=120` (`0xD9`).

== Arduino Uno Pilot Validation (Radio-Less ATmega328P)

On the Arduino Uno (`COM63` @ 115200 baud, `realme Buds` TWS earbud, 10 kΩ pulldown on `A0`), steady-state tone discrimination produced:
- *Idle baseline:* $V_"pp" = 0$–`2` counts (\<10 mV), `SYM: IDLE`.
- *700 Hz:* $S_0 = 0.999$, $S_1 = 0.001$, $S_2 = 0.000$ ($V_"pp" = 128$–`130` counts, \~635 mV).
- *1100 Hz:* $S_0 = 0.001$, $S_1 = 0.998$, $S_2 = 0.000$ ($V_"pp" = 128$–`129` counts, \~630 mV).
- *1700 Hz:* $S_0 = 0.000$, $S_1 = 0.000$, $S_2 = 1.000$ ($V_"pp" = 128$ counts, \~625 mV).

Cross-talk between adjacent bins remained below *0.2%* (>500:1 linear isolation). In symbol-synchronization tests (`180 ms` tone / `140 ms` gap), both `[2, 0, 1, 2, 0]` and `[0, 1, 2, 2, 0, 1, 1, 2, 0, 2]` (including repeated consecutive symbols) were recovered with 100% match.

In the full packet-layer pilot suite (Table #ref(<tab-uno-pilot>, supplement: none)), *4/4 transmitted commands decoded cleanly* with 0 missed packets, 0 false triggers, and 0 CRC failures. However, for $k = 4, N = 4$, the exact two-sided 95% Clopper–Pearson binomial confidence interval @clopper1934 (verified identically via SciPy `beta.ppf` and pure-Python binomial CDF bisection in `paper/generate_figures.py`) is:
$ "CI"_(95%)("4/4") = [0.3976, 1.0000] quad (39.8% " to " 100.0%). $
As shown in Fig. #ref(<fig-ci>, supplement: none), a 4/4 pilot establishes _functional feasibility_—not a production reliability bound. Reaching a lower bound above 98% at 0 errors requires $N = 200$ (`[98.17%, 100.0%]`); at $N = 500$ with 0 errors the lower bound tightens to `99.26%` (and if 95% is observed, `190/200` gives `[91.00%, 97.58%]`, `475/500` gives `[92.71%, 96.74%]`).

#figure(
  kind: table,
  numbering: "I",
  caption: [Arduino Uno Logged Packet Pilot Suite (`docs/arduino_uno_validation.md`; `320 ms/trit`)],
  table(
    columns: (0.85fr, 0.52fr, 0.68fr, 0.72fr, 0.62fr),
    align: (left, center, center, center, center),
    inset: (x: 3.5pt, y: 3pt),
    table.header([*Payload*], [*Len.*], [*CRC-8*], [*Status*], [*Result*]),
    [`HELLO`], [5 B], [`0x35`], [`CRC=OK`], [`PASS`],
    [`PING`], [4 B], [`0x1F`], [`CRC=OK`], [`PASS`],
    [`STATUS?`], [7 B], [`0xD8`], [`CRC=OK`], [`PASS`],
    [`RELAY=1`], [7 B], [`0x9E`], [`CRC=OK`], [`PASS`],
  ),
) <tab-uno-pilot>

#figure(
  image("figures/fig5_confidence_power.pdf", width: 100%),
  supplement: [Fig.],
  caption: [Exact two-sided 95% Clopper–Pearson confidence intervals vs. sample size `N` (log scale), computed in `paper/generate_figures.py`. The current Uno 4/4 pilot spans `[39.8%, 100%]`; planned `N = 200` and `N = 500` campaigns bound true PDR tightly.],
) <fig-ci>

= Analytical Signal-Integrity Audit & Recommended Front-End

*Notice: Everything in this section is strictly analytical / simulation-based design analysis and has not yet been bench-verified on physical hardware.*

== Harmonic Alias Folding Inside Both Receivers

Neither the ESP32 nor the Arduino Uno setup includes an external anti-aliasing filter prior to the ADC. When a consumer Class-D earbud output clips (e.g., at high volume or low battery), odd harmonics of the active `1700 Hz` carrier carry substantial energy (a hard-clipped square wave has 3rd harmonic at `−9.54 dB` and 5th harmonic at `−13.98 dB` relative to the fundamental). Folding these harmonics into the first Nyquist zone $[0, F_s/2]$ reveals a striking coincidence (Fig. #ref(<fig-alias>, supplement: none)a):
- *ESP32 ($F_s = 5814$ Hz):* $3 times 1700 = 5100$ Hz aliases to $|5814 - 5100| =$ *714 Hz*—just *14 Hz* from the `700 Hz` Symbol 0 bin! (The 2nd harmonic `3400 Hz` folds to `2414 Hz`.)
- *Arduino Uno ($F_s = 9614$ Hz):* $5 times 1700 = 8500$ Hz aliases to $|9614 - 8500| =$ *1114 Hz*—just *14 Hz* from the `1100 Hz` Symbol 1 bin! (The 3rd and 4th harmonics fold to `4514 Hz` and `2814 Hz`, respectively.)

#place(bottom + center, scope: "parent", float: true)[
  #figure(
    image("figures/fig3_sbc_aliasing.pdf", width: 100%),
    supplement: [Fig.],
    caption: [*Analytical model:* (a) Placement of `700 / 1100 / 1700 Hz` carriers inside SBC Subband 0 (0–2756.25 Hz at 44.1 kHz) alongside unattenuated folded harmonics of `1700 Hz` (`714 Hz` on ESP32; `1114 Hz` on Uno—each 14 Hz from an active carrier bin). (b) Simulated Goertzel bin powers for pure-sine vs. hard-clipped `sign(sin)` 1700 Hz excitation using exact firmware coefficients (`fsk_config.h` `N = 256` at 5,814 Hz; `packet_receiver.ino` `N = 160` at 9,614 Hz).],
  ) <fig-alias>
]

Fig. #ref(<fig-alias>, supplement: none)b simulates pure-sine versus hard-clipped `sign(sin(2π·1700·t))` excitation (phase `0`) through the _exact_ firmware Goertzel coefficients (`ESP32`: `c = [1.44849, 0.71979, −0.53343]`, `N = 256`, `5814 Hz`; `Uno`: `c = [1.79447, 1.50482, 0.88785]`, `N = 160`, `9614 Hz`). Under hard clipping:
- *ESP32 (`5814 Hz`, `N = 256`):* Carrier dominance over the highest competing bin drops from *42.55 dB* (`17,974.55:1`) to *12.62 dB* (`18.29:1`)—a *29.92 dB loss* driven by the `714 Hz` alias inside the `700 Hz` bin (minimum across 36 phases: `11.90 dB`). Evaluated at nominal `5800 Hz`, the loss reaches *47.24 dB* (`56.87 dB` → `9.62 dB`, `9.17:1`).
- *Arduino Uno (`9614 Hz`, `N = 160`):* Carrier dominance drops from *34.49 dB* (`2,810.32:1`) to *15.34 dB* (`34.18:1`)—a *19.15 dB loss* driven by the `1114 Hz` alias inside the `1100 Hz` bin (minimum across 36 phases: `14.03 dB`).

Both margins remain above the ESP32 `DOMINANCE_RATIO = 2.2` (`3.42 dB`) gate for an isolated noiseless square wave, _but_ real-world SBC distortion, volume drift, and ambient noise rapidly erode the remaining margin. Reducing host TX amplitude below clipping and attenuating `5.1 kHz` / `8.5 kHz` before sampling is therefore strongly advised.

== Recommended 5-Component Passive AFE (Not Bench-Verified)

The legacy `10 kΩ` pulldown tap directly exposes the MCU ADC pin to negative swings (below `GND` during AC cycles on a BTL output) and unpowered ESD clamp-diode current, while offering no high-frequency anti-aliasing or bias centering for the ESP32's `150–2450 mV` linear range (`ADC_ATTEN_DB_11`) @espressif_esp32_adc. Fig. #ref(<fig-afe>, supplement: none) and Table #ref(<tab-afe>, supplement: none) present a *recommended, analytical-only* 5-component passive AFE (`C_ac`, `R_s`, `R1`, `R2`, `C_lp`) designed to satisfy both ATmega328P impedance (`≤ 10 kΩ`) and clamp-diode current (`≤ 1 mA`) guidance @microchip_atmega328p:

- *Clamp-diode current:* Even at an extreme unpowered `4.2 V` peak fault on `SPK1`, `R_s = 4.7 kΩ` caps ESD diode injection to `4.2 / 4700 = 0.894 mA` ideal (`0.830 mA` assuming a `0.3 V` Schottky/ESD drop)—strictly *below 1 mA*.
- *DC bias centering:* Uno (`5 V`, `15 kΩ / 15 kΩ`) biases at *2.50 V*; ESP32 (`3.3 V`, `22 kΩ / 15 kΩ`) biases at *1.338 V*, squarely inside the `150–2450 mV` linear window.
- *ADC source impedance:* At AC midband (low-Z earbud output), `R_eq = R_s ∥ (R1 ∥ R2)` equals *2.889 kΩ* (Uno) and *3.078 kΩ* (ESP32), well below the `10 kΩ` limit.

#place(top + center, scope: "parent", float: true)[
  #figure(
    image("figures/fig4_recommended_afe.pdf", width: 98%),
    supplement: [Fig.],
    caption: [*Recommended design — analytical model, not yet bench-verified.* (a) Contrast between the legacy tested `10 kΩ` pulldown tap and the recommended 5-component passive AFE (`SPK2` left floating in both). (b) Exact nodal RC transfer magnitude $|H(j omega)|$ from `10 Hz` to `1 MHz` comparing `C_lp = 22 nF` (solid) against `100 nF` (dashed, ESP32), illustrating why `100 nF` introduces undesirable carrier tilt.],
  ) <fig-afe>
]

#figure(
  kind: table,
  numbering: "I",
  caption: [Recommended 5-Component Passive AFE — Exact Nodal Analysis (Not Bench-Verified; `C_ac = 1 uF`, `R_s = 4.7 kΩ`, `C_lp = 22 nF`)],
  table(
    columns: (1.28fr, 0.86fr, 0.86fr, 0.88fr),
    align: (left, center, center, center),
    inset: (x: 2.5pt, y: 2.4pt),
    table.header([*Metric*], [*Uno (22 nF)*], [*ESP32 (22 nF)*], [*ESP32 (100 nF)*]),
    [`R1 / R2` (kΩ)], [15 / 15], [22 / 15], [22 / 15],
    [`V_bias` / `R_eq`], [2.50 V / 2.89 kΩ], [1.34 V / 3.08 kΩ], [1.34 V / 3.08 kΩ],
    [$f_(c,"hp")$ / $f_(c,"lp")$], [13.05 / 2504 Hz], [11.69 / 2350 Hz], [11.69 / 517 Hz],
    [`700 Hz` abs. gain], [−4.62 dB], [−4.12 dB], [−8.33 dB],
    [`1100 Hz` (rel. `700`)], [−5.05\ (−0.43 dB)], [−4.60\ (−0.48 dB)], [−11.17\ (−2.84 dB)],
    [`1700 Hz` (rel. `700`)], [−5.92\ (−1.30 dB)], [−5.56\ (−1.44 dB)], [−14.43\ (*−6.10 dB*)],
    [`5.1 kHz` (rel. `700`)], [−11.36\ (−6.74 dB)], [−11.26\ (−7.13 dB)], [−23.61\ (−15.27 dB)],
    [`8.5 kHz` (rel. `700`)], [−15.21\ (−10.59 dB)], [−15.17\ (−11.05 dB)], [−28.01\ (−19.68 dB)],
    [`250 kHz` Class-D], [−44.21\ (−39.59 dB)], [−44.21\ (−40.09 dB)], [−57.36\ (−49.03 dB)],
    [`1 MHz` Class-D], [−56.25\ (−51.63 dB)], [−56.25\ (−52.13 dB)], [−69.41\ (−61.07 dB)],
  ),
) <tab-afe>

*Caution Against `C_lp = 100 nF`.* Substituting `100 nF` for `22 nF` lowers the ESP32 corner from `2350.3 Hz` to *517.1 Hz*, imposing a *−6.10 dB carrier tilt* across `700 → 1700 Hz` (vs. only `−1.44 dB` for `22 nF`), which would disproportionately attenuate Symbol 2 sync/carrier tones relative to Symbol 0. Thus `22 nF` strikes a cleaner balance between Class-D PWM rejection (\~40 dB at 250 kHz, \~52 dB at 1 MHz), alias attenuation (\~7–11 dB at `5.1/8.5 kHz`), and flat 3-FSK passband response.

= Limitations, Threats to Validity & Future Work

Consistent with open-hardware rigor, the key limitations of this preliminary work are stated explicitly:
- *One-way, low-bitrate link:* Strictly downlink (`2.33–3.79 bps` Uno; `5.32–8.67 bps` ESP32 bare frame for `4–32 B`), suitable only for infrequent commands or configuration—not streaming.
- *Single earbud model:* All logged tests used a single `realme Buds` TWS unit; speaker impedance, Class-D PWM frequency, internal EQ/DRC, and A2DP sleep timeouts vary widely across chipsets (e.g., Jerry/JL, Bluetrum, Realtek, Qualcomm, Airoha).
- *Small-sample pilot statistics:* The Uno `4/4` pilot carries a Clopper–Pearson 95% CI of `[39.8%, 100.0%]`, and raw CSV trial logs for the earlier ESP32 timing sweep (Table #ref(<tab-esp-sweep>, supplement: none)) are not preserved in the repository.
- *Unmeasured SBC vs. AAC comparison:* Codec behavior was tested only under default host Bluetooth A2DP negotiation; controlled SBC-vs-AAC comparisons remain unmeasured.
- *Unmeasured long-duration false-positive rate:* No multi-hour ambient/music/silence negative-control run is logged yet. By the exact one-sided 95% Poisson bound for zero observed false triggers ($-ln(0.05) = 2.9957$), even 10 minutes of silence bounds the rate only to *17.97 events/h*, whereas a 4-hour silence/music run bounds it to *0.75 events/h*.
- *Polling-loop ADC jitter:* Both receivers poll `analogRead` in software (`micros()` pacing on ESP32; loop-timed blocks on Uno) rather than using hardware-timer DMA, introducing sampling jitter under interrupts or serial printing.
- *Unverified analytical & future hardware items:* Neither the *5-component passive AFE* (Section VI) nor the *CH32V003 RISC-V port* (sub-\$0.15 target, 16 KB Flash / 2 KB SRAM) has been bench-verified.
- *Security scope:* The protocol is *unencrypted and unauthenticated*. CRC-8 detects accidental corruption only and provides zero protection against spoofing or replay; it must _not_ drive safety-critical or mains-voltage loads without application-layer authentication, encryption, and hardware fail-safes.

*Prioritized Future Work (`v1.0.0` Campaign).*
1. Bench-verify the 5-component passive AFE on both Uno and ESP32, recording clipped vs. unclipped harmonic spectra.
2. Execute a controlled $N >= 200$ (target `500`) packet matrix across ≥3 distinct TWS earbud models, testing both SBC and AAC codecs and archiving raw CSV logs with timestamps and SNR.
3. Run a 4-hour negative-control false-positive test (silence, speech, and music) to bound false triggers below `0.75/h`.
4. Implement an HTML5 Web Audio transmitter for driver-free mobile browser testing.
5. Port fixed-point Goertzel demodulation to the WCH `CH32V003` and evaluate explicit rejection of the 11 unused base-3 nibble states (`16..26`).

= Conclusion & Artifact Availability

TWS-A2DP-Modem demonstrates that a salvaged Bluetooth TWS earbud can function as a one-way, solder-level A2DP wireless data front-end for radio-less microcontrollers—validated in a 4/4 pilot on an 8-bit Arduino Uno (`5,500 B` Flash, `586 B` SRAM, `0 B` heap) alongside an ESP32 reference platform. Its sparse 3-FSK, Goertzel, and persistent-carrier design directly addresses empirical failure modes observed over SBC-compressed Bluetooth audio (`~5,814 Hz` actual ADC rate, `~300 ms` A2DP wake clipping, and `ggwave` multi-tone collapse). At the same time, exact statistical and signal-integrity audits highlight the necessity of larger multi-earbud trials, anti-clipping gain control, and a protective passive AFE before generalizing reliability claims.

All firmware, Python tools, schematics, logs, and figure-generation scripts (`paper/generate_figures.py` → `paper/figures/computed_metrics.json`) are openly available at `https://github.com/Ishu1519/TWS-A2DP-Modem` @jaiswal2026twsmodem under component-specific licenses: code/firmware under *MIT* (`LICENSE`), hardware designs/schematics under *CERN-OHL-P-2.0* (`LICENSE-HARDWARE`), and documentation/this preprint under *CC-BY-4.0* (`LICENSE-DOCS`). The `v1.0.0` archival snapshot is permanently archived on Zenodo at DOI `10.5281/zenodo.25541404` (#link("https://doi.org/10.5281/zenodo.25541404")[https://doi.org/10.5281/zenodo.25541404]).

#heading(numbering: none, level: 1)[Acknowledgments & AI Tooling Disclosure]

AI assistant tooling was used to assist with repository consistency auditing, reproducible Python plotting and Typst typesetting script scaffolding, and copy-editing. All physical hardware assembly, soldering, bench testing, logged measurements, and final technical verification of code, citations, and claims were performed and approved by the author.
