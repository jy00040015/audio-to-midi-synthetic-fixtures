# Synthetic Audio-to-MIDI QA Fixtures

A small, reproducible set of paired WAV and MIDI fixtures for checking audio-to-MIDI transcription behavior. Every audio clip is synthesized by the included Python script; every MIDI file is the exact symbolic note-event ground truth for that synthetic clip.

## Contents

- `fixtures/*.wav` — mono, 16-bit PCM clips at 44.1 or 48 kHz.
- `fixtures/*.mid` — matching Standard MIDI Files, format 0, at 120 BPM.
- `manifest.csv` — filenames, sample rate, synthesis type, duration, exact MIDI note numbers, start times, durations, and intended QA use.
- `generate.py` — deterministic generator using only the Python standard library.

The cases cover a single reference pitch, chromatic notes, a triad, rests, varied note lengths, low/high registers, repeated articulation, harmonic-rich tone, overlapping notes, silence, a scale fragment, and a slightly detuned pitch. They are deliberately synthetic and small: they are useful for repeatable sanity checks, not a substitute for a benchmark of real performances or instruments.

## Regenerate

Use Python 3.10 or newer:

```bash
python generate.py
```

The script writes the WAV/MIDI files into `fixtures/` and rewrites `manifest.csv`. It has no third-party dependencies and does not download or include copyrighted recordings.

## Use with a transcription tool

1. Open a WAV fixture in the audio-to-MIDI tool being evaluated.
2. Export its transcription as MIDI.
3. Compare the exported note pitches and event times with the matching `.mid` file or the `note_events` field in `manifest.csv`.
4. Record the tool, settings, and any timing tolerance alongside your results; this repository does not prescribe a scoring method.

For a browser-based converter with documented upload/privacy behavior and limitations, see [MakeItMidi](https://makeitmidi.com/). Disclosure: this repository is maintained by the same publisher as MakeItMidi; the fixtures are independently generated here and do not contain transcription results from that site.

## Licensing

The generator and documentation are licensed under MIT (`LICENSE`). Generated WAV, MIDI, and CSV data are dedicated to the public domain under CC0 1.0 (`DATA-LICENSE.txt`).
