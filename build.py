#!/usr/bin/env python3
"""Writes media_whatsapp_arabybot.yaml: media.yaml with webhook.js inside it. With --check it only compares."""
import pathlib
import sys

here = pathlib.Path(__file__).resolve().parent
script = (here / "webhook.js").read_text(encoding="utf-8").rstrip("\n").split("\n")
media = (here / "media.yaml").read_text(encoding="utf-8")
assert media.count("        @webhook.js\n") == 1
built = media.replace("        @webhook.js\n", "".join(("        " + line).rstrip() + "\n" for line in script))
target = here / "media_whatsapp_arabybot.yaml"

if "--check" in sys.argv:
    sys.exit(0 if target.read_text(encoding="utf-8") == built else "Run build.py: the media type is not up to date.")
target.write_text(built, encoding="utf-8")
