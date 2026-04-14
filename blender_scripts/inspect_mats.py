import bpy,json
bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete()
bpy.ops.import_scene.gltf(filepath=r"/Users/brandondek/Development/Personal/rift-pipeline/optimized/neurovore_transparent_1773985646.glb")
mats=[]
seen=set()
for obj in bpy.context.scene.objects:
    if obj.type!='MESH': continue
    for mat in (obj.data.materials or []):
        if not mat or mat.name in seen: continue
        seen.add(mat.name)
        info={"name":mat.name,"alpha":1.0}
        for node in mat.node_tree.nodes:
            if node.type=='BSDF_PRINCIPLED':
                a=node.inputs.get("Alpha")
                if a: info["alpha"]=round(a.default_value,2)
        mats.append(info)
print("MATERIALS_JSON:"+json.dumps(mats))
