# Voice E (owner 2026-12-11): Chatterbox (MIT) + demo0001 reference, run straight through mlx-audio with exaggeration 0.5.
# VoiceStudio's /v1/audio/speech hard-sets exaggeration 0.1, which the owner heard as "too sharp and robotic".
# Same SAY map as tts.py. Run with VoiceStudio's venv (it has mlx-audio and the cached Chatterbox-TTS-4bit weights):
#   "$HOME/Library/Application Support/VoiceStudio/runtime/project/.venv/bin/python" script/tts_direct.py [ids...]
# Then trim.py with TEMPO=1.04 WARM=1 (the tone chain the owner picked with E).
import json, sys, pathlib, numpy as np, soundfile as sf
import mlx.core as mx
from mlx_audio.tts.utils import load_model
here = pathlib.Path(__file__).parent
REF = str(pathlib.Path.home() / "Library/Application Support/OmniVoice/voices/demo0001.wav")
EXAG, CFG, TEMP = 0.5, 0.5, 0.8
SAY = {"Bhagyank": "Bhaagyaank", "Moolank": "Moolahnk", "Vedic": "Vaydhick",
       "2027": "twenty twenty-seven", "2026": "twenty twenty-six", "LIVE50": "Live fifty", "numevix": "Numvix"}
if __name__ == "__main__":
    want = set(sys.argv[1:]); m = load_model("mlx-community/Chatterbox-TTS-4bit")
    (here.parent / "vo").mkdir(exist_ok=True)
    for i, s in enumerate(json.load(open(here / "segments.json"))):
        if want and s["id"] not in want: continue
        t = s["text"]
        for k, v in SAY.items(): t = t.replace(k, v)
        mx.random.seed(s.get("seed", 7 + i))  # a line can carry its own "seed" to re-roll a slip
        a = np.concatenate([np.array(r.audio) for r in m.generate(text=t, ref_audio=REF, exaggeration=EXAG, cfg_weight=CFG, temperature=TEMP, verbose=False)])
        sf.write(here.parent / "vo" / f"{s['id']}.wav", a, m.sample_rate); print(s["id"], flush=True)
