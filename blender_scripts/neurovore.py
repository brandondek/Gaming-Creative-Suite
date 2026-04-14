import bpy,os,sys,mathutils,math
bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete()
bpy.ops.import_scene.gltf(filepath=r"/Users/brandondek/Development/Personal/rift-pipeline/models3d/neurovore_1773987016.glb")
meshes=[o for o in bpy.context.scene.objects if o.type=='MESH']
if not meshes: print("No meshes");sys.exit(1)

# --- Ground plane / base removal ---
# Detect and remove meshes that are flat horizontal planes at the bottom (rocks, ground, bases)
if len(meshes)>1:
    all_z=[min(v.co.z for v in o.data.vertices) for o in meshes if o.data.vertices]
    global_min_z=min(all_z) if all_z else 0
    to_remove=[]
    for obj in meshes:
        if not obj.data.vertices: continue
        verts=obj.data.vertices
        zs=[v.co.z for v in verts]
        min_z,max_z=min(zs),max(zs)
        height=max_z-min_z
        # Get bounding box dimensions
        dims=obj.dimensions
        # A ground plane/rock base is: near the bottom, flat relative to its width, and smaller than the main unit
        is_bottom=(min_z<=global_min_z+0.01)
        is_flat=(height<max(dims.x,dims.y)*0.15) if max(dims.x,dims.y)>0 else False
        poly_count=len(obj.data.polygons)
        total_polys=sum(len(o.data.polygons) for o in meshes)
        is_minor=(poly_count<total_polys*0.3)
        if is_bottom and is_flat and is_minor:
            to_remove.append(obj)
            print(f"  Removing ground/base: {obj.name} ({poly_count} polys, height={height:.3f})")
    for obj in to_remove:
        meshes.remove(obj)
        bpy.data.objects.remove(obj,do_unlink=True)
    if to_remove: print(f"  Removed {len(to_remove)} ground/base objects")

for obj in meshes:
    bpy.context.view_layer.objects.active=obj;obj.select_set(True)

    # --- Transparency sentinel detection (cyan #00FFFF in texture) ---
    # Find the base color texture and create an alpha map from cyan regions
    for mi,mat in enumerate(obj.data.materials or []):
        if not mat or not mat.use_nodes: continue
        for node in mat.node_tree.nodes:
            if node.type=='BSDF_PRINCIPLED':
                bc=node.inputs.get("Base Color")
                alpha_input=node.inputs.get("Alpha")
                # Check for linked texture
                if bc and bc.is_linked:
                    tex_node=bc.links[0].from_node if bc.links else None
                    if tex_node and tex_node.type=='TEX_IMAGE' and tex_node.image:
                        img=tex_node.image
                        pixels=list(img.pixels)
                        w,h=img.size[0],img.size[1]
                        cyan_count=0;total=w*h
                        # Create alpha channel: scan for cyan sentinel pixels
                        # Cyan = high G, high B, low R
                        has_cyan=False
                        for py in range(h):
                            for px in range(w):
                                idx=(py*w+px)*4
                                r,g,b=pixels[idx],pixels[idx+1],pixels[idx+2]
                                if g>0.5 and b>0.5 and r<0.3 and (g+b-r)>1.0:
                                    cyan_count+=1
                        if cyan_count>50:  # at least 50 cyan pixels
                            has_cyan=True
                            print(f"  Cyan sentinel found: {cyan_count} pixels in {mat.name}")
                            # Create a copy of the texture with alpha channel based on cyan
                            alpha_img=img.copy()
                            alpha_img.name=f"{img.name}_alpha"
                            apx=list(alpha_img.pixels)
                            for py in range(h):
                                for px in range(w):
                                    idx=(py*w+px)*4
                                    r,g,b=apx[idx],apx[idx+1],apx[idx+2]
                                    if g>0.5 and b>0.5 and r<0.3 and (g+b-r)>1.0:
                                        apx[idx+3]=0.25  # set alpha to 25% for cyan areas
                                        # Also replace cyan with neutral gray for the visible color
                                        apx[idx]=0.6;apx[idx+1]=0.65;apx[idx+2]=0.7
                            alpha_img.pixels=apx
                            alpha_img.update()
                            # Replace texture node with alpha version
                            tex_node.image=alpha_img
                            # Enable alpha on material
                            mat.use_backface_culling=False
                            print(f"  Applied transparency to {cyan_count} pixels in {mat.name}")
                # Fallback: untextured materials with glass-like properties
                elif bc and not bc.is_linked:
                    c=bc.default_value;r,g,b=c[0],c[1],c[2]
                    brightness=(r+g+b)/3;saturation=max(r,g,b)-min(r,g,b)
                    rough=node.inputs.get("Roughness")
                    rough_val=rough.default_value if rough and not rough.is_linked else 0.5
                    if brightness>0.4 and saturation<0.15 and rough_val<0.3:
                        if alpha_input: alpha_input.default_value=0.3
                        mat.use_backface_culling=False
                        print(f"  Glass detected (color): {mat.name} -> alpha 0.3")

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
bpy.ops.export_scene.gltf(filepath=r"/Users/brandondek/Development/Personal/rift-pipeline/optimized/neurovore_opt_1773987044.glb",export_format='GLB',use_selection=True,export_apply=True,export_draco_mesh_compression_enable=True,export_draco_mesh_compression_level=6)
tp=sum(len(o.data.polygons) for o in meshes);fs=os.path.getsize(r"/Users/brandondek/Development/Personal/rift-pipeline/optimized/neurovore_opt_1773987044.glb")/1024
print(f"Exported: {tp} polys, {fs:.0f}KB, TeamColor faces: {tc_assigned}")