"""
Базовая 3D модель стилизованной девушки для Blender.
Референс: блондинка с наушниками, длинные волосы, чёрный лонгслив,
чёрные облегающие джинсы, чёрные ботинки.

Запуск:
  - В Blender: Scripting → New → вставить код → Run Script
  - Из терминала: blender --python create_girl.py
"""

import bpy
import math
from mathutils import Vector


# ---------- Утилиты ----------

def clear_scene():
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete(use_global=False)
    for block in (bpy.data.meshes, bpy.data.materials, bpy.data.armatures):
        for item in list(block):
            block.remove(item)


def make_material(name, color, roughness=0.5, metallic=0.0):
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = (*color, 1.0)
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic
    return mat


def add_subsurf(obj, levels=2):
    mod = obj.modifiers.new(name="Subsurf", type="SUBSURF")
    mod.levels = levels
    mod.render_levels = levels
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.shade_smooth()


def add_object(primitive, location, scale=(1, 1, 1), rotation=(0, 0, 0), name=None):
    primitive(location=location, rotation=rotation)
    obj = bpy.context.active_object
    obj.scale = scale
    if name:
        obj.name = name
    return obj


# ---------- Материалы ----------

def build_materials():
    return {
        "skin":     make_material("Skin",      (0.95, 0.82, 0.74), roughness=0.55),
        "hair":     make_material("Hair",      (0.95, 0.88, 0.70), roughness=0.35),
        "eye":      make_material("Eye",       (0.55, 0.78, 0.85), roughness=0.15),
        "top":      make_material("BlackTop",  (0.04, 0.04, 0.04), roughness=0.65),
        "jeans":    make_material("Jeans",     (0.05, 0.05, 0.06), roughness=0.80),
        "boots":    make_material("Boots",     (0.02, 0.02, 0.02), roughness=0.40),
        "phones":   make_material("Headphones",(0.05, 0.05, 0.05), roughness=0.30, metallic=0.2),
        "lips":     make_material("Lips",      (0.78, 0.45, 0.45), roughness=0.40),
    }


def assign(obj, mat):
    obj.data.materials.clear()
    obj.data.materials.append(mat)


# ---------- Тело ----------

def build_head(mats):
    head = add_object(bpy.ops.mesh.primitive_uv_sphere_add,
                      location=(0, 0, 1.66), scale=(0.11, 0.115, 0.135),
                      name="Head")
    add_subsurf(head)
    assign(head, mats["skin"])

    # Глаза
    for side, x in (("L", 0.04), ("R", -0.04)):
        eye = add_object(bpy.ops.mesh.primitive_uv_sphere_add,
                         location=(x, -0.095, 1.69), scale=(0.018, 0.018, 0.018),
                         name=f"Eye_{side}")
        assign(eye, mats["eye"])

    # Губы
    lips = add_object(bpy.ops.mesh.primitive_uv_sphere_add,
                      location=(0, -0.105, 1.605), scale=(0.022, 0.012, 0.008),
                      name="Lips")
    assign(lips, mats["lips"])

    # Шея
    neck = add_object(bpy.ops.mesh.primitive_cylinder_add,
                      location=(0, 0, 1.50), scale=(0.055, 0.055, 0.06),
                      name="Neck")
    add_subsurf(neck, levels=1)
    assign(neck, mats["skin"])


def build_hair(mats):
    # Объёмная масса волос за головой
    back = add_object(bpy.ops.mesh.primitive_uv_sphere_add,
                      location=(0, 0.03, 1.62), scale=(0.13, 0.10, 0.16),
                      name="Hair_Back")
    add_subsurf(back)
    assign(back, mats["hair"])

    # Длинные пряди вдоль груди (две стороны)
    for side, x in (("L", 0.085), ("R", -0.085)):
        strand = add_object(bpy.ops.mesh.primitive_cylinder_add,
                            location=(x, -0.02, 1.30),
                            scale=(0.045, 0.025, 0.22),
                            name=f"Hair_Strand_{side}")
        add_subsurf(strand)
        assign(strand, mats["hair"])

    # Чёлка / макушка
    top = add_object(bpy.ops.mesh.primitive_uv_sphere_add,
                     location=(0, -0.04, 1.74), scale=(0.115, 0.115, 0.06),
                     name="Hair_Top")
    add_subsurf(top)
    assign(top, mats["hair"])


def build_headphones(mats):
    # Дужка
    band = add_object(bpy.ops.mesh.primitive_torus_add,
                      location=(0, 0.02, 1.79),
                      rotation=(math.radians(90), 0, 0),
                      name="Headphone_Band")
    band.scale = (0.12, 0.12, 0.025)
    assign(band, mats["phones"])

    # Чашки
    for side, x in (("L", 0.13), ("R", -0.13)):
        cup = add_object(bpy.ops.mesh.primitive_cylinder_add,
                         location=(x, 0.0, 1.69),
                         rotation=(0, math.radians(90), 0),
                         scale=(0.055, 0.055, 0.025),
                         name=f"Headphone_Cup_{side}")
        add_subsurf(cup, levels=1)
        assign(cup, mats["phones"])


def build_torso(mats):
    torso = add_object(bpy.ops.mesh.primitive_cube_add,
                       location=(0, 0, 1.20), scale=(0.16, 0.085, 0.20),
                       name="Torso")
    add_subsurf(torso, levels=2)
    assign(torso, mats["top"])

    # Грудь — два полусферы поверх торса
    for side, x in (("L", 0.07), ("R", -0.07)):
        b = add_object(bpy.ops.mesh.primitive_uv_sphere_add,
                       location=(x, -0.07, 1.30), scale=(0.05, 0.045, 0.045),
                       name=f"Bust_{side}")
        add_subsurf(b, levels=1)
        assign(b, mats["top"])


def build_arms(mats):
    for side, x in (("L", 0.18), ("R", -0.18)):
        # Плечо/предплечье как единый удлинённый цилиндр
        arm = add_object(bpy.ops.mesh.primitive_cylinder_add,
                         location=(x, 0, 1.10),
                         scale=(0.035, 0.035, 0.27),
                         name=f"Arm_{side}")
        add_subsurf(arm, levels=1)
        assign(arm, mats["top"])

        # Кисть
        hand = add_object(bpy.ops.mesh.primitive_uv_sphere_add,
                          location=(x, 0, 0.83),
                          scale=(0.04, 0.025, 0.06),
                          name=f"Hand_{side}")
        add_subsurf(hand, levels=1)
        assign(hand, mats["skin"])


def build_legs(mats):
    # Бёдра / пояс
    hips = add_object(bpy.ops.mesh.primitive_cube_add,
                      location=(0, 0, 0.95), scale=(0.15, 0.085, 0.07),
                      name="Hips")
    add_subsurf(hips, levels=2)
    assign(hips, mats["jeans"])

    for side, x in (("L", 0.07), ("R", -0.07)):
        leg = add_object(bpy.ops.mesh.primitive_cylinder_add,
                         location=(x, 0, 0.50),
                         scale=(0.065, 0.065, 0.38),
                         name=f"Leg_{side}")
        add_subsurf(leg, levels=1)
        assign(leg, mats["jeans"])

        boot = add_object(bpy.ops.mesh.primitive_cube_add,
                          location=(x, -0.01, 0.08),
                          scale=(0.07, 0.10, 0.08),
                          name=f"Boot_{side}")
        add_subsurf(boot, levels=1)
        assign(boot, mats["boots"])


# ---------- Сцена ----------

def setup_scene():
    bpy.ops.object.light_add(type="AREA", location=(2, -3, 3))
    key = bpy.context.active_object
    key.data.energy = 600
    key.data.size = 3

    bpy.ops.object.light_add(type="AREA", location=(-2.5, -1, 2))
    fill = bpy.context.active_object
    fill.data.energy = 200
    fill.data.size = 4

    bpy.ops.object.camera_add(location=(0, -3.2, 1.2),
                              rotation=(math.radians(85), 0, 0))
    bpy.context.scene.camera = bpy.context.active_object

    bpy.context.scene.render.engine = "CYCLES"
    bpy.context.scene.render.resolution_x = 1080
    bpy.context.scene.render.resolution_y = 1920


def main():
    clear_scene()
    mats = build_materials()

    build_head(mats)
    build_hair(mats)
    build_headphones(mats)
    build_torso(mats)
    build_arms(mats)
    build_legs(mats)

    setup_scene()
    print("Готово. Базовая модель собрана.")


if __name__ == "__main__":
    main()
