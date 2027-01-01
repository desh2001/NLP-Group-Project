# Local inference
```mermaid
flowchart TD
 Media --> Probe --> PCM --> VAD --> Whisper --> Normalize
 SRT_or_VTT --> Normalize
 Normalize --> Review --> Translation --> Layout --> Validation --> Export
```
FFmpeg maps the selected track to 16 kHz mono PCM16. Five-minute chunks cut near quiet boundaries and restore absolute timestamps. Whisper uses CPU int8 by default. VAD and word attribution are optional. Scores are model outputs, not calibrated accuracy. Inspect dialogue around chunk cuts.

Normalization preserves negation, repeated words and Unicode joiners. Regex flags possible names and numbers. Fifty draft phrase hints are displayed for review and never silently substituted. [Faster-Whisper](https://github.com/SYSTRAN/faster-whisper) supplies segments. The [NLLB translation interface](https://huggingface.co/docs/transformers/model_doc/nllb) uses eng_Latn and a forced sin_Sinh token with inference mode, beam search and per-job duplicate caching. Inputs over 512 tokens fail explicitly. Context mode requires a trained adapter.

Default layout wraps grapheme clusters at 40 per line, two lines per cue, targets 1–7 seconds and reserves 100 ms gaps. Overfull cues are split proportionally, not aligned by semantic phrases. Review warnings and verify timing by playback. A negative delay can make a cue impossible to place.
