# Trim edge silence from each raw VO line and speed it up 8% (pitch kept). Runs before timeline.py, which reads vo/trim/.
import json, os, subprocess
TEMPO = float(os.environ.get("TEMPO", 1.08))  # reels with voice E: 1.04
# WARM=1: voice E's tone chain (owner 2026-12-11: A was "too sharp and robotic") — softer highs, de-ess, body, faint room
WARM = (",highpass=f=70,equalizer=f=220:t=q:w=1:g=1.5,equalizer=f=3200:t=q:w=1.2:g=-2,deesser=i=0.4,highshelf=f=7000:g=-3.5,"
        "acompressor=threshold=-20dB:ratio=2:attack=15:release=200,aecho=0.9:0.6:28:0.08")
os.makedirs("vo/trim", exist_ok=True)  # owner 10-30: "a tad faster so the audience stays"
for s in json.load(open("script/segments.json")):
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", f"vo/{s['id']}.wav", "-af",
                    "silenceremove=start_periods=1:start_threshold=-45dB:start_silence=0.05,areverse,"
                    "silenceremove=start_periods=1:start_threshold=-45dB:start_silence=0.08,areverse,"
                    f"atempo={TEMPO},aresample=48000" + (WARM if os.environ.get("WARM") else ""), "-ac", "1", f"vo/trim/{s['id']}.wav"], check=True)
print("trimmed at", TEMPO)
