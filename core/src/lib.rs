use std::{
    io::Write,
    path::Path,
    process::{Command, Stdio},
    sync::Mutex,
};

pub const MAX_TEXT_BYTES: usize = 4_000;
static SYNTHESIS: Mutex<()> = Mutex::new(());

pub fn synthesize(root: &Path, voice: &str, text: &str) -> Result<Vec<u8>, String> {
    if !matches!(voice, "jarvis" | "friday") {
        return Err("Unknown voice preset.".into());
    }
    if text.trim().is_empty() || text.len() > MAX_TEXT_BYTES {
        return Err(format!(
            "Enter between 1 and {MAX_TEXT_BYTES} bytes of text."
        ));
    }
    let executable = if cfg!(windows) {
        ".venv/Scripts/python.exe"
    } else {
        ".venv/bin/python"
    };
    let python = root.join(executable);
    let script = root.join("engine.py");
    if !python.is_file()
        || !script.is_file()
        || !root.join("assets/kokoro-v1.0.onnx").is_file()
        || !root.join("assets/voices-v1.0.bin").is_file()
    {
        return Err("Voice engine not set up. Run setup.py in your Suit Voice checkout.".into());
    }
    let _guard = SYNTHESIS
        .try_lock()
        .map_err(|_| "Speech synthesis is already running.")?;
    let mut child = Command::new(python)
        .arg(script)
        .arg(voice)
        .env("ORT_DISABLE_TELEMETRY", "1")
        .stdin(Stdio::piped())
        .stdout(Stdio::piped())
        .stderr(Stdio::null())
        .spawn()
        .map_err(|_| "Could not start the local voice engine.")?;
    let sent = child
        .stdin
        .take()
        .ok_or("Could not open the local voice engine input.")?
        .write_all(text.as_bytes());
    if sent.is_err() {
        let _ = child.kill();
        let _ = child.wait();
        return Err("The local voice engine did not accept text.".into());
    }
    let result = child
        .wait_with_output()
        .map_err(|_| "Could not read local speech output.")?;
    if !result.status.success()
        || result.stdout.len() < 44
        || &result.stdout[..4] != b"RIFF"
        || &result.stdout[8..12] != b"WAVE"
    {
        return Err(
            "The voice engine could not generate WAV audio. Run its smoke test in the README."
                .into(),
        );
    }
    Ok(result.stdout)
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    #[ignore = "requires initialized local voice assets"]
    fn produces_distinct_wav_for_both_presets() {
        let root = Path::new(env!("CARGO_MANIFEST_DIR")).parent().unwrap();
        let text = "The work log is ready for review.";
        let jarvis = synthesize(root, "jarvis", text).unwrap();
        let friday = synthesize(root, "friday", text).unwrap();
        assert!(jarvis.len() > 48_000);
        assert!(friday.len() > 48_000);
        assert_ne!(jarvis, friday);
    }

    #[test]
    fn refuses_invalid_inputs_before_process_launch() {
        let root = Path::new("nonexistent");
        assert!(synthesize(root, "other", "Hello")
            .unwrap_err()
            .contains("Unknown"));
        assert!(synthesize(root, "jarvis", " ")
            .unwrap_err()
            .contains("between"));
        assert!(synthesize(root, "jarvis", &"x".repeat(MAX_TEXT_BYTES + 1)).is_err());
        assert!(synthesize(root, "friday", "Hello")
            .unwrap_err()
            .contains("not set up"));
    }
}
