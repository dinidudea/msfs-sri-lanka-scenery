"""Blender-side script (bpy) to assemble Barberyn Island glTFs and satellite ground plane."""

from __future__ import annotations

import json
import math
import sys
from pathlib import Path

import bpy
from mathutils import Euler, Vector


def _clear_scene() -> None:
    bpy.ops.wm.read_factory_settings(use_empty=True)


def _create_ground_plane(collection: bpy.types.Collection, image_path: str, bounds: dict[str, float]) -> None:
    x0, x1 = bounds["x_min"], bounds["x_max"]
    y0, y1 = bounds["y_min"], bounds["y_max"]
    z = -0.05

    mesh = bpy.data.meshes.new("Barberyn_Satellite_Ground")
    verts = [(x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z)]
    faces = [(0, 1, 2, 3)]
    mesh.from_pydata(verts, [], faces)
    uv_layer = mesh.uv_layers.new(name="UVMap")
    uvs = [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)]
    for loop_idx, uv in enumerate(uvs):
        uv_layer.data[loop_idx].uv = uv
    mesh.update()

    obj = bpy.data.objects.new("Barberyn_Satellite_Ground", mesh)
    collection.objects.link(obj)

    mat = bpy.data.materials.new(name="Barberyn_Satellite_Mat")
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
    pivot.empty_display_size = 1.5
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
    sun_data = bpy.data.lights.new(name="Tropical_Sun", type="SUN")
    sun_data.energy = 3.5
    sun_data.angle = math.radians(1.5)
    sun_obj = bpy.data.objects.new("Tropical_Sun", sun_data)
    sun_obj.rotation_euler = (math.radians(42.0), math.radians(15.0), math.radians(-35.0))
    collection.objects.link(sun_obj)

    cam_data = bpy.data.cameras.new(name="Preview_Camera")
    cam_data.lens = 35.0
    cam_data.clip_end = 5000.0
    cam_obj = bpy.data.objects.new("Preview_Camera", cam_data)
    cam_loc = Vector((95.0, -90.0, 62.0))
    target = Vector((8.0, 12.0, 14.0))
    cam_obj.location = cam_loc
    direction = target - cam_loc
    cam_obj.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    collection.objects.link(cam_obj)
    bpy.context.scene.camera = cam_obj

    world = bpy.data.worlds.new("Sky_World")
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    if bg is not None:
        bg.inputs["Color"].default_value = (0.45, 0.65, 0.88, 1.0)
        bg.inputs["Strength"].default_value = 0.8
    bpy.context.scene.world = world


def _configure_viewports() -> None:
    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type == "VIEW_3D":
                for space in area.spaces:
                    if space.type == "VIEW_3D":
                        space.clip_end = 5000.0
                        space.shading.type = "MATERIAL"


def main() -> None:
    argv = sys.argv
    if "--" not in argv:
        raise SystemExit("Expected '-- <manifest.json> <output.blend>' arguments.")
    idx = argv.index("--")
    manifest_path = Path(argv[idx + 1])
    out_blend = Path(argv[idx + 2])

    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    _clear_scene()

    coll = bpy.data.collections.new("Barberyn_Island")
    bpy.context.scene.collection.children.link(coll)

    _create_ground_plane(coll, manifest["ground_image"], manifest["ground_bounds"])
    for item in manifest["placements"]:
        _import_placed_gltf(coll, item)
    _setup_lighting_and_camera(coll)
    _configure_viewports()

    out_blend.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(out_blend))


if __name__ == "__main__":
    main()
