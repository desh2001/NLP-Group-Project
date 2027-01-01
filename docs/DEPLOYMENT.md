# Local deployment
From the root run `docker compose up --build` or use scripts/start.ps1 or sh scripts/start.sh. Run `docker compose exec worker python -m app.cli install --whisper small.en` once. Follow worker logs with `docker compose logs -f worker`. Stop with `docker compose down` to retain volumes. PostgreSQL and Redis have no published ports. The browser uses localhost:5173. API and Swagger are on localhost:8000.

For NVIDIA Container Toolkit hosts the optional command is `docker compose -f docker-compose.yml -f compose.gpu.yml up --build`. This path needs compatible drivers and cuBLAS/cuDNN libraries. Verify both PyTorch and CTranslate2 on the target machine before selecting CUDA. CPU is the tested speech path.

This is a local development stack. Before network deployment replace development secrets, enforce TLS and HTTPS=1, set request body limits before multipart parsing, add rate limits, job recovery, quotas and storage retention. Isolate untrusted media processing. Avoid serving the Vite development server publicly. Configure backups, monitor disk use, and restrict access to research data.
