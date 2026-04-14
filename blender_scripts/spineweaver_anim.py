import bpy,math
bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete()
bpy.ops.import_scene.gltf(filepath=r"/Users/brandondek/Development/Personal/rift-pipeline/optimized/spineweaver_opt.glb")
meshes=[o for o in bpy.context.scene.objects if o.type=='MESH']
if not meshes: print("No meshes");import sys;sys.exit(1)
# Set up animation
bpy.context.scene.frame_start=1;bpy.context.scene.frame_end=120
bpy.context.scene.render.fps=30
for obj in meshes:
    bpy.context.view_layer.objects.active=obj
    # Floating bob animation
    for frame in range(1,121):
        bpy.context.scene.frame_set(frame)
        obj.location.z=math.sin(frame*0.08)*0.15
        obj.keyframe_insert(data_path="location",frame=frame)
        # Gentle rotation sway
        obj.rotation_euler.z=math.sin(frame*0.04)*0.08
        obj.rotation_euler.x=math.sin(frame*0.06+1.0)*0.03
        obj.keyframe_insert(data_path="rotation_euler",frame=frame)
        # Subtle pulsing scale
        s=1.0+math.sin(frame*0.12)*0.02
        obj.scale=(s,s,s)
        obj.keyframe_insert(data_path="scale",frame=frame)
bpy.ops.object.select_all(action='SELECT')
bpy.ops.export_scene.gltf(filepath=r"/Users/brandondek/Development/Personal/rift-pipeline/optimized/spineweaver_anim_1773983811.glb",export_format='GLB',use_selection=True,export_apply=False,export_animations=True)
print(f"Animated: {len(meshes)} objects, 120 frames")