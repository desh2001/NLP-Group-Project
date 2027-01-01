# Experiments
```mermaid
flowchart LR
 Pairs --> Split --> Train --> Tokens --> LoRA --> Validate --> BestAdapter
 Split --> HeldOut
```
From backend, activate the uv environment, install the baseline weights, then run the following commands. The synthetic dataset and CPU configuration are defaults. Use a separate STORAGE directory for each experiment to avoid collisions. The code refuses an existing adapter directory. Retain failed attempts for diagnosis.

```sh
uv sync --frozen --extra ai --extra research
python -m app.research prepare
python -m app.research train --model B
python -m app.research train --model C
```

For reviewed data append --csv ../machine-learning/data/reviewed.csv to every command. For CUDA supply --config ../machine-learning/gpu.json with a CUDA-enabled torch build. The locked local environment targets CPU. Seven notebooks in machine-learning/notebooks provide a Colab workflow. Upload only material permitted in that environment. Use the same runtime, restart after dependency changes if necessary and save checkpoints before shutdown.

Both B and C train rank-8 q_proj and v_proj LoRA adapters, seed 42, AdamW at 2e-5, padding labels -100. Inputs over 256 or targets over 128 tokens fail. Validation loss selects checkpoints. Two stale epochs trigger stopping. B uses one line and C uses previous/current/next sections with up to two neighbors on either side. Only the current target is supervised. The API and worker read STORAGE/models/B and C. Restart workers after changing weights. Do not deploy smoke adapters as research models.
