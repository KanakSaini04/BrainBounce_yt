# Third-Party Licenses & Attributions

## Project License
- **AiVideo Studio** source code is licensed under the **MIT License** (see `LICENSE`).

## Core Dependencies & Models
| Component | Purpose | License / Terms | Commercial Use Notes |
| --- | --- | --- | --- |
| Python 3.12 | Runtime | PSF License | Allowed |
| CustomTkinter | Desktop dashboard UI | MIT License | Allowed |
| Edge-TTS | Online TTS wrapper | LGPL-3.0 (wrapper) | Uses Microsoft Edge Read Aloud service; review Microsoft service terms before scaling commercially. |
| kokoro-onnx | Offline TTS runtime | MIT License | Allowed |
| Kokoro-82M v1.0 FP16 (`kokoro-v1.0.fp16.onnx` + `voices-v1.0.bin`) | Local offline voice model | Apache-2.0 | Allowed |
| ONNX Runtime | Local ML inference | MIT License | Allowed |
| soundfile | WAV writer | BSD-3-Clause | Allowed |
| Matplotlib | Dark-mode chart generation | Matplotlib License | Allowed |
| Pillow (PIL) | Cards & image compositing | HPND License | Allowed |
| NumPy | Numeric & audio synthesis | BSD-3-Clause | Allowed |
| Requests | HTTP client | Apache-2.0 | Allowed |
| FFmpeg 9.1 | Video/audio encoding | GPL / LGPL (external CLI) | Invoked as standalone CLI binary. |

## Included Music (`library/music/`)
- `01_dark_tech_ambient.wav` — Original procedurally generated loop (owned by project author; royalty-free, zero third-party claims).
- `02_deep_market_pad.wav` — Original procedurally generated loop (owned by project author; royalty-free, zero third-party claims).

## Fonts & User Media
- Uses Windows built-in `Segoe UI` / `Arial`.
- For any CC-BY music added later to `library/music/`, include attribution inside `metadata.txt` before uploading.
