try:
    from .inference import TTSModel
except ImportError:  # Allows running as a script from the backend folder.
    from inference import TTSModel

model = None


def get_model():
    global model
    if model is None:
        # The model object owns the loaded ONNX voices and shared output path.
        model = TTSModel()
    return model


def preload_model():
    # Called once at server startup so the browser gets near-instant first synthesis.
    tts_model = get_model()
    tts_model.preload()
    tts_model.warmup()
    return tts_model


def synthesize_with_details(text, lang="auto"):
    model = get_model()
    output_file, detected_language = model.synthesize(text, lang)
    return {
        "input_text": text,
        "detected_language": detected_language,
        "output_file": output_file,
    }
