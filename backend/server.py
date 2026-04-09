import json
import os
import time
from collections import deque
from http import HTTPStatus
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit

try:
    import psutil
except ImportError:  # Keeps server runnable even if psutil is missing.
    psutil = None

try:
    from .tts import preload_model, synthesize_with_details
except ImportError:  # Allows running as a script from the backend folder.
    from tts import preload_model, synthesize_with_details

ROOT_DIR = Path(__file__).resolve().parent.parent
FRONTEND_DIR = ROOT_DIR / "frontend"
OUTPUT_FILE = ROOT_DIR / "output.wav"


class RuntimeMetrics:
    def __init__(self):
        self.start_time = time.time()
        self.last_latency_ms = None
        self.latency_samples = deque(maxlen=50)
        self.synthesis_count = 0
        self.last_active_process_cpu_percent = None
        self.last_active_process_cpu_normalized_percent = None
        self.last_active_system_cpu_percent = None
        self.psutil_available = psutil is not None
        self.logical_cpu_count = 1
        self.process = None

        if self.psutil_available:
            self.process = psutil.Process(os.getpid())
            self.logical_cpu_count = max(psutil.cpu_count(logical=True) or 1, 1)
            # Prime CPU counters so the next calls return usable values.
            self.process.cpu_percent(interval=None)
            psutil.cpu_percent(interval=None)

    def record_synthesis(self, latency_ms: float):
        self.last_latency_ms = latency_ms
        self.latency_samples.append(latency_ms)
        self.synthesis_count += 1

    def snapshot(self) -> dict:
        avg_latency = (
            sum(self.latency_samples) / len(self.latency_samples) if self.latency_samples else None
        )
        data = {
            "psutil_available": self.psutil_available,
            "uptime_seconds": round(time.time() - self.start_time, 2),
            "synthesis_count": self.synthesis_count,
            "last_latency_ms": round(self.last_latency_ms, 2) if self.last_latency_ms is not None else None,
            "average_latency_ms": round(avg_latency, 2) if avg_latency is not None else None,
            "process_ram_mb": None,
            "process_cpu_percent": None,
            "process_cpu_normalized_percent": None,
            "last_active_process_cpu_percent": self.last_active_process_cpu_percent,
            "last_active_process_cpu_normalized_percent": self.last_active_process_cpu_normalized_percent,
            "system_cpu_percent": self.last_active_system_cpu_percent,
            "logical_cpu_count": self.logical_cpu_count,
        }

        if not self.psutil_available:
            return data

        process_cpu = self.process.cpu_percent(interval=None)
        system_cpu = psutil.cpu_percent(interval=None)
        process_cpu_normalized = process_cpu / self.logical_cpu_count
        if process_cpu > 0:
            self.last_active_process_cpu_percent = round(process_cpu, 2)
            self.last_active_process_cpu_normalized_percent = round(process_cpu_normalized, 2)
        if system_cpu > 0:
            self.last_active_system_cpu_percent = round(system_cpu, 2)
        data["process_ram_mb"] = round(self.process.memory_info().rss / (1024 * 1024), 2)
        data["process_cpu_percent"] = round(process_cpu, 2)
        data["process_cpu_normalized_percent"] = round(process_cpu_normalized, 2)
        data["system_cpu_percent"] = (
            round(system_cpu, 2) if system_cpu > 0 else self.last_active_system_cpu_percent
        )
        return data


METRICS = RuntimeMetrics()


class OfflineTTSHandler(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=os.fspath(FRONTEND_DIR), **kwargs)

    def _request_path(self):
        return urlsplit(self.path).path

    def do_POST(self):
        if self._request_path() != "/synthesize":
            self.send_error(HTTPStatus.NOT_FOUND, "Endpoint not found")
            return

        content_length = int(self.headers.get("Content-Length", "0"))
        raw_body = self.rfile.read(content_length)

        try:
            payload = json.loads(raw_body.decode("utf-8"))
        except json.JSONDecodeError:
            self._send_json(
                {"error": "Request body must be valid JSON."},
                status=HTTPStatus.BAD_REQUEST,
            )
            return

        text = str(payload.get("text", "")).strip()
        lang = str(payload.get("lang", "auto")).strip() or "auto"
        if not text:
            self._send_json(
                {"error": "Please enter some text to synthesize."},
                status=HTTPStatus.BAD_REQUEST,
            )
            return

        try:
            # One browser request maps to one local synthesis call and one WAV refresh.
            synth_start = time.perf_counter()
            result = synthesize_with_details(text, lang)
            latency_ms = (time.perf_counter() - synth_start) * 1000
            METRICS.record_synthesis(latency_ms)
        except Exception as exc:  # pragma: no cover - defensive server response
            self._send_json(
                {"error": f"Synthesis failed: {exc}"},
                status=HTTPStatus.INTERNAL_SERVER_ERROR,
            )
            return

        self._send_json(
            {
                "input_text": result["input_text"],
                "detected_language": result["detected_language"],
                "latency_ms": round(latency_ms, 2),
                "audio_url": "/output.wav",
            }
        )

    def do_GET(self):
        if self._request_path() == "/metrics":
            self._send_json(METRICS.snapshot())
            return
        if self._request_path() == "/output.wav":
            if not OUTPUT_FILE.exists():
                self.send_error(HTTPStatus.NOT_FOUND, "No audio generated yet")
                return
            return super().do_GET()
        return super().do_GET()

    def translate_path(self, path):
        if urlsplit(path).path == "/output.wav":
            return os.fspath(OUTPUT_FILE)
        return super().translate_path(path)

    def _send_json(self, payload, status=HTTPStatus.OK):
        encoded = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(encoded)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(encoded)


def run(host="127.0.0.1", port=8000):
    # Startup preloading is the trick that makes the first interactive request fast.
    preload_start = time.perf_counter()
    preload_model()
    preload_elapsed = time.perf_counter() - preload_start
    server = ThreadingHTTPServer((host, port), OfflineTTSHandler)
    print(f"Offline TTS server running at http://{host}:{port}")
    print(f"Voices preloaded in {preload_elapsed:.2f}s")
    server.serve_forever()


if __name__ == "__main__":
    host = os.getenv("HOST", "0.0.0.0")
    port = int(os.getenv("PORT", "8000"))
    run(host=host, port=port)
