#!/usr/bin/env python3
"""Blender se chamakta 3D title (paardarshi background), video ke upar lagane ke liye.

  python title3d.py "DADI KI" "CHEEKH!" --out title.webm
  python title3d.py "PART 9" --still title.png

Chahiye: Python 3.13, `pip install bpy==5.3.1`, ffmpeg. GPU ki zaroorat nahi.
"""
import argparse
import math
import os
import subprocess
import tempfile

import bpy

HERE = os.path.dirname(os.path.abspath(__file__))
COLORS = {"white": (1, 1, 1), "yellow": (1, .56, .015), "red": (.95, .045, .02), "blue": (.02, .22, .8)}
FPS = 30


def mat(name, rgb, rough=.28, metal=0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    b.inputs["Base Color"].default_value = (*rgb, 1)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    b.inputs["Coat Weight"].default_value = .6
    return m


def text(word, font, color, z, width):
    """Aage rang wala akshar, peeche mota gehra border."""
    root = bpy.data.objects.new(word, None)
    bpy.context.collection.objects.link(root)
    size = 1.0
    for part in ("face", "edge"):
        c = bpy.data.curves.new(word + part, "FONT")
        c.body, c.font = word, font
        c.align_x, c.align_y = "CENTER", "CENTER"
        c.extrude, c.bevel_depth, c.bevel_resolution = (.10, .022, 4) if part == "face" else (.12, .03, 3)
        c.offset = 0 if part == "face" else .045
        c.space_character = 1.09
        o = bpy.data.objects.new(word + part, c)
        bpy.context.collection.objects.link(o)
        o.data.materials.append(mat(word + part, COLORS[color] if part == "face" else (.035, .010, .003),
                                    .22 if part == "face" else .5))
        o.rotation_euler = (math.pi / 2, 0, 0)
        o.location = (0, 0 if part == "face" else .24, 0)
        o.parent = root
        if part == "face":
            bpy.context.view_layer.update()
            size = min(1.9, width / max(o.dimensions.x, .1))
    root.location = (0, 0, z)
    return root, size


def key(o, size, start):
    """Peeche se uchhal kar aata hai, thoda ghoomta hai, phir halka hilta hai."""
    for f, s, rx, rz in ((0, .01, -70, 25), (6, 1.18, 12, -9), (9, .93, -6, 5), (12, 1.04, 3, -3),
                         (15, 1, 0, 0), (30, 1.02, 3, 6), (48, 1, 0, -6), (75, 1.02, 3, 6)):
        o.scale = (size * s,) * 3
        o.rotation_euler = (math.radians(rx), 0, math.radians(rz))
        o.keyframe_insert("scale", frame=start + f)
        o.keyframe_insert("rotation_euler", frame=start + f)


def light(kind, loc, energy, size, rgb=(1, 1, 1)):
    d = bpy.data.lights.new("l", kind)
    d.energy, d.size, d.color = energy, size, rgb
    o = bpy.data.objects.new("l", d)
    o.location = loc
    o.rotation_euler = (-o.location).to_track_quat("-Z", "Y").to_euler()
    bpy.context.collection.objects.link(o)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("lines", nargs="+", help="1 se 3 line, English akshar mein")
    p.add_argument("--colors", default="white,yellow,red")
    p.add_argument("--sec", type=float, default=1.5)
    p.add_argument("--samples", type=int, default=10)
    p.add_argument("--scale", type=int, default=60, help="render size percent; kam = tez")
    p.add_argument("--font", default=os.path.join(HERE, "Baloo2-ExtraBold.ttf"))
    p.add_argument("--out", default="title.webm")
    p.add_argument("--still", help="video ki jagah ek PNG")
    a = p.parse_args()
    lines = [s.strip()[:24] for s in a.lines if s.strip()][:3]
    if not lines:
        p.error("title likho")
    colors = a.colors.split(",")
    if any(c not in COLORS for c in colors):
        p.error("rang: " + ", ".join(COLORS))

    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    font = bpy.data.fonts.load(a.font)
    gap, H = 1.45, 260 + 330 * len(lines)
    for i, s in enumerate(lines):
        o, size = text(s, font, colors[i % len(colors)], (len(lines) - 1) * gap / 2 - i * gap, 5.1)
        key(o, size, 1 + i * 4)
    cam = bpy.data.objects.new("c", bpy.data.cameras.new("c"))
    cam.data.type, cam.data.ortho_scale = "PERSP", 1
    cam.data.sensor_fit, cam.data.angle = "HORIZONTAL", math.radians(30)
    cam.location, cam.rotation_euler = (0, -11.6, .0), (math.pi / 2, 0, 0)
    sc.collection.objects.link(cam)
    sc.camera = cam
    light("AREA", (-4, -7, 6), 900, 3)
    light("AREA", (5, -6, 1), 260, 4, (1, .85, .65))
    light("AREA", (0, 5, 5), 700, 3, (.6, .8, 1))
    w = sc.world = bpy.data.worlds.new("w")
    w.use_nodes = True
    bg = next(n for n in w.node_tree.nodes if n.type == "BACKGROUND")
    bg.inputs[0].default_value, bg.inputs[1].default_value = (.75, .85, 1, 1), .55

    r = sc.render
    r.engine = "CYCLES"
    sc.cycles.samples, sc.cycles.use_denoising, sc.cycles.max_bounces = a.samples, True, 3
    r.resolution_x, r.resolution_y, r.fps = 1080, H, FPS
    r.resolution_percentage = max(20, min(100, a.scale))
    r.film_transparent = True
    r.use_persistent_data = True
    sc.view_settings.view_transform = "Standard"
    r.image_settings.file_format, r.image_settings.color_mode = "PNG", "RGBA"
    if a.still:
        sc.frame_set(1 + 30)
        r.filepath = os.path.abspath(a.still)
        bpy.ops.render.render(write_still=True)
        return
    sc.frame_start, sc.frame_end = 1, max(2, int(a.sec * FPS))
    with tempfile.TemporaryDirectory() as d:
        r.filepath = os.path.join(d, "f_")
        bpy.ops.render.render(animation=True)
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-framerate", str(FPS), "-start_number", "1",
                        "-i", os.path.join(d, "f_%04d.png"), "-vf", f"scale=1080:{H}:flags=lanczos", "-c:v", "libvpx-vp9",
                        "-pix_fmt", "yuva420p", "-crf", "18", "-b:v", "0", a.out], check=True)
    print("ban gaya:", a.out)


if __name__ == "__main__":
    main()
