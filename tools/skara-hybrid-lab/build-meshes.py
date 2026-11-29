"""Bake the Skara lab's unit meshes. The runtime scales them using the scene manifest."""
import json
import math
from pathlib import Path

output = Path(__file__).resolve().parents[2] / 'src/ClassicUO.Client/Data/SkaraHybridLab/meshes.json'
meshes = {}

def mesh(name):
    data = {'Vertices': [], 'Indices': []}
    meshes[name] = data
    return data

def face(data, points, normal, uvs=None):
    if uvs is None:
        uvs = [(0, 1), (1, 1), (1, 0), (0, 0)][:len(points)]
    start = len(data['Vertices'])
    for point, uv in zip(points, uvs):
        data['Vertices'].append([round(value, 6) for value in (*point, *normal, *uv)])
    for k in range(1, len(points) - 1):
        data['Indices'].extend((start, start+k, start+k+1))

def prism(data, low, high):
    a,b,c,d = low
    e,f,g,h = high
    face(data, [a,b,f,e], (0,0,-1))
    face(data, [d,c,g,h], (0,0,1))
    face(data, [a,d,h,e], (-1,0,0))
    if b != f:
        face(data, [b,c,g,f], (1,0,0))
    face(data, [e,f,g,h], (0,1,0))
    face(data, [a,b,c,d], (0,-1,0))

low = [(-.5,-.5,-.5),(.5,-.5,-.5),(.5,-.5,.5),(-.5,-.5,.5)]
prism(mesh('box'), low, [(x,.5,z) for x,y,z in low])
ramp = mesh('ramp')
prism(ramp, [(x,0,z) for x,y,z in low], [(x,.5-x,z) for x,y,z in low])
for vertex in ramp['Vertices']:
    if vertex[4] == 1:
        vertex[3:6] = [.707107,.707107,0]

def cylinder(name, rings):
    data = mesh(name)
    count = 20
    def pos(i, y, radius):
        angle = i*math.tau/count
        return (math.sin(angle)*radius, y, math.cos(angle)*radius)
    for segment, ((lo, a), (hi, b)) in enumerate(zip(rings, rings[1:])):
        for i in range(count):
            first = pos(i,lo,a)
            second = pos(i+1,lo,a)
            normal = pos(i+.5,0,1)
            band = 0.46 if name == 'barrel' and segment in (1, 4) else 0
            face(data,[first,second,pos(i+1,hi,b),pos(i,hi,b)],normal,
                 [(i/count,band),((i+1)/count,band),((i+1)/count,band+.35),(i/count,band+.35)])
    for height, radius in (rings[0],rings[-1]):
        face(data,[pos(i,height,radius) for i in range(count)],(0,math.copysign(1,height),0),
             [(pos(i,0,.5)[0]+.5,pos(i,0,.5)[2]+.5) for i in range(count)])

cylinder('cylinder', [(-.5,.5),(.5,.5)])
cylinder('barrel', [(-.5,.42),(-.44,.48),(-.37,.49),(0,.50),(.37,.49),(.44,.48),(.5,.42)])
output.write_text(json.dumps(meshes, separators=(',', ':'))+'\n')
