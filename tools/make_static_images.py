"""Regenerate the illustrated hero / about / placeholder images in static/img."""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from PIL import Image
from cafe.imagegen import scene

out = os.path.join(os.path.dirname(__file__), "..", "static", "img")
os.makedirs(out, exist_ok=True)
hero = scene("hot-coffee", "hero", cx=560, cy=300, dark=True, label=False).resize((1600, 1200), Image.LANCZOS)
hero.save(os.path.join(out, "hero.jpg"), quality=82)
scene("cold-coffee", "about1", cx=400, cy=290, label=False).save(os.path.join(out, "about-1.jpg"), quality=85)
scene("desserts", "about2", cx=400, cy=290, label=False).save(os.path.join(out, "about-2.jpg"), quality=85)
scene("burgers", "Coming soon").save(os.path.join(out, "placeholder.jpg"), quality=85)
print("images written")
