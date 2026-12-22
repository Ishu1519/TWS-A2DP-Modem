# engrXiv & Zenodo Upload Guide — TWS-A2DP-Modem Preprint

This guide provides ready-to-copy-paste metadata and step-by-step instructions to archive `v1.0.0` on Zenodo and submit the unrefereed preprint (`paper/TWS-A2DP-Modem-Preprint.pdf`) to **engrXiv** (with **OSF Preprints** as a backup).

> **Note:** engrXiv displays submissions as **unrefereed preprints** (not peer-reviewed journal articles). No email address is embedded anywhere in the PDF, Typst source, BibTeX file, or this guide; supply your contact email only in the private account/submission form field required by engrXiv/Zenodo.

---

## 1. Ready-to-Copy Submission Metadata

### Title
```text
TWS-A2DP-Modem: Repurposing Salvaged Bluetooth Earbuds as One-Way Wireless Data Front-Ends for Radio-Less Microcontrollers
```

### Author
- **Name:** `Ishant Jaiswal`
- **Affiliation:** `Independent Researcher`
- **ORCID:** `0009-0006-4505-3263` (`https://orcid.org/0009-0006-4505-3263`)
- **Repository:** `https://github.com/Ishu1519/TWS-A2DP-Modem`
- **Zenodo Version DOI (`v1.0.0`):** `10.5281/zenodo.25541404` (`https://doi.org/10.5281/zenodo.25541404`)

### Abstract (Plain Text)
```text
Discarded True Wireless Stereo (TWS) earbuds contain functional Bluetooth Classic radios, audio decoders, and lithium cells, yet remain difficult to repurpose for embedded data reception because their audio path uses lossy compression (SBC/AAC) and differential Bridge-Tied Load (BTL) amplifiers. This preliminary proof-of-concept and systems characterization note presents TWS-A2DP-Modem, an open-source, one-way 3-tone Frequency-Shift Keying (3-FSK) modem that turns a salvaged TWS earbud into a Bluetooth A2DP wireless front-end for radio-less microcontrollers. Using non-harmonic carriers (700, 1100, and 1700 Hz) placed within SBC Subband 0 (0-2756.25 Hz), base-3 nibble encoding (6 trits/byte), CRC-8-CCITT framing, and fixed-bin Goertzel demodulation, the receiver requires no FFT, no dynamic heap, and no Bluetooth stack. The design is characterized on an ESP32 reference platform (paced at ~5,814 Hz; 140 ms/trit; logged >95% packet delivery ratio) and validated in a pilot port on a radio-less 8-bit Arduino Uno (ATmega328P @ 16 MHz; 9,614 Hz; 320 ms/trit), consuming 5,500 B Flash (17.0%), 586 B SRAM (28.6%), and 0 B heap while decoding 4/4 pilot commands (exact 95% Clopper-Pearson CI: [39.8%, 100.0%]). We also report root-cause hardware findings from the lab notebook, an analytical aliasing and hard-clipping audit, and a recommended (not yet bench-verified) 5-component passive analog front-end for safer interfacing. All code, hardware notes, and logs are openly released for reproducible follow-on benchmarking.
```

### Keywords
```text
bluetooth-a2dp, sbc-codec, 3-fsk, goertzel, embedded-dsp, e-waste-upcycling, open-hardware
```

### Suggested engrXiv Discipline Tags
- Primary: **Electrical Engineering → Signal Processing** (or **Communications / Embedded Systems**)
- Secondary: **Computer Engineering → Hardware / Sustainable Computing** (select closest tags available in engrXiv's dropdown)

### License & Statements
- **Preprint / Paper License:** `CC-BY-4.0` (Creative Commons Attribution 4.0 International)
- **Code / Hardware Licenses (in repo):** MIT (`LICENSE`), CERN-OHL-P-2.0 (`LICENSE-HARDWARE`), CC-BY-4.0 (`LICENSE-DOCS`)
- **Conflict of Interest Statement:** `None` (the author declares no competing financial or personal interests.)
- **Funding:** `No external funding received.`
- **Preprint Status Reminder:** Unrefereed preliminary preprint (`v1.0.0` initial archival snapshot; follow-on benchmark CSVs planned for a future release).

---

## 2. Step-by-Step Archival & Upload Checklist

### Step 1: Enable Zenodo GitHub Integration (Before Tagging `v1.0.0`)
1. Sign in at `https://zenodo.org` using your GitHub account (`Ishu1519`).
2. Open **Account → GitHub** (`https://zenodo.org/account/settings/github/`).
3. Click **Sync now** if `Ishu1519/TWS-A2DP-Modem` is not yet listed.
4. Flip the toggle **ON** for `Ishu1519/TWS-A2DP-Modem`. Zenodo will automatically read `.zenodo.json` on every published GitHub Release.

### Step 2: Tag & Release `v1.0.0` (Only After Benchmark CSVs Are Ready)
1. Complete the planned follow-on benchmark CSVs (or decide to archive the preliminary snapshot).
2. Confirm `version` in `CITATION.cff` is `"1.0.0"` (already set; bump for future benchmark CSV releases) and ensure changes are pushed to `main`.
3. Create and publish a GitHub Release tagged **`v1.0.0`** (do **not** tag a draft—Zenodo mints DOIs only on published releases).
4. Return to Zenodo → **GitHub** and confirm the minted Version DOI (`10.5281/zenodo.25541404`, `https://doi.org/10.5281/zenodo.25541404`) for `v1.0.0`.
5. `paper/refs.bib` (`jaiswal2026twsmodem`), `paper/main.typ` Section VIII, `CITATION.cff`, `README.md`, and `paper/TWS-A2DP-Modem-Preprint.pdf` have already been stamped with `10.5281/zenodo.25541404`.

### Step 3: Upload Preprint PDF to engrXiv (Backup: OSF Preprints)
1. Sign in at `https://engrxiv.org` (submission dashboard) and start a **New Submission**.
2. Upload **`paper/TWS-A2DP-Modem-Preprint.pdf`**.
3. Paste the Title, Abstract, Keywords, License (`CC-BY-4.0`), Author (`Ishant Jaiswal`), Affiliation (`Independent Researcher`), ORCID (`0009-0006-4505-3263`), and Conflict of Interest (`None`) from Section 1 above.
4. In the **Comments / Related Materials / Data Availability** field, include:
   ```text
   Source code, firmware, hardware notes, and figure-generation scripts: https://github.com/Ishu1519/TWS-A2DP-Modem (MIT / CERN-OHL-P-2.0 / CC-BY-4.0). Zenodo archival release v1.0.0 DOI: 10.5281/zenodo.25541404 (https://doi.org/10.5281/zenodo.25541404). Preliminary unrefereed proof-of-concept note.
   ```
5. Preview the rendered metadata and PDF, acknowledge that engrXiv posts unrefereed preprints, and submit.
6. **Backup Option:** If engrXiv moderation delays or rejects a preliminary note, upload the exact same PDF and metadata to **OSF Preprints** (`https://osf.io/preprints/`, selecting *Engineering* and `CC-BY-4.0`), which immediately issues a citable DOI.
