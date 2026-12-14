"""Assemble and render a headless preview + open-ready .blend for Ruwanweli Maha Seya."""

from __future__ import annotations

import json
import math
import sys
from pathlib import Path

import bpy
from mathutils import Vector


def _clear_scene() -> None:
    bpy.ops.wm.read_factory_settings(use_empty=True)


def _create_ground_plane(collection: bpy.types.Collection, image_path: str, bounds: dict[str, float]) -> None:
    x0, x1 = bounds["x_min"], bounds["x_max"]
    y0, y1 = bounds["y_min"], bounds["y_max"]
    z = -0.05

    mesh = bpy.data.meshes.new("Ruwanweli_Satellite_Ground")
    verts = [(x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z)]
    faces = [(0, 1, 2, 3)]
    mesh.from_pydata(verts, [], faces)
    uv_layer = mesh.uv_layers.new(name="UVMap")
    for loop_idx, uv in enumerate([(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)]):
        uv_layer.data[loop_idx].uv = uv
    mesh.update()

    obj = bpy.data.objects.new("Ruwanweli_Satellite_Ground", mesh)
    collection.objects.link(obj)

    mat = bpy.data.materials.new(name="Ruwanweli_Satellite_Mat")
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = bpy.data.images.load(image_path)
    if bsdf is not None:
        bsdf.inputs["Roughness"].default_value = 0.92
        nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    obj.data.materials.append(mat)


def _import_placed_gltf(collection: bpy.types.Collection, item: dict) -> None:
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=item["gltf"])
    imported = [o for o in bpy.data.objects if o not in before]

    pivot = bpy.data.objects.new(item["name"], None)
    pivot.empty_display_type = "PLAIN_AXES"
    pivot.empty_display_size = 2.0
    pivot.location = (item["dx"], item["dy"], item["dz"])
    pivot.rotation_euler = (0.0, 0.0, -math.radians(item["heading"]))
    collection.objects.link(pivot)

    for obj in imported:
        for coll in list(obj.users_collection):
            coll.objects.unlink(obj)
        collection.objects.link(obj)
        if obj.parent is None:
            obj.parent = pivot


def _setup_lighting_and_camera(collection: bpy.types.Collection) -> None:
    sun_data = bpy.data.lights.new(name="Anuradhapura_Sun", type="SUN")
    sun_data.energy = 3.6
    sun_data.angle = math.radians(1.8)
    sun_obj = bpy.data.objects.new("Anuradhapura_Sun", sun_data)
    sun_obj.rotation_euler = (math.radians(46.0), math.radians(18.0), math.radians(-38.0))
    collection.objects.link(sun_obj)

    fill_data = bpy.data.lights.new(name="Sky_Fill", type="SUN")
    fill_data.energy = 0.9
    fill_obj = bpy.data.objects.new("Sky_Fill", fill_data)
    fill_obj.rotation_euler = (math.radians(-35.0), math.radians(-20.0), math.radians(140.0))
    collection.objects.link(fill_obj)

    cam_data = bpy.data.cameras.new(name="Hero_Camera")
    cam_data.lens = 30.0
    cam_data.clip_end = 5000.0
    cam_obj = bpy.data.objects.new("Hero_Camera", cam_data)
    # SE elevated three-quarter view matching the classic approach over SE Hall, Chaitya & gates
    cam_loc = Vector((175.0, -195.0, 145.0))
    target = Vector((4.0, 2.0, 32.0))
    cam_obj.location = cam_loc
    cam_obj.rotation_euler = (target - cam_loc).to_track_quat("-Z", "Y").to_euler()
    collection.objects.link(cam_obj)
    bpy.context.scene.camera = cam_obj

    world = bpy.data.worlds.new("Sky_World")
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    if bg is not None:
        bg.inputs["Color"].default_value = (0.48, 0.68, 0.90, 1.0)
        bg.inputs["Strength"].default_value = 0.85
    bpy.context.scene.world = world


def _configure_viewports() -> None:
    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type == "VIEW_3D":
                for space in area.spaces:
                    if space.type == "VIEW_3D":
                        space.clip_end = 5000.0
                        space.shading.type = "MATERIAL"


def _render_preview(render_path: Path) -> None:
    scene = bpy.context.scene
    scene.render.engine = "BLENDER_EEVEE_NEXT" if "BLENDER_EEVEE_NEXT" in [
        e.identifier for e in bpy.types.RenderSettings.bl_rna.properties["engine"].enum_items
    ] else "BLENDER_EEVEE"
    scene.render.resolution_x = 1280
    scene.render.resolution_y = 720
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.filepath = str(render_path)
    bpy.ops.render.render(write_still=True)


def main() -> None:
    argv = sys.argv
    if "--" not in argv:
        raise SystemExit("Expected '-- <manifest.json> <output.blend> [render.png]' arguments.")
    idx = argv.index("--")
    manifest_path = Path(argv[idx + 1])
    out_blend = Path(argv[idx + 2])
    render_path = Path(argv[idx + 3]) if len(argv) > idx + 3 else None

    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    _clear_scene()

    coll = bpy.data.collections.new("Ruwanweli_Maha_Seya")
    bpy.context.scene.collection.children.link(coll)

    _create_ground_plane(coll, manifest["ground_image"], manifest["ground_bounds"])
    for item in manifest["placements"]:
        _import_placed_gltf(coll, item)
    _setup_lighting_and_camera(coll)
    _configure_viewports()

    out_blend.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(out_blend))

    if render_path is not None:
        render_path.parent.mkdir(parents=True, exist_ok=True)
        _render_preview(render_path)


if __name__ == "__main__":
    main()
