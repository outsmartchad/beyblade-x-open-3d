"""Remove all marked surfaces and textures from a display mesh before sharing geometry.
Usage: blender -b --factory-startup --python-exit-code 1 -P generators/neutral_export.py -- jobs.json
Each job has src (GLB), out (absolute stem without extension), metal and polymer (sRGB hex).
"""
from pathlib import Path
import bpy, json, sys, zipfile, struct, math

def rgb(hexcode):
    values=[c/255 for c in bytes.fromhex(hexcode.lstrip('#'))]
    return tuple(v/12.92 if v<=.04045 else ((v+.055)/1.055)**2.4 for v in values)+(1.,)

def convert(job):
    source=Path(job['src']).resolve()
    stem=Path(job['out']).resolve()
    glb=stem.with_suffix('.glb')
    usdz=stem.with_suffix('.usdz')
    if glb==source or not stem.name.endswith('-clean'):raise ValueError('Select a separate -clean output')
    stem.parent.mkdir(exist_ok=True,parents=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.unit_settings.system='METRIC'
    bpy.context.scene.unit_settings.scale_length=1.
    bpy.ops.import_scene.gltf(filepath=str(source),merge_vertices=False)
    for obj in list(bpy.context.scene.objects):
        if obj.type!='MESH':bpy.data.objects.remove(obj,do_unlink=True);continue
        for layer in list(obj.data.uv_layers):obj.data.uv_layers.remove(layer)
        for attr in list(obj.data.color_attributes):obj.data.color_attributes.remove(attr)
        if 'emblem' in obj.name.lower() or 'crest' in obj.name.lower() or 'badge' in obj.name.lower():obj.name='Neutral_insert'
        obj.data.name=obj.name
    for material in bpy.data.materials:
        tree=material.node_tree
        if not tree:continue
        shader=tree.nodes.get('Principled BSDF')
        textured=any(n.type=='TEX_IMAGE' for n in tree.nodes)
        if not textured:continue
        if shader is None:raise ValueError('Missing shader')
        n=material.name
        if n in ('Crest','Violet_Halo'):
            material.name='Satin_inlay'
            col=rgb('838e9e')
            shader.inputs['Metallic'].default_value=.58
            shader.inputs['Roughness'].default_value=.31
        elif n=='Swept_casting_face':
            col=rgb(job['metal'])
        elif n=='Raised_inserts_face':
            col=rgb(job['polymer'])
        elif 'Silver' in n:
            col=tuple(shader.inputs['Base Color'].default_value)
        else:raise ValueError('Unclassified texture '+n)
        for node in list(tree.nodes):
            if node.type not in ('BSDF_PRINCIPLED','OUTPUT_MATERIAL'):tree.nodes.remove(node)
        shader.inputs['Base Color'].default_value=col
        material.diffuse_color=col
    for im in list(bpy.data.images):
        if im.type!='RENDER_RESULT':bpy.data.images.remove(im,do_unlink=True)
    bpy.ops.object.select_all(action='SELECT')
    bpy.ops.export_scene.gltf(filepath=str(glb),use_selection=True,export_format='GLB',export_yup=True,
        export_apply=True,export_materials='EXPORT',export_texcoords=False,export_cameras=False,export_lights=False,export_animations=False)
    bpy.ops.wm.usd_export(filepath=str(usdz),selected_objects_only=True,export_textures_mode='NEW',
        overwrite_textures=False,generate_materialx_network=False,convert_orientation=True,export_global_up_selection='Y',
        export_global_forward_selection='NEGATIVE_Z',export_lights=False,export_cameras=False,root_prim_path='/Assembly')
    data=glb.read_bytes()
    doc=json.loads(data[20:20+struct.unpack_from('<I',data,12)[0]])
    if doc.get('textures') or doc.get('images') or any('uri' in b for b in doc['buffers']):raise ValueError('Non-neutral GLB')
    if any('COLOR_0' in p['attributes'] or 'TEXCOORD_0' in p['attributes'] for m in doc['meshes'] for p in m['primitives']):raise ValueError('Non-neutral surface')
    with zipfile.ZipFile(usdz) as z:
        if z.testzip() or len(z.namelist())!=1 or not z.namelist()[0].endswith('.usdc'):raise ValueError('Non-neutral USDZ')
    print('NEUTRAL',stem.name,flush=True)

if __name__=='__main__':
    for job in json.loads(Path(sys.argv[sys.argv.index('--')+1]).read_text()):
        convert(job)
