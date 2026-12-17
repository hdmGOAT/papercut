"""Two plain shapes meet and say hello: the smallest tools/cast scene.

    ../../.venv/bin/python scenes/hello.py                   # -> scenes/hello.json (+ faces in art/face/)
    ../../tools/blend/render.sh scenes/hello.json --sheet    # check 8 frames
    ../../tools/blend/render.sh scenes/hello.json --draft    # half-size video

Plain by default. Try a style: add "style": "printed" (or ["printed", "soft"]) to SCENE below,
or put a style.json in this folder ({"extends": ["printed"]}); `python ../../tools/style.py list`.
"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "../../../tools/cast"))
import face
from motion import cam, write
from rig import Char, greet, bump


def ball(b):
    b.add("body", "sphere", [0, 0, 0.4], radius=0.4, color="#e8e4da")
    b.face([0, -0.4, 0.46], "plain", 0.5, orbit=True)
    b.radius = 0.4


def block(b):
    b.add("body", "box", [0, 0, 0.35], size=[0.7, 0.7, 0.7], color="#9fb8d6")
    b.face([0, -0.35, 0.42], "plain", 0.5)
    b.radius = 0.45


Char.builders = {"ball": ball, "block": block}
CAM = [0, -7, 1.6]
SCENE = {"size": [1920, 1080], "fps": 24, "background": "#f2f0ea",
         "floor": {"color": "#f2f0ea"}, "sun": {"dir": [0.5, 0.6, -1]}}

if not os.path.exists("art/face/plain_open.png"):
    face.plain("art/face")

a = Char("a", [-3.2, 0, 0], kind="ball", cam=CAM)
b = Char("b", [1.2, 0, 0], kind="block", cam=CAM, turn=-10)
a.auto_blink(0, 6); b.auto_blink(0, 6, seed=1)
t = a.travel(0.4, [-0.6, 0, 0])            # hops over
t = greet(a, b, t + 0.2)                    # they look at each other, both hop, happy
bump(a, b, t + 0.5)                         # a nudges b

keys = [cam(0, CAM, [-1, 0, 0.5], hold=0.5), cam(3.0, [0.2, -5.5, 1.3], [0.2, 0, 0.5]), cam(6, [0.2, -5.5, 1.3], [0.2, 0, 0.5])]
write("scenes/hello.json", SCENE, [], keys, 35, duration=6, chars=[a, b])
