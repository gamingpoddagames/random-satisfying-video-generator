import bpy, math, random, os
from mathutils import Vector
from math import sin, cos, pi
random.seed(int(os.environ.get("VIDEO_SEED","20261229")))
OUT=os.environ.get("OUTPUT_FILE","output/marble-crusher-3d.mp4")
os.makedirs(os.path.dirname(OUT),exist_ok=True)
bpy.ops.object.select_all(action='SELECT'); bpy.ops.object.delete(use_global=False)
scene=bpy.context.scene
scene.render.engine='BLENDER_EEVEE_NEXT' if 'BLENDER_EEVEE_NEXT' in bpy.types.RenderSettings.bl_rna.properties['engine'].enum_items.keys() else 'BLENDER_EEVEE'
scene.render.resolution_x=540; scene.render.resolution_y=960; scene.render.resolution_percentage=100
scene.render.fps=24; scene.frame_start=1; scene.frame_end=192
FRAME_DIR=os.path.join(os.path.dirname(OUT),'frames')\nos.makedirs(FRAME_DIR,exist_ok=True)\nscene.render.image_settings.file_format='PNG'; scene.render.image_settings.color_mode='RGB'; scene.render.filepath=os.path.join(FRAME_DIR,'frame_')
scene.view_settings.view_transform='AgX'
def mat(name,color,metal=0.0,rough=.25):
 m=bpy.data.materials.new(name); m.diffuse_color=(*color,1); m.use_nodes=True
 bs=m.node_tree.nodes.get('Principled BSDF'); bs.inputs['Base Color'].default_value=(*color,1); bs.inputs['Metallic'].default_value=metal; bs.inputs['Roughness'].default_value=rough
 if 'Coat Weight' in bs.inputs: bs.inputs['Coat Weight'].default_value=.35
 return m
dark=mat('Obsidian',(0.008,.012,.022),.15,.3); steel=mat('Brushed titanium',(.34,.40,.48),.82,.22); edge=mat('Polished chrome',(.72,.78,.86),.9,.12); gold=mat('Warning brass',(.85,.48,.08),.72,.2)
colors=[(.02,.18,.95),(.92,.015,.08),(1,.25,.015),(.015,.72,.12),(1,.65,.01),(.01,.68,.8),(.42,.03,.85),(.95,.02,.42)]
mats=[mat('Glossy marble '+str(i),c,.18,.12) for i,c in enumerate(colors)]
def cyl(name,loc,r,depth,ma):
 bpy.ops.mesh.primitive_cylinder_add(vertices=96,radius=r,depth=depth,location=loc);o=bpy.context.object;o.name=name;o.data.materials.append(ma)
 be=o.modifiers.new('Machined bevel','BEVEL');be.width=.07;be.segments=3;o.modifiers.new('Normals','WEIGHTED_NORMAL');return o
cyl('Arena base',(0,0,0),4.45,.32,steel);cyl('Inset arena',(0,0,.18),4.12,.08,dark);cyl('Outer plinth',(0,0,-.28),4.7,.32,dark)
bpy.ops.mesh.primitive_torus_add(major_radius=4.15,minor_radius=.13,major_segments=128,minor_segments=16,location=(0,0,.34));bpy.context.object.data.materials.append(edge)
balls=[]
for row in range(-13,14):
 for col in range(-13,14):
  x=col*.285+(row%2)*.1425;y=row*.247
  if x*x+y*y<3.55**2:
   z=.38+random.uniform(0,.035);idx=random.randrange(len(mats));r=random.uniform(.118,.137)
   bpy.ops.mesh.primitive_uv_sphere_add(segments=16,ring_count=12,radius=r,location=(x,y,z));o=bpy.context.object;o.name='Marble_%03d'%len(balls);o.data.materials.append(mats[idx])
   for p in o.data.polygons:p.use_smooth=True
   balls.append((o,x,y,z,r,idx))
paddles=[]
for i,ang in enumerate([0,pi]):
 bpy.ops.mesh.primitive_cube_add(size=1,location=(0,0,.78));o=bpy.context.object;o.name='Crusher paddle '+str(i+1);o.dimensions=(3.45,.32,.38);bpy.ops.object.transform_apply(location=False,rotation=False,scale=True);o.data.materials.append(steel)
 be=o.modifiers.new('Forged rounded profile','BEVEL');be.width=.12;be.segments=4;o.modifiers.new('Weighted normals','WEIGHTED_NORMAL');o.rotation_euler[2]=ang;paddles.append(o);cyl('Gear hub '+str(i+1),(0,0,.52),.43,.32,gold)
for x in (-4.32,4.32):
 bpy.ops.mesh.primitive_torus_add(major_radius=.42,minor_radius=.10,major_segments=48,minor_segments=12,location=(x,0,.48));bpy.context.object.data.materials.append(gold)
frames=range(1,193,3)
for f in frames:
 t=(f-1)/24;squeeze=.35+.42*(.5+.5*sin(t*1.7))
 for i,o in enumerate(paddles):o.rotation_euler[2]=(0 if i==0 else pi)+.34*sin(t*1.35+i*pi)
 for j,(o,x,y,z,r,idx) in enumerate(balls):
  phase=(j%37)*.17;swirl=.055*sin(t*2.1+phase);compression=1-.115*squeeze
  o.location=(x*compression-swirl*y,y*compression+swirl*x,z+.045*abs(sin(t*3.2+phase))+.018*sin(t*5+phase));o.keyframe_insert(data_path='location',frame=f)
 for o in paddles:o.keyframe_insert(data_path='rotation_euler',frame=f)
for o in [b[0] for b in balls]+paddles:
 if o.animation_data:
  for fc in o.animation_data.action.fcurves:
   for kp in fc.keyframe_points:kp.interpolation='BEZIER'
bpy.ops.object.camera_add(location=(0,-8.7,13.8));cam=bpy.context.object;cam.rotation_euler=(Vector((0,0,.25))-cam.location).to_track_quat('-Z','Y').to_euler();cam.data.lens=48;scene.camera=cam
def area(name,loc,power,size,color,target=(0,0,0)):
 bpy.ops.object.light_add(type='AREA',location=loc);l=bpy.context.object;l.name=name;l.data.energy=power;l.data.shape='DISK';l.data.size=size;l.data.color=color;l.rotation_euler=(Vector(target)-l.location).to_track_quat('-Z','Y').to_euler()
area('Cool softbox',(-5,-4,10),1700,7,(.68,.82,1));area('Warm rim',(5,3,8),2100,5,(1,.55,.25));area('Top reflection',(0,5,11),1900,6,(.72,.85,1))
world=bpy.data.worlds.new('Dark studio') if not bpy.data.worlds else bpy.data.worlds[0];scene.world=world;world.use_nodes=True;world.node_tree.nodes['Background'].inputs[0].default_value=(.006,.008,.015,1);world.node_tree.nodes['Background'].inputs[1].default_value=.25
scene.camera.data.dof.use_dof=False;scene.frame_set(1)
bpy.ops.render.render(animation=True)
