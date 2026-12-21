# ISO 32-Band Graphic EQ Presets (`20 Hz – 20 kHz`)

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![Bands: 32 ISO 1/3-Octave](https://img.shields.io/badge/Bands-32%20ISO%201%2F3--Octave-gold.svg)](#iec-61260-32-band-standard)
[![Formats: JSON · EqualizerAPO · AutoEQ · EasyEffects · CSV](https://img.shields.io/badge/Formats-JSON%20%7C%20EqualizerAPO%20%7C%20AutoEQ%20%7C%20EasyEffects%20%7C%20CSV-brightgreen.svg)](#supported-formats)

An open-source, headroom-safe collection of **16 curated 32-band ISO 1/3-octave Graphic EQ presets** (`20 Hz` to `20 kHz`) engineered for live online AM/FM radio, spoken-word podcasts, lossless FLAC/WAV playback, headphones, smartphone speakers, and in-car audio systems.

Every preset ships with automatic **negative preamp headroom compensation** (`preamp_db <= -max_boost - 0.2 dB`) to prevent digital inter-sample clipping, plus a zero-dependency Python validator, converter, and terminal ASCII curve visualizer.

Maintained by **Phoenix Global Studios**, creators of **[HiFi Radio: Live AM FM Tuner](https://hifiradio.app/)** ([Google Play](https://play.google.com/store/apps/details?id=com.hifiradio.fmradio&referrer=utm_source%3Dweb_ref%26utm_campaign%3Deq_flac) · [32-Band EQ Android Guide](https://hifiradio.app/32-band-equalizer-android.html) · [Audiophile Radio & FLAC Deep Dive](https://hifiradio.app/guide/audiophile-internet-radio-flac-equalizer.html)).

---

## Supported Formats

All 16 presets are stored canonically in `presets/json/` and deterministically exported into four universal desktop/mobile/DSP formats:

| Directory | Format | Ready For |
| :--- | :--- | :--- |
| `presets/json/*.json` | Canonical JSON + [JSON Schema](schema/eq-preset.schema.json) | Custom audio players, Android/iOS DSP apps, Web Audio |
| `presets/equalizer-apo/*.txt` | `Preamp:` + `GraphicEQ:` | Windows EqualizerAPO, Peace GUI |
| `presets/autoeq-graphiceq/*.txt` | Single-line `GraphicEQ:` | AutoEQ-compatible mobile & desktop graphic equalizers |
| `presets/easyeffects/*.json` | 32-Band PipeWire Equalizer JSON | Linux EasyEffects (PipeWire) system-wide audio DSP |
| `presets/csv/*.csv` | `frequency_hz,gain_db` | Python / NumPy / SciPy / MATLAB plotting & filter design |

---

## Complete 16-Preset Catalog

| Preset ID | Name | Category | Preamp | Target Listening Scenario |
| :--- | :--- | :--- | :---: | :--- |
| `studio_reference_flat` | Studio Reference Flat | `reference` | `0.0 dB` | Neutral monitors, reference headphones & A/B testing |
| `lossless_flac_master_detail` | Hi-Res FLAC & Acoustic Detail | `reference` | `-1.4 dB` | 16/24-bit offline FLAC, WAV & ALAC album listening |
| `vocal_news_clarity` | Vocal & English Radio Clarity | `speech_radio` | `-3.4 dB` | Live English news radio, talk broadcasts & language learning |
| `am_talk_de_harsh` | AM Broadcast De-Harsh | `speech_radio` | `-1.4 dB` | AM talk radio, sports commentary & narrowband streams |
| `podcasts_commute_speech` | Commute Podcast Speech Boost | `speech_radio` | `-3.7 dB` | Podcasts in trains, buses & noisy urban environments |
| `jazz_acoustic_stage` | Jazz & Acoustic Soundstage | `music` | `-2.0 dB` | Acoustic jazz, upright bass, piano trios & live club recordings |
| `classical_orchestra` | Classical Orchestra & Hall Air | `music` | `-2.2 dB` | Symphonies, chamber strings & high-bitrate classical streams |
| `classic_rock_punch` | Classic Rock & Guitar Punch | `music` | `-2.8 dB` | Rock, indie, live drums & electric guitars |
| `pop_modern_master` | Modern Pop Broadcast Balance | `music` | `-2.2 dB` | Top 40 radio, synth-pop & modern streaming masters |
| `electronic_sub_bass` | Electronic & Deep Sub-Bass | `music` | `-3.7 dB` | EDM, deep house, ambient bass & modern hip-hop |
| `lofi_chill_vinyl` | Lo-Fi & Warm Analog Vinyl | `music` | `-2.0 dB` | Lo-Fi beats, chillout radio & late-evening study sessions |
| `late_night_sleep` | Late-Night Low-Volume Loudness | `environment` | `-2.4 dB` | Bedtime radio & quiet-room listening (Fletcher-Munson contour) |
| `car_cabin_road_noise` | Car Cabin & Highway Road Masking | `environment` | `-2.8 dB` | In-car speakers & Android Auto highway driving |
| `phone_micro_speaker` | Smartphone Micro-Speaker Guard | `hardware_class` | `-2.0 dB` | Built-in phone & tablet speakers without headphones |
| `open_back_headphone_warmth` | Open-Back Headphone Sub-Bass Shelf | `hardware_class` | `-3.4 dB` | Open-back studio headphones with natural sub-bass roll-off |
| `closed_back_iem_air` | Closed-Back & IEM De-Mud + Air | `hardware_class` | `-2.4 dB` | Bass-heavy closed-back headphones & consumer earbuds |

---

## IEC 61260 32-Band Standard

Every curve uses the exact 32-band 1/3-octave frequency grid (`Hz`):

```text
20, 25, 31.5, 40, 50, 63, 80, 100,
125, 160, 200, 250, 315, 400, 500, 630,
800, 1000, 1250, 1600, 2000, 2500, 3150, 4000,
5000, 6300, 8000, 10000, 12500, 16000, 18000, 20000
```

---

## Quick Start (Installable CLI, Typed Validator & Curve Visualizer)

Requires **Python 3.10+** with **zero third-party runtime dependencies** (packaged via `pyproject.toml`, typed frozen `@dataclass` schema validation, `pathlib.Path`, `argparse`, and stdlib `logging`):

```bash
# Install the CLI into your environment (editable or standard)
pip install -e .

# Validate all 16 JSON presets (headroom clipping guard + IEC 61260 32-band check)
iso-eq-presets validate

# Regenerate EqualizerAPO, AutoEQ GraphicEQ, PipeWire EasyEffects, and CSV exports
iso-eq-presets export

# List all presets or inspect any curve in your terminal
iso-eq-presets list
iso-eq-presets plot vocal_news_clarity

# Run the stdlib unit test suite (including python -O to verify zero assert-based validation)
python -m unittest discover -s tests -v
```

Prefer not to install? You can also run directly from a source checkout:

```bash
python scripts/export_presets.py validate
python scripts/export_presets.py plot vocal_news_clarity
```

---

## Acoustic Headroom & Safety Guidelines

1. **Always apply the included negative preamp (`preamp_db`)** when using graphic EQ boosts in digital pipelines to prevent `0 dBFS` hard clipping and inter-sample peaks.
2. **Smooth adjacent transitions**: Every preset here limits adjacent 1/3-octave steps to smooth acoustic slopes to avoid phase ringing and comb-filter artifacts.
3. **Sub-bass protection**: Smartphone micro-speakers cannot physically reproduce frequencies below `100 Hz`; `phone_micro_speaker` attenuates sub-bass cleanly so the driver uses its excursion budget on midrange clarity instead of harmonic distortion.

---

## Related Open Web Tool & Android App

Want to test live online AM/FM radio tuning in your browser or use a full 32-band ISO graphic equalizer on Android phones, tablets, Chromebooks, Wear OS 5, and Android Auto?

- **Instant Browser Analog AM/FM Tuner**: [https://hifiradio.app/](https://hifiradio.app/)
- **32-Band Graphic Equalizer for Android**: [https://hifiradio.app/32-band-equalizer-android.html](https://hifiradio.app/32-band-equalizer-android.html)
- **Audiophile Internet Radio & Offline FLAC Guide**: [https://hifiradio.app/guide/audiophile-internet-radio-flac-equalizer.html](https://hifiradio.app/guide/audiophile-internet-radio-flac-equalizer.html)
- **Android App on Google Play**: [HiFi Radio: Live AM FM Tuner](https://play.google.com/store/apps/details?id=com.hifiradio.fmradio&referrer=utm_source%3Dweb_ref%26utm_campaign%3Deq_flac)

---

## Contributing & License

Pull requests adding well-documented, clipping-safe 32-band ISO curves (or converters for additional open-source audio players) are welcome! Just make sure `iso-eq-presets validate` and `python -m unittest discover -s tests` pass with zero errors before submitting.

Released under the [MIT License](LICENSE).
