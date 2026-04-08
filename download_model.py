from huggingface_hub import hf_hub_download

VOICE_FILES = [
    "en/en_US/lessac/low/en_US-lessac-low.onnx",
    "en/en_US/lessac/low/en_US-lessac-low.onnx.json",
    "hi/hi_IN/rohan/medium/hi_IN-rohan-medium.onnx",
    "hi/hi_IN/rohan/medium/hi_IN-rohan-medium.onnx.json",
]


for filename in VOICE_FILES:
    path = hf_hub_download(
        repo_id="rhasspy/piper-voices",
        filename=filename,
        repo_type="model",
        local_dir=".",
    )
    print(f"Downloaded: {path}")
