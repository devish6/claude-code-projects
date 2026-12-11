# Inject timeline + engine numbers into script/template.html -> composition/index.html
import json
t = json.load(open("script/timeline.json")); n = json.load(open("script/numbers.json"))
data = {"total": t["total"], "segs": [{k: s[k] for k in ("id", "start", "dur")} for s in t["segments"]],
        "chapters": t["chapters"], "N": n}
import os
W, H = (2160, 3840) if os.environ.get("ASPECT") == "9:16" else (3840, 2160)  # frame size for templates that use __W__/__H__
html = (open("script/template.html").read().replace("__DATA__", json.dumps(data)).replace("__TOTAL__", str(t["total"]))
        .replace("__W__", str(W)).replace("__H__", str(H)))
open("composition/index.html", "w").write(html)
print("built", t["total"])
