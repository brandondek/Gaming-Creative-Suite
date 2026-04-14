import bpy,os,sys,mathutils,math
bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete()
bpy.ops.import_scene.gltf(filepath=r"/Users/brandondek/Development/Personal/rift-pipeline/models3d/warbringer.glb")
meshes=[o for o in bpy.context.scene.objects if o.type=='MESH']
if not meshes: print("No meshes");sys.exit(1)

# --- Team color detection ---
# Create a TeamColor material that the game engine will tint per-player
tc_mat=bpy.data.materials.new(name="TeamColor")
tc_mat.use_nodes=True
bsdf=tc_mat.node_tree.nodes.get("Principled BSDF")
if bsdf: bsdf.inputs["Base Color"].default_value=(1.0,0.0,1.0,1.0)
tc_threshold=0.35  # color distance threshold for sentinel detection
tc_assigned=0

def color_dist(c1,c2):
    return math.sqrt(sum((a-b)**2 for a,b in zip(c1[:3],c2[:3])))

for obj in meshes:
    bpy.context.view_layer.objects.active=obj;obj.select_set(True)
    # Check vertex colors for magenta sentinel
    if obj.data.color_attributes:
        ca=obj.data.color_attributes[0]
        # Ensure TeamColor material is on the object
        tc_idx=None
        for i,ms in enumerate(obj.data.materials):
            if ms and ms.name=="TeamColor": tc_idx=i;break
        if tc_idx is None:
            obj.data.materials.append(tc_mat);tc_idx=len(obj.data.materials)-1
        # Assign faces whose avg vertex color is near sentinel
        bpy.ops.object.mode_set(mode='OBJECT')
        for poly in obj.data.polygons:
            avg=[0,0,0];n=0
            for li in poly.loop_indices:
                col=ca.data[li].color;avg[0]+=col[0];avg[1]+=col[1];avg[2]+=col[2];n+=1
            if n>0:
                avg=[a/n for a in avg]
                if color_dist(avg,[1.0,0.0,1.0])<tc_threshold:
                    poly.material_index=tc_idx;tc_assigned+=1
    # Also check base color textures in materials for sentinel pixels
    for mi,mat in enumerate(obj.data.materials or []):
        if not mat or not mat.use_nodes: continue
        for node in mat.node_tree.nodes:
            if node.type=='BSDF_PRINCIPLED':
                bc=node.inputs.get("Base Color")
                if bc and not bc.is_linked:
                    c=bc.default_value
                    if color_dist(c,[1.0,0.0,1.0])<tc_threshold:
                        obj.data.materials[mi]=tc_mat;tc_assigned+=1
    print(f"  TeamColor: {tc_assigned} faces/materials assigned for {obj.name}")

    # --- Standard optimization ---
    bpy.ops.object.mode_set(mode='EDIT');bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.mesh.remove_doubles(threshold=0.001);bpy.ops.mesh.normals_make_consistent(inside=False)
    bpy.ops.object.mode_set(mode='OBJECT')
    cp=len(obj.data.polygons)
    if cp>15000:
        m=obj.modifiers.new("Dec","DECIMATE");m.ratio=max(15000/cp,0.1)
        bpy.ops.object.modifier_apply(modifier="Dec")
        print(f"  Decimated {obj.name}: {cp}->{len(obj.data.polygons)}")
    bpy.ops.object.transform_apply(location=False,rotation=True,scale=True);obj.select_set(False)
bpy.ops.object.select_all(action='SELECT');bpy.ops.object.origin_set(type='ORIGIN_GEOMETRY',center='BOUNDS')
mx=max(d for o in meshes for d in o.dimensions)
if mx>0:
    sf=2.0/mx
    for o in meshes: o.scale*=sf
    bpy.ops.object.transform_apply(scale=True)
bpy.ops.object.select_all(action='SELECT')
bpy.ops.export_scene.gltf(filepath=r"/Users/brandondek/Development/Personal/rift-pipeline/optimized/warbringer_opt.glb",export_format='GLB',use_selection=True,export_apply=True,export_draco_mesh_compression_enable=True,export_draco_mesh_compression_level=6)
tp=sum(len(o.data.polygons) for o in meshes);fs=os.path.getsize(r"/Users/brandondek/Development/Personal/rift-pipeline/optimized/warbringer_opt.glb")/1024
print(f"Exported: {tp} polys, {fs:.0f}KB, TeamColor faces: {tc_assigned}")