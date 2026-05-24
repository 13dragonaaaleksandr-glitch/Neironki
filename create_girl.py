"""
Генерация 3D-модели девушки в Blender по референсу.
Запуск: blender --background --python create_girl.py
Или открыть Blender и выполнить: Scripting → New → вставить → Run Script.

Создаёт стилизованную low-poly девушку:
- блондинистые длинные волосы
- наушники
- чёрный облегающий лонгслив
- чёрные узкие джинсы
- чёрные ботинки
"""

import bpy
import math
from mathutils import Vector


# ---------- утилиты ----------

def clear_scene():
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete(use_global=False)
    for block in list(bpy.data.meshes):
        bpy.data.meshes.remove(block)
    for block in list(bpy.data.materials):
        bpy.data.materials.remove(block)


def make_material(name, color, roughness=0.6, metallic=0.0):
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = (*color, 1.0)
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic
    return mat


def assign(obj, mat):
    if obj.data.materials:
        obj.data.materials[0] = mat
    else:
        obj.data.materials.append(mat)


def add_uv_sphere(name, location, scale=(1, 1, 1), segments=32, rings=16):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=segments, ring_count=rings, location=location)
    obj = bpy.context.active_object
    obj.name = name
    obj.scale = scale
    bpy.ops.object.shade_smooth()
    return obj


def add_cylinder(name, location, radius=1, depth=1, vertices=24, rotation=(0, 0, 0)):
    bpy.ops.mesh.primitive_cylinder_add(
        vertices=vertices, radius=radius, depth=depth, location=location, rotation=rotation
    )
    obj = bpy.context.active_object
    obj.name = name
    bpy.ops.object.shade_smooth()
    return obj


def add_cube(name, location, scale=(1, 1, 1), rotation=(0, 0, 0)):
    bpy.ops.mesh.primitive_cube_add(location=location, rotation=rotation)
    obj = bpy.context.active_object
    obj.name = name
    obj.scale = scale
    return obj


def add_torus(name, location, major=1, minor=0.2, rotation=(0, 0, 0)):
    bpy.ops.mesh.primitive_torus_add(
        location=location, major_radius=major, minor_radius=minor, rotation=rotation
    )
    obj = bpy.context.active_object
    obj.name = name
    bpy.ops.object.shade_smooth()
    return obj


# ---------- материалы ----------

def build_materials():
    return {
        "skin":    make_material("Skin",      (0.96, 0.84, 0.76), roughness=0.55),
        "hair":    make_material("Hair",      (0.97, 0.92, 0.72), roughness=0.35),
        "eye":     make_material("Eye",       (0.45, 0.70, 0.85), roughness=0.15),
        "lips":    make_material("Lips",      (0.78, 0.42, 0.42), roughness=0.4),
        "shirt":   make_material("Shirt",     (0.03, 0.03, 0.03), roughness=0.7),
        "jeans":   make_material("Jeans",     (0.05, 0.05, 0.05), roughness=0.8),
        "boots":   make_material("Boots",     (0.02, 0.02, 0.02), roughness=0.5),
        "phones":  make_material("Headphones",(0.04, 0.04, 0.04), roughness=0.3, metallic=0.3),
        "cushion": make_material("Cushion",   (0.08, 0.08, 0.08), roughness=0.9),
    }


# ---------- части тела ----------

def build_head(mats):
    head = add_uv_sphere("Head", (0, 0, 1.70), scale=(0.11, 0.12, 0.13))
    assign(head, mats["skin"])

    neck = add_cylinder("Neck", (0, 0, 1.55), radius=0.045, depth=0.08)
    assign(neck, mats["skin"])

    # глаза
    eye_l = add_uv_sphere("EyeL", (-0.04, -0.10, 1.72), scale=(0.013, 0.013, 0.013))
    eye_r = add_uv_sphere("EyeR", ( 0.04, -0.10, 1.72), scale=(0.013, 0.013, 0.013))
    assign(eye_l, mats["eye"])
    assign(eye_r, mats["eye"])

    # губы
    lips = add_uv_sphere("Lips", (0, -0.115, 1.655), scale=(0.022, 0.008, 0.008))
    assign(lips, mats["lips"])

    return head


def build_hair(mats):
    # объёмная масса волос вокруг головы
    back = add_uv_sphere("HairBack", (0, 0.015, 1.70), scale=(0.125, 0.13, 0.145))
    assign(back, mats["hair"])

    # пряди вдоль груди — длинные волосы
    for side, x in (("L", -0.10), ("R", 0.10)):
        strand = add_cube(
            f"Strand{side}",
            (x, 0.005, 1.40),
            scale=(0.035, 0.025, 0.18),
        )
        # subdiv для плавности
        bpy.context.view_layer.objects.active = strand
        bpy.ops.object.modifier_add(type="SUBSURF")
        strand.modifiers["Subdivision"].levels = 2
        assign(strand, mats["hair"])

    # пряди спереди
    front = add_cube("HairFront", (0, -0.105, 1.78), scale=(0.115, 0.025, 0.035))
    bpy.context.view_layer.objects.active = front
    bpy.ops.object.modifier_add(type="SUBSURF")
    front.modifiers["Subdivision"].levels = 2
    assign(front, mats["hair"])


def build_headphones(mats):
    # дуга
    band = add_torus("Band", (0, 0.005, 1.83), major=0.115, minor=0.012,
                     rotation=(math.radians(90), 0, 0))
    assign(band, mats["phones"])
    # обрезаем нижнюю часть дуги ради формы (через scale)
    band.scale.z = 0.6

    # чашки
    for side, x in (("L", -0.125), ("R", 0.125)):
        cup = add_cylinder(
            f"Cup{side}", (x, 0.005, 1.73),
            radius=0.045, depth=0.035,
            rotation=(0, math.radians(90), 0),
        )
        assign(cup, mats["phones"])

        cushion = add_cylinder(
            f"Cushion{side}", (x * 0.92, 0.005, 1.73),
            radius=0.038, depth=0.018,
            rotation=(0, math.radians(90), 0),
        )
        assign(cushion, mats["cushion"])


def build_torso(mats):
    # верхняя часть туловища — грудь/плечи
    upper = add_uv_sphere("TorsoUpper", (0, 0, 1.40), scale=(0.18, 0.10, 0.16))
    assign(upper, mats["shirt"])

    # нижняя часть туловища — талия
    lower = add_cylinder("TorsoLower", (0, 0, 1.18), radius=0.13, depth=0.20)
    # сужение талии: scale по y чуть меньше
    lower.scale = (1.0, 0.78, 1.0)
    assign(lower, mats["shirt"])

    # плечи
    for side, x in (("L", -0.18), ("R", 0.18)):
        shoulder = add_uv_sphere(f"Shoulder{side}", (x, 0, 1.45), scale=(0.06, 0.06, 0.06))
        assign(shoulder, mats["shirt"])


def build_arms(mats):
    for side, x in (("L", -0.20), ("R", 0.20)):
        # верхняя часть руки
        upper_arm = add_cylinder(
            f"UpperArm{side}", (x, 0, 1.28), radius=0.045, depth=0.30
        )
        assign(upper_arm, mats["shirt"])

        # локоть
        elbow = add_uv_sphere(f"Elbow{side}", (x, 0, 1.13), scale=(0.05, 0.05, 0.05))
        assign(elbow, mats["shirt"])

        # предплечье
        forearm = add_cylinder(
            f"Forearm{side}", (x, 0, 0.97), radius=0.04, depth=0.28
        )
        assign(forearm, mats["shirt"])

        # кисть
        hand = add_uv_sphere(f"Hand{side}", (x, 0, 0.82), scale=(0.04, 0.025, 0.06))
        assign(hand, mats["skin"])


def build_hips_legs(mats):
    # таз / бёдра
    hips = add_uv_sphere("Hips", (0, 0, 1.02), scale=(0.18, 0.13, 0.10))
    assign(hips, mats["jeans"])

    for side, x in (("L", -0.075), ("R", 0.075)):
        # бедро
        thigh = add_cylinder(
            f"Thigh{side}", (x, 0, 0.78), radius=0.075, depth=0.42
        )
        assign(thigh, mats["jeans"])

        # колено
        knee = add_uv_sphere(f"Knee{side}", (x, 0, 0.55), scale=(0.075, 0.075, 0.05))
        assign(knee, mats["jeans"])

        # голень — джинсы сужаются
        shin = add_cylinder(
            f"Shin{side}", (x, 0, 0.32), radius=0.058, depth=0.42
        )
        assign(shin, mats["jeans"])

        # ботинок
        boot = add_cube(
            f"Boot{side}", (x, -0.03, 0.07),
            scale=(0.065, 0.105, 0.085),
        )
        bpy.context.view_layer.objects.active = boot
        bpy.ops.object.modifier_add(type="BEVEL")
        boot.modifiers["Bevel"].width = 0.015
        bpy.ops.object.modifier_add(type="SUBSURF")
        boot.modifiers["Subdivision"].levels = 2
        assign(boot, mats["boots"])


# ---------- сцена ----------

def setup_environment():
    # пол
    bpy.ops.mesh.primitive_plane_add(size=10, location=(0, 0, 0))
    floor = bpy.context.active_object
    floor.name = "Floor"
    floor_mat = make_material("Floor", (0.55, 0.40, 0.28), roughness=0.5)
    assign(floor, floor_mat)

    # свет
    bpy.ops.object.light_add(type="AREA", location=(2, -2, 3))
    key = bpy.context.active_object
    key.data.energy = 500
    key.data.size = 2

    bpy.ops.object.light_add(type="AREA", location=(-2, -1, 2.5))
    fill = bpy.context.active_object
    fill.data.energy = 200
    fill.data.size = 3

    # камера
    bpy.ops.object.camera_add(location=(0, -3.2, 1.1), rotation=(math.radians(82), 0, 0))
    cam = bpy.context.active_object
    bpy.context.scene.camera = cam

    # рендер настройки
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.samples = 64
    scene.render.resolution_x = 540
    scene.render.resolution_y = 960
    scene.render.filepath = "/tmp/girl_render.png"


def main():
    clear_scene()
    mats = build_materials()

    build_hips_legs(mats)
    build_torso(mats)
    build_arms(mats)
    build_head(mats)
    build_hair(mats)
    build_headphones(mats)

    setup_environment()

    # сохранить .blend
    bpy.ops.wm.save_as_mainfile(filepath="/tmp/girl.blend")
    print("Saved /tmp/girl.blend")


if __name__ == "__main__":
    main()
