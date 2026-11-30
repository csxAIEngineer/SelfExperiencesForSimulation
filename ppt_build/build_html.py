# -*- coding: utf-8 -*-
"""Inline illustration assets as base64 data URIs into a single portable HTML report."""
import base64, os, re

HERE = os.path.dirname(os.path.abspath(__file__))
ASSETS = os.path.join(HERE, "assets")
TPL = os.path.join(HERE, "report_template.html")
OUT = os.path.join(os.path.dirname(HERE), "数字孪生实验总结-Twin2K.html")

html = open(TPL, encoding="utf-8").read()
used = set(re.findall(r"\{\{IMG:([a-z0-9_]+\.png)\}\}", html))
for name in sorted(used):
    data = open(os.path.join(ASSETS, name), "rb").read()
    uri = "data:image/png;base64," + base64.b64encode(data).decode()
    html = html.replace("{{IMG:%s}}" % name, uri)
left = re.findall(r"\{\{IMG:[^}]+\}\}", html)
assert not left, left
open(OUT, "w", encoding="utf-8").write(html)
print("saved", OUT, "%.2f MB" % (os.path.getsize(OUT) / 1e6), "| images inlined:", len(used))