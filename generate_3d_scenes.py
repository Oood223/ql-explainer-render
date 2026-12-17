import bpy
import json
import math
import os
import time
import urllib.request

FPS = 30
DURATION_S = 60
FRAMES = FPS * DURATION_S  # 1800

_PROGRESS_LAST = [0.0]


def _publish_progress(scene, *args):
    """Post render progress as a GitHub commit status every ~10 seconds."""
    now = time.time()
    if now - _PROGRESS_LAST[0] < 10:
        return
    _PROGRESS_LAST[0] = now
    token = os.environ.get('GITHUB_TOKEN')
    repo = os.environ.get('GITHUB_REPOSITORY')
    sha = os.environ.get('GITHUB_SHA')
    if not (token and repo and sha):
        return
    context = os.environ.get('PROGRESS_CONTEXT', 'blender-render')
    frame = scene.frame_current
    total = int(os.environ.get('FRAME_END', FRAMES))
    body = json.dumps({
        'state': 'pending',
        'context': context,
        'description': f'rendering frame {frame}/{total}',
    }).encode()
    req = urllib.request.Request(
        f'https://api.github.com/repos/{repo}/statuses/{sha}',
        data=body,
        headers={
            'Authorization': f'Bearer {token}',
            'Accept': 'application/vnd.github+json',
            'Content-Type': 'application/json',
        },
        method='POST',
    )
    try:
        urllib.request.urlopen(req, timeout=10).close()
    except Exception:
        pass


def clean_scene():
    bpy.ops.object.select_all(action='SELECT')
    bpy.ops.object.delete(use_global=False)
    for block in bpy.data.meshes:
        bpy.data.meshes.remove(block)
    for block in bpy.data.materials:
        bpy.data.materials.remove(block)
    for block in bpy.data.curves:
        bpy.data.curves.remove(block)


def configure_engine_and_output():
    scene = bpy.context.scene
    for engine in ('BLENDER_EEVEE_NEXT', 'BLENDER_EEVEE', 'CYCLES'):
        try:
            scene.render.engine = engine
            break
        except TypeError:
            continue
    scene.render.resolution_x = 1080
    scene.render.resolution_y = 1920
    scene.render.fps = FPS
    scene.frame_start = int(os.environ.get('FRAME_START', 1))
    scene.frame_end = int(os.environ.get('FRAME_END', FRAMES))

    eevee = getattr(scene, 'eevee', None)
    if eevee is not None:
        if hasattr(eevee, 'taa_render_samples'):
            eevee.taa_render_samples = 8
        for attr in ('use_ssr', 'use_gtao', 'use_bloom', 'use_soft_shadows', 'use_motion_blur'):
            if hasattr(eevee, attr):
                try:
                    setattr(eevee, attr, False)
                except Exception:
                    pass
    scene.render.use_motion_blur = False

    scene.render.image_settings.file_format = 'FFMPEG'
    scene.render.ffmpeg.format = 'MPEG4'
    scene.render.ffmpeg.codec = 'H264'
    scene.render.ffmpeg.constant_rate_factor = 'HIGH'
    scene.render.filepath = os.path.abspath(os.environ.get('RENDER_OUT', 'render_ql_cutaway.mp4'))

    world = scene.world or bpy.data.worlds.new("DarkStudio")
    scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    if bg:
        bg.inputs['Color'].default_value = (0.015, 0.015, 0.025, 1.0)
        bg.inputs['Strength'].default_value = 0.3


def create_shaders():
    mats = {}

    bone = bpy.data.materials.new(name="M_Bone")
    bone.use_nodes = True
    bsdf = bone.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs['Base Color'].default_value = (0.86, 0.83, 0.74, 1.0)
    bsdf.inputs['Roughness'].default_value = 0.35
    mats['bone'] = bone

    muscle = bpy.data.materials.new(name="M_DeepMuscle")
    muscle.use_nodes = True
    bsdf = muscle.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs['Base Color'].default_value = (0.35, 0.06, 0.04, 1.0)
    bsdf.inputs['Roughness'].default_value = 0.4
    mats['muscle'] = muscle

    ql_amber = bpy.data.materials.new(name="M_QL_Amber")
    ql_amber.use_nodes = True
    bsdf = ql_amber.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs['Base Color'].default_value = (0.95, 0.3, 0.04, 1.0)
    emission_col = bsdf.inputs.get('Emission Color') or bsdf.inputs.get('Emission')
    if emission_col:
        emission_col.default_value = (1.0, 0.45, 0.02, 1.0)
    strength = bsdf.inputs.get('Emission Strength')
    if strength:
        # Keyframes in seconds converted to frames at FPS
        keys = [(0, 0.5), (1.5, 4.5), (2.5, 2.0), (3.67, 5.0), (60, 5.0)]
        for sec, val in keys:
            strength.default_value = val
            strength.keyframe_insert(data_path="default_value", frame=1 + round(sec * FPS))
    mats['amber'] = ql_amber

    skin = bpy.data.materials.new(name="M_Skin")
    skin.use_nodes = True
    bsdf = skin.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs['Base Color'].default_value = (0.28, 0.22, 0.20, 1.0)
    bsdf.inputs['Roughness'].default_value = 0.6
    mats['skin'] = skin

    return mats


def build_anatomy(mats):
    root = bpy.data.objects.new("AnatomyRoot", None)
    bpy.context.collection.objects.link(root)

    for i in range(5):
        z = -0.6 + (i * 0.32)
        bpy.ops.mesh.primitive_cylinder_add(radius=0.22 - (i * 0.01), depth=0.18, location=(0, 0, z))
        vert = bpy.context.active_object
        vert.name = f"L{5-i}_Vertebra"
        vert.data.materials.append(mats['bone'])
        vert.parent = root
        for side in (-1, 1):
            bpy.ops.mesh.primitive_cylinder_add(radius=0.04, depth=0.25, location=(side * 0.22, 0.02, z), rotation=(0, math.radians(side * 80), 0))
            tp = bpy.context.active_object
            tp.data.materials.append(mats['bone'])
            tp.parent = root

    bpy.ops.mesh.primitive_torus_add(major_radius=0.75, minor_radius=0.09, location=(0, 0, -1.0), rotation=(math.radians(15), 0, 0))
    pelvis = bpy.context.active_object
    pelvis.scale = (1.1, 0.7, 0.6)
    pelvis.data.materials.append(mats['bone'])
    pelvis.parent = root

    for side in (-1, 1):
        cdata = bpy.data.curves.new(name=f"Rib12_{side}", type='CURVE')
        cdata.dimensions = '3D'
        cdata.bevel_depth = 0.04
        cdata.bevel_resolution = 3
        spline = cdata.splines.new('BEZIER')
        spline.bezier_points.add(2)
        pts = spline.bezier_points
        pts[0].co = (side * 0.18, 0.05, 0.85)
        pts[1].co = (side * 0.55, -0.1, 0.75)
        pts[2].co = (side * 0.85, -0.25, 0.65)
        for pt in pts:
            pt.handle_left_type = 'AUTO'
            pt.handle_right_type = 'AUTO'
        robj = bpy.data.objects.new(f"Rib12_{side}", cdata)
        bpy.context.collection.objects.link(robj)
        robj.data.materials.append(mats['bone'])
        robj.parent = root

    for side in (-1, 1):
        active = (side == 1)
        mat = mats['amber'] if active else mats['muscle']
        for idx in range(7):
            cdata = bpy.data.curves.new(name=f"Fiber_{side}_{idx}", type='CURVE')
            cdata.dimensions = '3D'
            cdata.bevel_depth = 0.038
            cdata.bevel_resolution = 4
            spline = cdata.splines.new('BEZIER')
            spline.bezier_points.add(1)
            pts = spline.bezier_points
            x = side * (0.24 + idx * 0.065)
            y = -0.05 + (idx * 0.01)
            pts[0].co = (x * 1.15, y - 0.05, -0.85)
            pts[1].co = (x * 0.85, y, 0.68 - (idx * 0.04))
            for pt in pts:
                pt.handle_left_type = 'AUTO'
                pt.handle_right_type = 'AUTO'
            fobj = bpy.data.objects.new(f"Fiber_{side}_{idx}", cdata)
            bpy.context.collection.objects.link(fobj)
            fobj.data.materials.append(mat)
            fobj.parent = root

    bpy.ops.mesh.primitive_cylinder_add(radius=1.15, depth=2.4, location=(0, -0.25, -0.1), vertices=32)
    torso = bpy.context.active_object
    torso.scale = (1.0, 0.65, 1.0)
    torso.data.materials.append(mats['skin'])

    bpy.ops.mesh.primitive_cylinder_add(radius=0.78, depth=1.5, location=(0.42, -0.28, -0.15), rotation=(math.radians(85), 0, 0))
    cutter = bpy.context.active_object
    mod = torso.modifiers.new(type="BOOLEAN", name="CutawayHole")
    mod.operation = 'DIFFERENCE'
    mod.object = cutter
    cutter.hide_render = True
    cutter.hide_viewport = True


def setup_camera_and_lights():
    bpy.ops.object.light_add(type='AREA', location=(2.5, -2.8, 1.8))
    k = bpy.context.active_object
    k.data.energy = 420.0
    k.data.size = 2.0
    k.data.color = (1.0, 0.96, 0.9)

    bpy.ops.object.light_add(type='SPOT', location=(1.8, 2.2, 0.5))
    r = bpy.context.active_object
    r.data.energy = 850.0
    r.data.spot_size = math.radians(45)
    r.data.color = (1.0, 0.55, 0.1)

    cam_data = bpy.data.cameras.new("MainCam")
    cam_data.lens = 65.0
    cam = bpy.data.objects.new("MainCameraObj", cam_data)
    bpy.context.collection.objects.link(cam)
    bpy.context.scene.camera = cam

    cam.location = (0.2, -4.2, -0.1)
    cam.rotation_euler = (math.radians(90), 0, 0)
    cam.keyframe_insert(data_path="location", frame=1)
    cam.keyframe_insert(data_path="rotation_euler", frame=1)

    cam.location = (0.45, -2.8, -0.15)
    cam.rotation_euler = (math.radians(88), math.radians(-2), math.radians(5))
    cam.keyframe_insert(data_path="location", frame=FRAMES)
    cam.keyframe_insert(data_path="rotation_euler", frame=FRAMES)


def main():
    clean_scene()
    configure_engine_and_output()
    mats = create_shaders()
    build_anatomy(mats)
    setup_camera_and_lights()
    bpy.app.handlers.render_post.append(_publish_progress)
    print("Blender 3D scene built successfully.")


if __name__ == '__main__':
    main()
