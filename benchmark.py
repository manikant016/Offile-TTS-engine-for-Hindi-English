from __future__ import annotations

import json
import statistics
import time
from pathlib import Path

import psutil

from backend.inference import TTSModel


def bytes_to_mb(size_in_bytes: int) -> float:
    return round(size_in_bytes / (1024 * 1024), 2)


def file_size_mb(path: Path) -> float:
    return bytes_to_mb(path.stat().st_size)


def run_benchmark() -> dict:
    project_root = Path(__file__).resolve().parent
    process = psutil.Process()

    model = TTSModel()
    preload_start = time.perf_counter()
    model.preload()
    model.warmup()
    preload_seconds = time.perf_counter() - preload_start

    rss_after_preload_mb = bytes_to_mb(process.memory_info().rss)

    sentences = [
        {"text": "Hello, this is a quick latency benchmark sentence.", "lang": "en"},
        {"text": "Offline text to speech should run without internet.", "lang": "en"},
        {"text": "The model should respond fast on a CPU only laptop.", "lang": "en"},
        {"text": "We are measuring average first audio response time.", "lang": "en"},
        {"text": "This prototype is optimized for clarity and speed.", "lang": "en"},
        {"text": "\u0928\u092e\u0938\u094d\u0924\u0947, \u092f\u0939 \u0932\u0947\u091f\u0947\u0902\u0938\u0940 \u091f\u0947\u0938\u094d\u091f \u0915\u0947 \u0932\u093f\u090f \u0935\u093e\u0915\u094d\u092f \u0939\u0948\u0964", "lang": "hi"},
        {"text": "\u092f\u0939 \u091f\u0940\u091f\u0940\u090f\u0938 \u0907\u0902\u091c\u093f\u0928 \u092a\u0942\u0930\u0940 \u0924\u0930\u0939 \u0911\u092b\u0932\u093e\u0907\u0928 \u091a\u0932\u0924\u093e \u0939\u0948\u0964", "lang": "hi"},
        {"text": "\u0939\u092e \u0938\u093f\u0930\u094d\u092b \u0938\u0940\u092a\u0940\u092f\u0942 \u092a\u0930 \u092a\u094d\u0930\u0926\u0930\u094d\u0936\u0928 \u092e\u093e\u092a \u0930\u0939\u0947 \u0939\u0948\u0902\u0964", "lang": "hi"},
        {"text": "\u092e\u0949\u0921\u0932 \u0915\u093e \u0930\u093f\u0938\u094d\u092a\u0949\u0928\u094d\u0938 \u0938\u092e\u092f \u0915\u092e \u0930\u0916\u0928\u093e \u0939\u092e\u093e\u0930\u093e \u0932\u0915\u094d\u0937\u094d\u092f \u0939\u0948\u0964", "lang": "hi"},
        {"text": "\u092f\u0939 \u091f\u0947\u0938\u094d\u091f \u0926\u0938 \u0935\u093e\u0915\u094d\u092f\u094b\u0902 \u0915\u0947 \u0914\u0938\u0924 \u0938\u092e\u092f \u0915\u094b \u0926\u0930\u094d\u0936\u093e\u0924\u093e \u0939\u0948\u0964", "lang": "hi"},
    ]

    latencies_ms = []
    cpu_percents = []
    peak_rss_bytes = process.memory_info().rss
    logical_cpus = max(psutil.cpu_count(logical=True) or 1, 1)

    for sample in sentences:
        process.cpu_percent(interval=None)
        start = time.perf_counter()
        model.synthesize(sample["text"], sample["lang"])
        elapsed_ms = (time.perf_counter() - start) * 1000
        latencies_ms.append(elapsed_ms)

        cpu_percents.append(process.cpu_percent(interval=None))
        peak_rss_bytes = max(peak_rss_bytes, process.memory_info().rss)

    output_file = project_root / "performance_metrics.json"
    report = {
        "machine_profile": "Local benchmark machine (CPU-only run)",
        "voices": {
            "english_model": "en_US-lessac-low.onnx",
            "hindi_model": "hi_IN-rohan-medium.onnx",
        },
        "model_size_mb": {
            "english": file_size_mb(
                project_root / "en" / "en_US" / "lessac" / "low" / "en_US-lessac-low.onnx"
            ),
            "hindi": file_size_mb(
                project_root / "hi" / "hi_IN" / "rohan" / "medium" / "hi_IN-rohan-medium.onnx"
            ),
        },
        "preload_seconds": round(preload_seconds, 3),
        "ram_usage_mb": {
            "rss_after_preload": round(rss_after_preload_mb, 2),
            "peak_rss_during_10_sentences": round(bytes_to_mb(peak_rss_bytes), 2),
        },
        "cpu_usage_percent": {
            "average_process_cpu_percent": round(statistics.mean(cpu_percents), 2),
            "peak_process_cpu_percent": round(max(cpu_percents), 2),
            "logical_cpu_count": logical_cpus,
            "average_normalized_percent": round(statistics.mean(cpu_percents) / logical_cpus, 2),
            "peak_normalized_percent": round(max(cpu_percents) / logical_cpus, 2),
        },
        "latency_ms": {
            "average_first_audio_time_10_sentences": round(statistics.mean(latencies_ms), 2),
            "min": round(min(latencies_ms), 2),
            "max": round(max(latencies_ms), 2),
            "all_values": [round(value, 2) for value in latencies_ms],
        },
    }

    report["model_size_mb"]["combined"] = round(
        report["model_size_mb"]["english"] + report["model_size_mb"]["hindi"], 2
    )

    output_file.write_text(json.dumps(report, indent=2), encoding="utf-8")
    return report


if __name__ == "__main__":
    metrics = run_benchmark()
    print(json.dumps(metrics, indent=2))
