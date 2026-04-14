import bpy,json
bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete()
bpy.ops.import_scene.gltf(filepath=r"/Users/brandondek/Development/Personal/rift-pipeline/optimized/neurovore_transparent_1773985646.glb")
alphas=json.loads('{"Material_0": 0.33}')
for obj in bpy.context.scene.objects:
    if obj.type!='MESH': continue
    for mat in (obj.data.materials or []):
        if not mat or mat.name not in alphas: continue
        for node in mat.node_tree.nodes:
            if node.type=='BSDF_PRINCIPLED':
                a=node.inputs.get("Alpha")
                if a: a.default_value=alphas[mat.name]
                mat.use_backface_culling=False
                print(f"Set {mat.name} alpha={alphas[mat.name]}")
bpy.ops.object.select_all(action='SELECT')
bpy.ops.export_scene.gltf(filepath=r"/Users/brandondek/Development/Personal/rift-pipeline/optimized/neurovore_transparent_1773985715.glb",export_format='GLB',use_selection=True,export_apply=True)
print("DONE")
