# EdgeVoice Offline TTS (English + Hindi)

EdgeVoice is a lightweight offline text-to-speech prototype built for CPU-only laptops.  
It uses local ONNX voices (Piper) and does not call any hosted speech API at runtime.

## Submission Checklist Mapping

- Offline on standard laptop (CPU-only): Yes
- English + one Indian language: Yes (English + Hindi)
- Setup instructions: Included below
- Model download link: Included below
- Inference run instructions: Included below
- Performance report (RAM, CPU, model size, latency over 10 sentences): Included in `PERFORMANCE_REPORT.md`
- Bonus browser execution: Included (`frontend/index.html` served locally)

## Model Source

Models are from `rhasspy/piper-voices`:

- Repository: https://huggingface.co/rhasspy/piper-voices
- English voice: `en_US-lessac-low`
- Hindi voice: `hi_IN-rohan-medium`

## Project Structure

```text
backend/
  inference.py
  phoneme.py
  server.py
  tts.py
frontend/
  index.html
en/
  en_US/lessac/low/...
hi/
  hi_IN/rohan/medium/...
download_model.py
benchmark.py
performance_metrics.json
PERFORMANCE_REPORT.md
requirements.txt
README.md
```

## Setup (Windows PowerShell)

1. Create virtual environment:

```powershell
python -m venv venv
```

2. Activate:

```powershell
.\venv\Scripts\activate
```

3. Install dependencies:

```powershell
pip install -r requirements.txt
```

4. Download voice models (if not already present):

```powershell
.\venv\Scripts\python.exe .\download_model.py
```

## Run Inference

Start local server:

```powershell
.\venv\Scripts\python.exe .\backend\server.py
```

Open UI in browser:

```text
http://127.0.0.1:8000
```

Type text, choose language (or auto), and click **Generate Audio**.

## Offline Behavior

- Runtime inference is fully local.
- ONNX models are loaded from local `en/` and `hi/` directories.
- No cloud dependency is required after model files are available.

## Performance Report

Detailed measured metrics are in:

- `PERFORMANCE_REPORT.md`
- Raw metrics JSON: `performance_metrics.json`

To re-run benchmark:

```powershell
.\venv\Scripts\python.exe .\benchmark.py
```

This computes:

- model size (MB)
- RAM usage (RSS)
- CPU usage (process and normalized)
- average first-audio latency over 10 sentences

## Notes for Judges

- Designed for CPU-only execution.
- Combined ONNX model size is well below 500 MB.
- Browser-based execution is included as a local demo interface (bonus criterion).

## Deploy Online (Render)

1. Push this repository to GitHub.
2. Go to `https://render.com` and create a new **Web Service** from your GitHub repo.
3. Render will detect `render.yaml` automatically. If asked manually:
   - Build command: `pip install -r requirements.txt`
   - Start command: `python backend/server.py`
4. Deploy and open the generated public URL.
5. Use that URL as your online demo link.

Notes:

- The app is configured for cloud runtime via `HOST`/`PORT` environment variables.
- First request can be slower due to ONNX model preload.
- If free tier memory is insufficient, switch to a higher memory plan.

## Performance Summary (Quick View)

- Model size:
  - English: `60.27 MB`
  - Hindi: `60.03 MB`
  - Combined: `120.30 MB`
- RAM usage (RSS):
  - After preload: `236.85 MB`
  - Peak during benchmark: `362.39 MB`
- CPU usage:
  - Average normalized CPU: `50.76%` (8 logical CPUs)
  - Peak normalized CPU: `66.96%`
- Latency benchmark (10 sentences):
  - Average first-audio time: `190.12 ms`
  - Min/Max: `128.68 ms` / `286.33 ms`

Full details and raw values are in:

- `PERFORMANCE_REPORT.md`
- `performance_metrics.json`
