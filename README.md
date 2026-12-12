# Suit Voice

Offline text-to-speech for arbitrary text, with two tuned cinematic presets.
JARVIS-inspired uses George and Fable; FRIDAY-inspired uses Emma and Isabella.
Both are 80/20 blends of stock British-English Kokoro voices, not actor clones
or movie samples. The approved timing and blend are the defaults.

## Try it on another machine

Requires a supported 64-bit Python 3.11–3.13 install (3.12 recommended).
Setup needs network access for dependencies and approximately 354 MB of
checksum-verified assets. After setup, synthesis uses a local model and
disables ONNX Runtime telemetry before initialization. No cloud voice API,
account, microphone, or prerecorded phrases. The command writes WAV audio and
doesn't overwrite an existing output file.

**macOS / Linux**
```sh
python3.12 setup.py
.venv/bin/python engine.py jarvis --text "The dashboard is ready." --output jarvis.wav
```
Open the WAV in a player, or use `afplay jarvis.wav` on macOS.

**Windows (PowerShell)**
```powershell
py -3.12 setup.py
./.venv/Scripts/python.exe engine.py friday --text "The dashboard is ready." --output friday.wav
Invoke-Item ./friday.wav
```

Use `--input path/to/file.txt` or stdin for sensitive text instead of putting it
into shell history. Use work data only where your employer permits it. The
macOS Apple Silicon smoke test was exercised; Windows/Linux commands are
provided but not verified on the work laptop. Wheel availability depends on OS
and architecture. A managed laptop may block dependency or model downloads.

## Use from Rust / Tauri

The Rust crate is under `core/`. From an application that has this repo
checked out alongside it:
```toml
[dependencies]
suit-voice = { path = "../../suit-voice/core" } # adjust for your layout
```

Or use a pinned private Git revision:
```toml
suit-voice = { git = "https://github.com/mrcoggsworth/suit-voice.git", rev = "PUT_VERIFIED_COMMIT_SHA_HERE" }
```
The Cargo dependency only adds the bridge. It does not install the speech engine.
Keep a separate engine checkout or provision its files in app resources.

In a Tauri 2 command, resolve the engine root in Rust (the directory holding
`engine.py`, `assets/`, and `.venv/`). Pass that trusted path and the text
to `suit_voice::synthesize(&root, &preset, &text)` in
`tauri::async_runtime::spawn_blocking`, then return the bytes via
`tauri::ipc::Response::new`. Register and scope the command to your app window.
On the frontend, play the result as a WAV Blob. If your app uses CSP, permit
`blob:` in `media-src` and revoke object URLs once you're done with them.
Do not accept the engine path from the webview.

This is a source package, not an installer. For distributing without Python,
build a signed sidecar per target architecture and use Tauri's
[external binary packaging](https://v2.tauri.app/develop/sidecar/).
Dependencies, voices, Python environments, and generated audio stay out of Git.

## Checks

```sh
cargo test --offline --manifest-path core/Cargo.toml
# After setup: exercise both actual voices through the Rust bridge.
cargo test --offline --manifest-path core/Cargo.toml -- --ignored
```

Upstream: [Kokoro voices](https://huggingface.co/hexgrad/Kokoro-82M/blob/main/VOICES.md),
[kokoro-onnx](https://github.com/thewh1teagle/kokoro-onnx), and
[ONNX Runtime privacy controls](https://github.com/microsoft/onnxruntime/blob/main/docs/Privacy.md).
Review upstream notices and your organization's approval requirements before
redistributing binaries, phonemizer components, or voice files.
