# Evaluation
```mermaid
flowchart LR
 Test --> A
 Test --> B
 Test --> C
 A --> Reports
 B --> Reports
 C --> Reports
 Reports --> Review
```

Run from backend with the same dataset and storage as training.

```sh
python -m app.research evaluate --model A
python -m app.research evaluate --model B
python -m app.research evaluate --model C
python -m app.research plot
```

Each report includes corpus SacreBLEU (intl, effective order), chrF, elapsed generation time, throughput and references with hypotheses. Select report.json files in Research Lab to compare the same test ID. Keep reports private. The speech_scores helper computes WER and CER. timing expects prealigned cues and measures index-paired start and end errors, missing fraction and overlaps. Do not use index pairing when alignment is unknown. The CLI does not calculate those additional metrics from the translation CSV. No measurements are bundled.
