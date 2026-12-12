"""Local TTS sidecar. UTF-8 on stdin; writes PCM WAV to stdout or a file."""
import argparse
import io
import os
import sys
from contextlib import redirect_stdout
from pathlib import Path

os.environ["ORT_DISABLE_TELEMETRY"] = "1"
PRESETS = {
    "jarvis": ("bm_george", "bm_fable", 0.96),
    "friday": ("bf_emma", "bf_isabella", 1.00),
}

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("preset", choices=PRESETS)
    inputs = parser.add_mutually_exclusive_group()
    inputs.add_argument("--text", help="Short text; use stdin for private text.")
    inputs.add_argument("--input", type=Path, help="Read a UTF-8 file.")
    parser.add_argument("--output", type=Path, help="Write WAV here rather than to stdout.")
    args = parser.parse_args()
    if args.text is not None:
        text = args.text.encode("utf-8")
    elif args.input:
        with args.input.open("rb") as source:
            text = source.read(4001)
    else:
        text = sys.stdin.buffer.read(4001)
    text = text.decode("utf-8-sig") if len(text) <= 4000 else ""
    if not text.strip():
        parser.error("Provide between 1 and 4000 UTF-8 bytes of speech text.")
    if args.output and args.output.suffix.lower() != ".wav":
        parser.error("--output must specify a .wav file.")

    primary, secondary, speed = PRESETS[args.preset]
    root = Path(__file__).resolve().parent / "assets"
    with redirect_stdout(sys.stderr):
        import onnxruntime
        onnxruntime.disable_telemetry_events()
        import soundfile
        from kokoro_onnx import Kokoro
        engine = Kokoro(str(root / "kokoro-v1.0.onnx"), str(root / "voices-v1.0.bin"))
        blend = .80 * engine.get_voice_style(primary) + .20 * engine.get_voice_style(secondary)
        samples, rate = engine.create(
            text.strip(), voice=blend, speed=speed, lang="en-gb",
            sentence_pause=.29, clause_pause=.08,
        )
        if len(samples) == 0:
            raise ValueError("No speech was generated.")
        output = io.BytesIO()
        soundfile.write(output, samples, rate, format="WAV", subtype="PCM_16")
    if args.output:
        with args.output.open("xb") as file:
            file.write(output.getbuffer())
    else:
        sys.stdout.buffer.write(output.getbuffer())

if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, ImportError) as exc:
        sys.exit(f"Suit Voice: {exc}")
