"""Blender model assembly, material and inspection helpers. Mesh dimensions are mm until inspect_meshes()."""
import sys, math, hashlib
from math import sin, cos, pi, tau, radians, atan2, sqrt
from pathlib import Path
import bpy, bmesh
from mathutils import Vector, Matrix
import numpy as np
ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT))
sys.path.insert(0,str(ROOT.parent))
import tier2_vector_cad_blade as cad
import tier1_parametric as tier1

def lin(c): return cad.linear(max(0,min(c,1)))
def rgb(c):
    return [v/255 for v in bytes.fromhex(c.lstrip('#'))] if isinstance(c,str) else c
def tint(mat,col):
    rgba=tuple(lin(c) for c in rgb(col))+(1.0,)
    mat.diffuse_color=rgba
    mat.node_tree.nodes.get('Principled BSDF').inputs['Base Color'].default_value=rgba
def mat(name,col,rough=.27,metal=.02,coat=.30):
    return cad.make_mat(name,rgb(col),rough,metal,coat,.43)
def all_meshes():
    return [ob for ob in bpy.context.scene.objects if ob.type=='MESH']
def empty_scene():
    cad.clear_scene()
    bpy.context.scene.unit_settings.scale_length=1.0
def bbox():
    points=[ob.matrix_world @ Vector(p) for ob in all_meshes() for p in ob.bound_box]
    return Vector(map(min,zip(*points))),Vector(map(max,zip(*points)))

def inspect_meshes(mm=True):
    bpy.ops.object.select_all(action='DESELECT')
    bpy.context.view_layer.update()
    before=len(all_meshes())
    for ob in all_meshes():
        if ob.modifiers:
            bpy.context.view_layer.objects.active=ob
            ob.select_set(True)
            for mod in list(ob.modifiers):bpy.ops.object.modifier_apply(modifier=mod.name)
            ob.select_set(False)
    bpy.context.view_layer.update()
    lo,hi=bbox()
    center=(lo+hi)*.5
    if mm:
        for ob in all_meshes():
            trans=Matrix.Scale(.001,4) @ Matrix.Translation(-center) @ ob.matrix_world
            ob.data.transform(trans)
            ob.matrix_world=Matrix.Identity(4)
            ob.data.update()
    bpy.context.view_layer.update()
    lo,hi=bbox()
    if max(abs(x) for x in (lo+hi)*500)>.06: raise ValueError(f'centering {lo} {hi}')
    dims=[round(v*1000,3) for v in (hi-lo)]
    triangles=sum(sum(len(p.vertices)-2 for p in o.data.polygons) for o in all_meshes())
    if triangles>200000 or not all(3<x<59 for x in dims):raise ValueError((dims,triangles))
    return {'components':before,'dims':dims,'triangles':triangles}

def package(folder):
    # Merge only components with a common material so both clients load the same, small number of nodes.
    groups={}
    for o in all_meshes():
        if len(o.data.materials)!=1:continue
        groups.setdefault(o.active_material.name,[]).append(o)
    for name,objects in groups.items():
        if len(objects)<2:continue
        bpy.ops.object.select_all(action='DESELECT')
        for o in objects:o.select_set(True)
        bpy.context.view_layer.objects.active=objects[0]
        bpy.ops.object.join()
        objects[0].name=name
    bpy.ops.object.select_all(action='DESELECT')
    for ob in all_meshes(): ob.select_set(True)
    bpy.ops.export_scene.gltf(filepath=str(folder/'model.glb'),use_selection=True,
        export_format='GLB',export_tangents=True,export_yup=True,export_apply=True,export_materials='EXPORT',
        export_image_format='AUTO',export_cameras=False,export_lights=False,export_animations=False)
    bpy.ops.wm.usd_export(filepath=str(folder/'model.usdz'),selected_objects_only=True,
        export_textures_mode='NEW',overwrite_textures=True,generate_materialx_network=False,
        convert_orientation=True,export_global_up_selection='Y',export_global_forward_selection='NEGATIVE_Z',
        export_lights=False,export_cameras=False,root_prim_path='/Assembly')
    return {suffix:hashlib.sha256((folder/('model.'+suffix)).read_bytes()).hexdigest() for suffix in ['glb','usdz']}
