# Performance Report

This report documents the measured performance of the offline CPU-only prototype.

## Test Environment

- Execution mode: Offline, CPU-only
- Benchmark command:
  - `.\venv\Scripts\python.exe .\benchmark.py`
- Metric source:
  - Auto-generated JSON at `performance_metrics.json`
- Notes:
  - CPU process percentages can exceed 100% on multi-core machines.
  - Normalized CPU values divide process CPU by logical CPU count.

## Measured Results

- Model size:
  - English (`en_US-lessac-low.onnx`): `60.27 MB`
  - Hindi (`hi_IN-rohan-medium.onnx`): `60.03 MB`
  - Combined: `120.30 MB`
- RAM usage:
  - RSS after preload: `236.85 MB`
  - Peak RSS during 10-sentence benchmark: `362.39 MB`
- CPU usage:
  - Average process CPU: `406.11%`
  - Peak process CPU: `535.70%`
  - Logical CPU count: `8`
  - Average normalized CPU: `50.76%`
  - Peak normalized CPU: `66.96%`
- Latency benchmark (average first-audio time over 10 sentences):
  - Average: `190.12 ms`
  - Min: `128.68 ms`
  - Max: `286.33 ms`
  - Per-sentence values (ms):
    - `143.97, 128.68, 152.94, 185.44, 133.66, 236.77, 235.51, 179.86, 218.03, 286.33`
- Startup preload time:
  - `2.45 s`

## Benchmark Method

1. Load both ONNX voices.
2. Run model warmup once.
3. Synthesize 10 fixed sentences (5 English + 5 Hindi).
4. Measure per-sentence synthesis time as first-audio latency.
5. Track process RSS memory and CPU percent through the run.
