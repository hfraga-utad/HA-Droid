//! Ein gesprochener Satz rein, eine Zeile Text raus.
//!
//!     tinyasr-cli MODELL.tzf VAD.onnx SPRACHE < ton.pcm     (16 kHz, 16 Bit, mono, höchstens 60 s)
//!
//! Läuft pro Frage einmal: So liegt das Modell nur im Speicher, solange es gebraucht wird.

use std::error::Error;
use std::io::{stdin, Read};
use tinyasr::{Models, Transcription, DEFAULT_BEAM};

const MAX_BYTES: u64 = 60 * 16_000 * 2;

fn main() -> Result<(), Box<dyn Error>> {
    let mut args = std::env::args().skip(1);
    let (Some(model), Some(vad), Some(lang)) = (args.next(), args.next(), args.next()) else {
        return Err("Aufruf: tinyasr-cli MODELL VAD SPRACHE < ton.pcm".into());
    };

    let mut raw = Vec::new();
    stdin().take(MAX_BYTES).read_to_end(&mut raw)?;
    let samples: Vec<f32> = raw.chunks_exact(2).map(|s| f32::from(i16::from_le_bytes([s[0], s[1]])) / 32768.0).collect();

    let models = Models::load_file(model, vad)?;
    let mut heard = Transcription::new(&models, &lang, DEFAULT_BEAM)?;
    heard.push(&samples);
    heard.finish();

    let text = heard.flatten().fold(String::new(), |line, word| {
        let gap = if line.is_empty() || word.join { "" } else { " " };
        line + gap + &word.text
    });
    println!("{}", text.trim());
    Ok(())
}
