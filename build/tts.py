import sys, os, json
sys.path.insert(0, os.path.dirname(__file__))
import numpy as np, soundfile as sf
from kokoro_onnx import Kokoro
from script import SCENES

VOICE = sys.argv[1] if len(sys.argv) > 1 else "bm_george"
SPEED = float(sys.argv[2]) if len(sys.argv) > 2 else 0.93
k = Kokoro(os.path.join(KD, "kokoro-v1.0.onnx"), os.path.join(KD, "voices-v1.0.bin"))
BASE = os.path.dirname(os.path.abspath(__file__))
A = os.path.join(BASE, "audio")
KD = os.environ.get("KOKORO_DIR", os.path.expanduser("~/kokoro"))
timing = {}
TARGET = 0.10  # target RMS (linear) per sentence for even level
for key, sents in SCENES:
    items = []
    for i, (cap, tts) in enumerate(sents):
        x, sr = k.create(tts, voice=VOICE, speed=SPEED, lang="en-gb")
        x = np.asarray(x, dtype=np.float32)
        # trim leading/trailing near-silence, keep a short natural margin
        thr = 0.01 * np.max(np.abs(x))
        idx = np.where(np.abs(x) > thr)[0]
        a, b = max(0, idx[0] - int(0.05 * sr)), min(len(x), idx[-1] + int(0.12 * sr))
        x = x[a:b]
        rms = float(np.sqrt(np.mean(x ** 2)))
        x = x * (TARGET / rms)
        x = np.clip(x, -0.97, 0.97)
        p = f"{A}/{key}_{i}.wav"
        sf.write(p, x, sr, subtype="PCM_16")
        items.append({"cap": cap, "wav": os.path.basename(p), "dur": len(x) / sr, "sr": sr})
    timing[key] = items
    print(key, round(sum(i["dur"] for i in items), 1))
json.dump(timing, open(f"{A}/timing.json", "w"), indent=1)
print("total speech", round(sum(i["dur"] for v in timing.values() for i in v), 1), "sr", sr)
