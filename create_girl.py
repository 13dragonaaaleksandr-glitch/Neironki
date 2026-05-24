"""
Blender Python script: создаёт полноценного 3D-персонажа девушки.

Цели (по фидбэку прошлой попытки):
  - Полная фигура без обрезаний: голова, шея, торс, руки с кистями, ноги со стопами.
  - Похожа на человека: лицо (глаза, нос, рот, брови), волосы, пропорции 1:7.
  - С текстурами/материалами: кожа, волосы, глаза, губы, одежда.
  - Камера, свет и рендер настроены так, чтобы вся фигура попадала в кадр.

Запуск:
    blender --background --python create_girl.py -- --out /tmp/girl.png
или (с GUI):
    blender --python create_girl.py
"""

import bpy
import bmesh
import math
import os
import sys
from mathutils import Vector

# ---------------------------------------------------------------------------
# Аргументы
# ---------------------------------------------------------------------------
def parse_args():
    argv = sys.argv
    if "--" in argv:
        argv = argv[argv.index("--") + 1:]
    else:
        argv = []
    out = "/tmp/girl.png"
    save_blend = "/tmp/girl.blend"
    for i, a in enumerate(argv):
        if a == "--out" and i + 1 < len(argv):
            out = argv[i + 1]
        if a == "--blend" and i + 1 < len(argv):
            save_blend = argv[i + 1]
    return out, save_blend


# ---------------------------------------------------------------------------
# Утилиты
# ---------------------------------------------------------------------------
def clear_scene():
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete(use_global=False, confirm=False)
    for block in (bpy.data.meshes, bpy.data.materials, bpy.data.images,
                  bpy.data.curves, bpy.data.armatures):
        for item in list(block):
            block.remove(item)


def make_material(name, base_color, roughness=0.5, metallic=0.0,
                  subsurface=0.0, sss_color=(1.0, 0.4, 0.3, 1.0),
                  specular=0.5):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    if bsdf is None:
        return mat
    bsdf.inputs["Base Color"].default_value = base_color
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic
    # Subsurface — для кожи, чтобы выглядело живой плотью
    if "Subsurface" in bsdf.inputs:
        bsdf.inputs["Subsurface"].default_value = subsurface
    elif "Subsurface Weight" in bsdf.inputs:
        bsdf.inputs["Subsurface Weight"].default_value = subsurface
    if subsurface > 0:
        if "Subsurface Color" in bsdf.inputs:
            bsdf.inputs["Subsurface Color"].default_value = sss_color
        if "Subsurface Radius" in bsdf.inputs:
            bsdf.inputs["Subsurface Radius"].default_value = (1.0, 0.2, 0.1)
    if "Specular" in bsdf.inputs:
        bsdf.inputs["Specular"].default_value = specular
    elif "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = specular
    return mat


def add_uv_sphere(name, loc, radius=1.0, segments=48, rings=24, mat=None):
    bpy.ops.mesh.primitive_uv_sphere_add(
        radius=radius, segments=segments, ring_count=rings, location=loc
    )
    obj = bpy.context.active_object
    obj.name = name
    bpy.ops.object.shade_smooth()
    if mat:
        obj.data.materials.append(mat)
    return obj


def add_cube(name, loc, scale=(1, 1, 1), mat=None):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc, scale=scale)
    obj = bpy.context.active_object
    obj.name = name
    if mat:
        obj.data.materials.append(mat)
    return obj


def add_cylinder(name, loc, radius=0.1, depth=1.0, mat=None):
    bpy.ops.mesh.primitive_cylinder_add(
        radius=radius, depth=depth, location=loc, vertices=32
    )
    obj = bpy.context.active_object
    obj.name = name
    bpy.ops.object.shade_smooth()
    if mat:
        obj.data.materials.append(mat)
    return obj


def add_subsurf(obj, level=2, render=3):
    mod = obj.modifiers.new("Subsurf", "SUBSURF")
    mod.levels = level
    mod.render_levels = render


# ---------------------------------------------------------------------------
# Сборка персонажа
# ---------------------------------------------------------------------------
def build_character():
    # ---- материалы ---------------------------------------------------------
    skin = make_material(
        "Skin",
        base_color=(0.96, 0.78, 0.68, 1.0),
        roughness=0.55,
        subsurface=0.25,
        sss_color=(1.0, 0.45, 0.35, 1.0),
        specular=0.35,
    )
    hair = make_material(
        "Hair",
        base_color=(0.32, 0.18, 0.08, 1.0),
        roughness=0.35,
        specular=0.7,
    )
    eye_white = make_material(
        "EyeWhite", base_color=(0.95, 0.95, 0.95, 1.0), roughness=0.25
    )
    iris = make_material(
        "Iris", base_color=(0.18, 0.42, 0.55, 1.0), roughness=0.25, specular=0.8
    )
    pupil = make_material(
        "Pupil", base_color=(0.02, 0.02, 0.02, 1.0), roughness=0.2
    )
    lips = make_material(
        "Lips", base_color=(0.78, 0.25, 0.28, 1.0), roughness=0.35,
        subsurface=0.15
    )
    brow = make_material(
        "Brow", base_color=(0.22, 0.12, 0.05, 1.0), roughness=0.6
    )
    dress = make_material(
        "Dress",
        base_color=(0.85, 0.25, 0.45, 1.0),
        roughness=0.45,
        specular=0.35,
    )
    shoes = make_material(
        "Shoes", base_color=(0.08, 0.05, 0.05, 1.0), roughness=0.3, specular=0.6
    )

    parts = []

    # ---- голова ------------------------------------------------------------
    head = add_uv_sphere("Head", (0, 0, 1.66), radius=0.13, mat=skin)
    head.scale = (1.0, 1.05, 1.15)
    add_subsurf(head, 2, 3)
    parts.append(head)

    # подбородок/челюсть — немного сужаем низ головы scaled cube, который
    # сольём с головой за счёт subsurf-mesh (визуально хватит вытянутого овала).

    # шея
    neck = add_cylinder("Neck", (0, 0, 1.49), radius=0.045, depth=0.12, mat=skin)
    add_subsurf(neck, 1, 2)
    parts.append(neck)

    # ---- глаза -------------------------------------------------------------
    for sx in (-1, 1):
        eye = add_uv_sphere(
            f"Eye_{'L' if sx < 0 else 'R'}",
            (sx * 0.045, -0.115, 1.68),
            radius=0.022,
            mat=eye_white,
        )
        parts.append(eye)
        ir = add_uv_sphere(
            f"Iris_{'L' if sx < 0 else 'R'}",
            (sx * 0.045, -0.132, 1.68),
            radius=0.012,
            mat=iris,
        )
        ir.scale = (1, 0.4, 1)
        parts.append(ir)
        pu = add_uv_sphere(
            f"Pupil_{'L' if sx < 0 else 'R'}",
            (sx * 0.045, -0.139, 1.68),
            radius=0.005,
            mat=pupil,
        )
        pu.scale = (1, 0.3, 1)
        parts.append(pu)

        # бровь
        bpy.ops.mesh.primitive_cube_add(size=1, location=(sx * 0.05, -0.118, 1.715))
        brow_obj = bpy.context.active_object
        brow_obj.name = f"Brow_{'L' if sx < 0 else 'R'}"
        brow_obj.scale = (0.045, 0.012, 0.006)
        brow_obj.rotation_euler = (0, 0, math.radians(-sx * 6))
        brow_obj.data.materials.append(brow)
        add_subsurf(brow_obj, 1, 2)
        parts.append(brow_obj)

    # ---- нос ---------------------------------------------------------------
    nose = add_uv_sphere("Nose", (0, -0.132, 1.645), radius=0.018, mat=skin)
    nose.scale = (1, 1.7, 1.3)
    add_subsurf(nose, 1, 2)
    parts.append(nose)

    # ---- губы --------------------------------------------------------------
    lip_top = add_uv_sphere("LipTop", (0, -0.128, 1.605), radius=0.018, mat=lips)
    lip_top.scale = (1.6, 0.6, 0.4)
    add_subsurf(lip_top, 1, 2)
    parts.append(lip_top)
    lip_bot = add_uv_sphere("LipBot", (0, -0.126, 1.595), radius=0.018, mat=lips)
    lip_bot.scale = (1.4, 0.7, 0.5)
    add_subsurf(lip_bot, 1, 2)
    parts.append(lip_bot)

    # ---- уши ---------------------------------------------------------------
    for sx in (-1, 1):
        ear = add_uv_sphere(
            f"Ear_{'L' if sx < 0 else 'R'}",
            (sx * 0.128, -0.005, 1.66),
            radius=0.025,
            mat=skin,
        )
        ear.scale = (0.4, 0.9, 1.1)
        add_subsurf(ear, 1, 2)
        parts.append(ear)

    # ---- волосы (объём вокруг головы + длинная масса сзади) ----------------
    hair_top = add_uv_sphere("HairTop", (0, 0.015, 1.7), radius=0.155, mat=hair)
    hair_top.scale = (1.0, 1.05, 1.0)
    add_subsurf(hair_top, 2, 3)
    # Срежем переднюю часть, чтобы лицо было открыто
    bpy.context.view_layer.objects.active = hair_top
    bm = bmesh.new()
    bm.from_mesh(hair_top.data)
    for v in list(bm.verts):
        # удаляем переднюю и нижнюю часть, оставляя «шапочку» волос
        if v.co.y < -0.55 and v.co.z > -0.2:
            bm.verts.remove(v)
    bm.to_mesh(hair_top.data)
    bm.free()
    parts.append(hair_top)

    # длинные волосы по спине и плечам
    hair_back = add_cube(
        "HairBack", (0, 0.06, 1.32), scale=(0.22, 0.07, 0.55), mat=hair
    )
    add_subsurf(hair_back, 2, 3)
    parts.append(hair_back)

    # пряди по бокам лица
    for sx in (-1, 1):
        side = add_cube(
            f"HairSide_{'L' if sx < 0 else 'R'}",
            (sx * 0.13, -0.02, 1.5),
            scale=(0.04, 0.08, 0.25),
            mat=hair,
        )
        add_subsurf(side, 2, 3)
        parts.append(side)

    # ---- торс --------------------------------------------------------------
    torso = add_uv_sphere("Torso", (0, 0, 1.25), radius=0.18, mat=dress)
    torso.scale = (1.0, 0.75, 1.4)
    add_subsurf(torso, 2, 3)
    parts.append(torso)

    # грудь — намёк, чтобы силуэт читался как женский
    for sx in (-1, 1):
        bust = add_uv_sphere(
            f"Bust_{'L' if sx < 0 else 'R'}",
            (sx * 0.07, -0.13, 1.34),
            radius=0.07,
            mat=dress,
        )
        bust.scale = (1.0, 0.9, 0.9)
        add_subsurf(bust, 2, 3)
        parts.append(bust)

    # талия (узкая часть)
    waist = add_uv_sphere("Waist", (0, 0, 1.07), radius=0.15, mat=dress)
    waist.scale = (1.0, 0.7, 0.55)
    add_subsurf(waist, 2, 3)
    parts.append(waist)

    # бёдра и юбка
    hips = add_uv_sphere("Hips", (0, 0, 0.93), radius=0.2, mat=dress)
    hips.scale = (1.05, 0.85, 0.7)
    add_subsurf(hips, 2, 3)
    parts.append(hips)

    skirt = add_cylinder("Skirt", (0, 0, 0.78), radius=0.27, depth=0.32, mat=dress)
    # сделаем расширяющуюся юбку через bmesh: верх — узкий, низ — широкий
    bm = bmesh.new()
    bm.from_mesh(skirt.data)
    for v in bm.verts:
        if v.co.z < 0:
            f = 1.55
            v.co.x *= f
            v.co.y *= f
        else:
            f = 0.78
            v.co.x *= f
            v.co.y *= f
    bm.to_mesh(skirt.data)
    bm.free()
    add_subsurf(skirt, 2, 3)
    parts.append(skirt)

    # ---- руки --------------------------------------------------------------
    for sx in (-1, 1):
        suffix = "L" if sx < 0 else "R"
        shoulder = add_uv_sphere(
            f"Shoulder_{suffix}", (sx * 0.18, 0, 1.4), radius=0.06, mat=skin
        )
        add_subsurf(shoulder, 1, 2)
        parts.append(shoulder)

        upper = add_cylinder(
            f"UpperArm_{suffix}", (sx * 0.22, 0, 1.22), radius=0.045, depth=0.36,
            mat=skin,
        )
        upper.rotation_euler = (0, math.radians(sx * 8), 0)
        add_subsurf(upper, 1, 2)
        parts.append(upper)

        elbow = add_uv_sphere(
            f"Elbow_{suffix}", (sx * 0.245, 0, 1.04), radius=0.045, mat=skin
        )
        add_subsurf(elbow, 1, 2)
        parts.append(elbow)

        lower = add_cylinder(
            f"Lower_{suffix}", (sx * 0.265, 0, 0.86), radius=0.04, depth=0.36,
            mat=skin,
        )
        lower.rotation_euler = (0, math.radians(sx * 5), 0)
        add_subsurf(lower, 1, 2)
        parts.append(lower)

        # кисть
        hand = add_uv_sphere(
            f"Hand_{suffix}", (sx * 0.28, 0, 0.66), radius=0.05, mat=skin
        )
        hand.scale = (0.8, 0.5, 1.2)
        add_subsurf(hand, 1, 2)
        parts.append(hand)

        # пальцы — пять небольших цилиндров
        for i, dx in enumerate([-0.018, -0.006, 0.006, 0.018]):
            finger = add_cylinder(
                f"Finger_{suffix}_{i}",
                (sx * 0.28 + dx * (-sx), 0, 0.6),
                radius=0.008,
                depth=0.05,
                mat=skin,
            )
            parts.append(finger)
        thumb = add_cylinder(
            f"Thumb_{suffix}", (sx * 0.245, 0.005, 0.66),
            radius=0.009, depth=0.04, mat=skin,
        )
        thumb.rotation_euler = (0, math.radians(sx * 45), 0)
        parts.append(thumb)

    # ---- ноги --------------------------------------------------------------
    for sx in (-1, 1):
        suffix = "L" if sx < 0 else "R"
        thigh = add_cylinder(
            f"Thigh_{suffix}", (sx * 0.08, 0, 0.46), radius=0.075, depth=0.45,
            mat=skin,
        )
        add_subsurf(thigh, 1, 2)
        parts.append(thigh)

        knee = add_uv_sphere(
            f"Knee_{suffix}", (sx * 0.08, 0, 0.24), radius=0.07, mat=skin
        )
        add_subsurf(knee, 1, 2)
        parts.append(knee)

        shin = add_cylinder(
            f"Shin_{suffix}", (sx * 0.08, 0, 0.12), radius=0.055, depth=0.28,
            mat=skin,
        )
        add_subsurf(shin, 1, 2)
        parts.append(shin)

        ankle = add_uv_sphere(
            f"Ankle_{suffix}", (sx * 0.08, 0, -0.02), radius=0.045, mat=skin
        )
        parts.append(ankle)

        foot = add_cube(
            f"Foot_{suffix}", (sx * 0.08, -0.04, -0.05),
            scale=(0.07, 0.18, 0.04), mat=shoes,
        )
        add_subsurf(foot, 1, 2)
        parts.append(foot)

    return parts


# ---------------------------------------------------------------------------
# Сцена: камера + свет + рендер
# ---------------------------------------------------------------------------
def setup_camera_and_lights():
    # камера фронтально, ловит всю фигуру (~1.85 м высота сцены)
    bpy.ops.object.camera_add(location=(0, -3.6, 0.95), rotation=(math.radians(90), 0, 0))
    cam = bpy.context.active_object
    cam.data.lens = 50
    cam.data.clip_end = 100.0
    bpy.context.scene.camera = cam

    # ключевой свет
    bpy.ops.object.light_add(type="AREA", location=(2, -2.5, 2.5))
    key = bpy.context.active_object
    key.data.energy = 600
    key.data.size = 2.0
    key.rotation_euler = (math.radians(60), math.radians(20), math.radians(35))

    # заполняющий
    bpy.ops.object.light_add(type="AREA", location=(-2, -2, 1.5))
    fill = bpy.context.active_object
    fill.data.energy = 250
    fill.data.size = 2.5
    fill.rotation_euler = (math.radians(70), math.radians(-15), math.radians(-30))

    # контровой
    bpy.ops.object.light_add(type="AREA", location=(0, 2.5, 2.3))
    rim = bpy.context.active_object
    rim.data.energy = 350
    rim.data.size = 1.5
    rim.rotation_euler = (math.radians(110), 0, math.radians(180))

    # пол + фон
    bpy.ops.mesh.primitive_plane_add(size=20, location=(0, 0, -0.07))
    floor = bpy.context.active_object
    floor_mat = make_material(
        "Floor", base_color=(0.9, 0.88, 0.86, 1.0), roughness=0.7
    )
    floor.data.materials.append(floor_mat)

    # окружение
    world = bpy.context.scene.world
    if world is None:
        world = bpy.data.worlds.new("World")
        bpy.context.scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    if bg:
        bg.inputs[0].default_value = (0.93, 0.92, 0.95, 1.0)
        bg.inputs[1].default_value = 1.0


def setup_render(out_path):
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.samples = 64
    try:
        scene.cycles.device = "GPU"
    except Exception:
        pass
    scene.render.resolution_x = 1080
    scene.render.resolution_y = 1440
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.filepath = out_path
    # цвет-менеджмент в Filmic для приятной кожи
    scene.view_settings.view_transform = "Filmic"
    scene.view_settings.look = "Medium High Contrast"


# ---------------------------------------------------------------------------
# main
# ---------------------------------------------------------------------------
def main():
    out_png, out_blend = parse_args()
    clear_scene()
    build_character()
    setup_camera_and_lights()
    setup_render(out_png)

    # сохраняем .blend для последующего ручного редактирования
    try:
        bpy.ops.wm.save_as_mainfile(filepath=out_blend)
    except Exception as e:
        print(f"[warn] cannot save .blend: {e}")

    # рендер, если запущено в headless-режиме
    if "--background" in sys.argv or "-b" in sys.argv:
        bpy.ops.render.render(write_still=True)
        print(f"[ok] rendered to {out_png}")


if __name__ == "__main__":
    main()
