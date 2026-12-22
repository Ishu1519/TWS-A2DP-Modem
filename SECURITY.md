# Security & Safety Policy

## 1. Electrical Safety (Bridge-Tied Load Warning)

Consumer True Wireless Stereo (TWS) earbud speaker drivers almost always use differential **Bridge-Tied Load (BTL)** H-bridge amplifiers so that a single-cell lithium battery (~3.7 V) can deliver larger voltage swing across the driver.

- **Never connect `SPK2` to MCU `GND`.** In a BTL output stage, both `SPK1` and `SPK2` are actively driven outputs of opposite phase—neither terminal is ground. Connecting `SPK2` to MCU `GND` creates a short circuit across the low-side driver stage and can damage the earbud amplifier, battery protection circuitry, or MCU. Always leave `SPK2` disconnected and **floating**.
- **Verify `SPK1` vs. battery `GND` with a multimeter first.** Before connecting any earbud lead to a microcontroller, power off the earbud to verify continuity to battery negative / charging ground (`GND`), then power it on to measure the DC bias and AC swing on `SPK1` relative to `GND`. Confirm peak voltages stay within the target MCU ADC input limits.
- **Recommended 5-component passive analog front-end.** While minimal bench experiments may tap `SPK1` with a single pulldown resistor (`docs/hardware_schematic.md`), a safer general-purpose passive interface places five components between `SPK1` and the MCU ADC pin:
  1. **`1 uF` AC coupling capacitor** in series with `SPK1` to block the earbud amplifier's DC offset.
  2. **`4.7 kOhm` series current-limiting resistor** between the coupling capacitor and the ADC node to keep unpowered or out-of-range ESD clamp-diode current **below `1 mA`** (e.g., even at 4.2 V peak, `4.2 V / 4.7 kOhm ≈ 0.89 mA`).
  3. **Two-resistor DC bias divider** (matched high-value resistors between MCU `VCC` and `GND`) to re-center the AC-coupled audio signal at mid-rail for unipolar ADC sampling.
  4. **`22 nF` shunt capacitor** from the ADC node to `GND` to bypass high-frequency Class-D switching residue and RF pickup.

## 2. Protocol Security Scope

The **TWS-A2DP-Modem** protocol is strictly a **one-way, unencrypted, unauthenticated** wireless data channel:

- **CRC-8 is for error detection only.** The CRC-8 checksum (polynomial `0x07`, init `0x00`) detects accidental transmission corruption from codec artifacts or electrical noise. It provides **no** cryptographic integrity, authenticity, replay protection, or confidentiality.
- **Underlying Bluetooth link assumptions.** Any link-layer encryption or pairing security depends entirely on the host OS and consumer TWS earbud Bluetooth stack, not on this modem protocol.
- **Do not use for safety-critical or mains-voltage loads** (AC mains switching, locks, mobility/actuation systems, medical devices, or life-safety equipment) without adding independent application-layer authentication, encryption, replay protection, and hardware fail-safes.

## 3. Reporting Issues

Please report electrical-safety hazards, firmware vulnerabilities, or security concerns privately using **GitHub's private security advisory feature** on this repository:

- Open the **Security** tab at https://github.com/Ishu1519/TWS-A2DP-Modem/security/advisories/new and submit a private advisory ("Report a vulnerability").
- Do not open public issues for exploitable vulnerabilities or safety hazards until they have been reviewed.
