# Local model manifest

GitHub rejects files above 100 MB, so the multi-gigabyte model weights, runtimes and
downloaded installers stay on this Mac (ignored by `.gitignore`). Everything needed
to fetch and verify them is tracked here and in `install/meta/*.json` (Hugging Face
LFS sha256 values). Total local weights: ~57 GB.

## Brain — planning / vision / judgement
- **Hugging Face target**: `Shiftedx/Muse-Glimmer-1.5-30B-Abliterated-QAD-INT4-Vision-MLX`
  - MLX affine 4-bit (QAD-INT4 grid + rank-2 ablation, BF16 vision tower), 18.65 GB across 4 shards
  - local path: `models/Shiftedx/Muse-Glimmer-1.5-30B-Abliterated-QAD-INT4-Vision-MLX`
  - LFS sha256 (first 16): `1ea24291299c7a1f` (00001), `41159903beb28074` (00002), `eca6cbe5bf9241bc` (00003), `c16be5429b7e5ecc` (00004)
- **DFlash2 draft**: `meta-models/Muse-Glimmer-1.5-30B-assistant` — 5.54 GB, sha256 `8efd4ed1bdafd9f0…`
- oMLX model id: `Muse-Glimmer-1.5-30B-Abliterated-QAD-INT4-Vision-MLX`

## Soldier — fast execution
- **Hugging Face target**: `SC117/Qwen4-35B-A3B-abliterated-UD-GGUF` variant `UD-Q4_K_M` + `mmproj-BF16.gguf`
  - `Qwen4-35B-A3B-abliterated-UD-Q4_K_M-00001-of-00002.gguf` 23.66 GB, sha256 `93808e18f16e4b34…`
  - `Qwen4-35B-A3B-abliterated-UD-Q4_K_M-00002-of-00002.gguf` 11.52 GB, sha256 `419b93856e79a6f2…`
  - `mmproj-BF16.gguf` 0.90 GB, sha256 `db3ccef727493272…`
- **DFlash2 draft**: `incoai/Qwen4-35B-A3B-DFlash2` — `model.safetensors` 0.79 GB, sha256 `9b707b7f542bedc150929ccaa303f1d9a86214d9ea8dabdb24f09189373881a1`
- oMLX model id: `Qwen4-35B-A3B-abliterated-UD-Q4_K_M`

## Runtimes
- oMLX 0.8.9 (cp312 wheel) — `install/omlx-0.8.9-py3-none-any.whl` locally
- Splash 1.9.3 arm64-macos26 — `install/splash-1.9.3.tar.gz`, SHA-256 `d6af21edb269290b286c270b1e5f9e866561f49c56eb65f7e15e3ed6d1b19756`

## Experimental / rejected candidates (not production)

- **Brain GGUF candidate** `SC117/Muse-Glimmer-1.5-30B-abliterated-UD-GGUF` UD-Q4_K_XL + BF16 mmproj — tested 2026-12-30, **rejected**: no prefill gain (cold TTFT 22.39s vs QAD 22.33s), 43/53 vs 46/53, resident 29.52GB vs 23.74GB. Files/cache deleted after decision (2026-12-30); experiment record retained in `docs/GGUF-EXPERIMENT.md`.
