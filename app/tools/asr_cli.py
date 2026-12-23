import sys
import json
import librosa
import openvino_genai as ov_genai

MODEL_DIR = r"D:\CHB\qwen3-asr-paloik"
CACHE_DIR = r"D:\CHB\ov_cache"


def main():
    if len(sys.argv) < 2:
        print(json.dumps({"error": "missing audio path"}))
        sys.exit(1)

    audio_path = sys.argv[1]
    print("正在 CPU 上加载 ASR 流水线...", file=sys.stderr)

    audio, _ = librosa.load(audio_path, sr=16000, mono=True)
    pipe = ov_genai.ASRPipeline(MODEL_DIR, "CPU", CACHE_DIR=CACHE_DIR)
    print("流水线已就绪。", file=sys.stderr)

    config = pipe.get_generation_config()
    config.language = "Chinese"
    config.max_new_tokens = 512

    result = pipe.generate(audio.tolist(), config)
    text = result.texts[0] if result.texts else ""
    print(json.dumps({"text": text}, ensure_ascii=False))


if __name__ == "__main__":
    main()