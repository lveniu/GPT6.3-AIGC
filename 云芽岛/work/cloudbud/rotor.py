import bpy, math
from pathlib import Path
from mathutils import Vector

root=Path(__file__).parent
bpy.ops.wm.read_factory_settings(use_empty=True)
scene=bpy.context.scene
scene.world=bpy.data.worlds.new('Clouds')
scene.world.color=(.65,.72,.82)
scene.render.engine='CYCLES'
scene.cycles.samples=3
scene.cycles.max_bounces=1
scene.cycles.use_denoising=False
scene.render.film_transparent=True
scene.render.resolution_x=scene.render.resolution_y=336
scene.render.resolution_percentage=100
scene.render.image_settings.file_format='PNG'
scene.render.image_settings.color_mode='RGBA'
scene.view_settings.view_transform='Standard'
scene.render.fps=24
scene.frame_end=288
def paint(name,hexcode):
    material=bpy.data.materials.new(name)
    material.use_nodes=True
    nodes=material.node_tree.nodes
    color=tuple(((int(hexcode[index:index+2],16)/255+.055)/1.055)**2.4 for index in [0,2,4])+(1,)
    material.diffuse_color=color
    nodes.get('Principled BSDF').inputs['Base Color'].default_value=color
    nodes.get('Principled BSDF').inputs['Roughness'].default_value=.88
    return material
timber=paint('Chestnut','683328')
cloth=paint('Linen','ffedbd')
strip=paint('Vermilion','dd4e2c')
brass=paint('Brass','ffad42')
oak=paint('Oak','b46232')
bpy.ops.object.empty_add(type='PLAIN_AXES')
wheel=bpy.context.object
wheel.name='Breeze'
def part(name,material,coords,dimensions,angle):
    bpy.ops.mesh.primitive_cube_add(size=1)
    item=bpy.context.object
    item.name=name
    item.parent=wheel
    item.location=Vector(coords)
    item.location.rotate(__import__('mathutils').Euler((0,0,angle)))
    item.rotation_euler=(0,0,angle)
    item.dimensions=dimensions
    item.data.materials.append(material)
for index in range(4):
    angle=math.pi/2*index
    part('Beam',timber,(0,19,0),(2.6,40,2),angle)
    part('Linen backing',timber,(4.5,25,-.6),(10,27,1),angle)
    part('Canvas',cloth,(4.6,25.1,.2),(7.7,24.7,.5),angle)
    part('Hem',strip,(4.6,34.8,.51),(7.7,2.4,.3),angle)
    part('Pole',oak,(-.2,20,1.2),(1.15,37,.5),angle)
    for offset in range(3):part('Rib',oak,(4.8,16+offset*6,.75),(8,.72,.5),angle)
for radius,depth,mat in [(5,1.6,timber),(3.6,2.6,brass),(1.8,3.6,timber)]:
    bpy.ops.mesh.primitive_cylinder_add(vertices=16,radius=radius,depth=2,location=(0,0,depth))
    hub=bpy.context.object
    hub.parent=wheel
    hub.data.materials.append(mat)
for frame in range(1,290):
    wheel.rotation_euler.z=.68-math.tau*(frame-1)/288
    wheel.keyframe_insert('rotation_euler',frame=frame)
scene.frame_set(1)
bpy.ops.object.camera_add(location=(0,0,125))
camera=bpy.context.object
camera.data.type='ORTHO'
camera.data.ortho_scale=84
camera.data.clip_end=400
scene.camera=camera
bpy.ops.object.light_add(type='SUN',location=(-40,40,80))
sun=bpy.context.object
sun.rotation_euler=(.25,-.45,0)
sun.data.energy=1.22
scene.render.filepath=str(root/'rotor.png')
bpy.ops.render.render(write_still=True)
for index,name in enumerate(['Cliffs','Meadow','Shadows','Grove','Cottage','Mill and farm','Garden details']):
    bpy.ops.mesh.primitive_plane_add(size=2,location=(-77,-60,-8+index))
    plane=bpy.context.object
    plane.scale=(200,150,1)
    plane.name=name
    material=bpy.data.materials.new(name)
    material.use_nodes=True
    tree=material.node_tree
    tree.nodes.clear()
    texture=tree.nodes.new('ShaderNodeTexImage')
    texture.image=bpy.data.images.load(str(root/'detail'/(name+'.png')))
    texture.image.pack()
    texture.image.filepath='//'+name+'.png'
    texture.interpolation='Closest'
    texture.location=(-500,200)
    emission=tree.nodes.new('ShaderNodeEmission')
    emission.location=(-180,0)
    transparent=tree.nodes.new('ShaderNodeBsdfTransparent')
    transparent.location=(-180,150)
    mixer=tree.nodes.new('ShaderNodeMixShader')
    mixer.location=(80,150)
    output=tree.nodes.new('ShaderNodeOutputMaterial')
    output.location=(300,150)
    for source,port,target,slot in [(texture,0,emission,0),(texture,1,mixer,0),(transparent,0,mixer,1),(emission,0,mixer,2),(mixer,0,output,0)]:tree.links.new(source.outputs[port],target.inputs[slot])
    plane.data.materials.append(material)
camera.location=(-77,-60,125)
camera.data.ortho_scale=400
scene.render.resolution_x=1600
scene.render.resolution_y=1200
scene.cycles.transparent_max_bounces=12
scene.render.filepath='//cloudbud_'
for area in bpy.context.screen.areas:
    if area.type=='VIEW_3D':
        area.spaces.active.region_3d.view_perspective='CAMERA'
        area.spaces.active.overlay.show_overlays=False
        area.spaces.active.shading.type='MATERIAL'
        area.spaces.active.shading.use_scene_lights=True
bpy.ops.wm.save_as_mainfile(filepath=str(root/'detail'/'风车与浮岛.blend'))
