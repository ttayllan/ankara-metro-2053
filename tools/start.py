"""Fills the working folder from the repository, to start a round of changes."""
import os, shutil
from paths import REPO, WORK
import website
os.makedirs(WORK, exist_ok=True); skip = shutil.ignore_patterns("__pycache__", "*.so")
for lang, out in website.OUT.items():
    t = website.from_site(open(REPO + out, encoding="utf-8").read(), lang)
    for f in (f"old-{lang}.html", f"{lang}1.html", f"page-{lang}.html"): open(WORK + f, "w", encoding="utf-8").write(t)
for a, b in (("model", "m0"), ("model", "model"), ("map", "site")): shutil.rmtree(WORK + b, ignore_errors=True); shutil.copytree(REPO + a, WORK + b, ignore=skip)
print("ready:", WORK)
