"""Smooth shared Mi-8T fuselage and tail, with a matching ramp cut into the medical version."""
from math import cos, pi, sin

import numpy as np

from mi8_body import SKIN
from mi8_med_body import DECK, FRAME, HINGE

ROOT_Z = -.49
SHOULDER = [(1.31,2.559),(1.309,2.85),(1.306,2.945),(1.303,3.155),
            (1.298,3.352),(1.288,3.531),(1.243,3.769),(1.166,3.967),
            (.985,4.135),(.646,4.241),(0,4.267)]

# z, half width, shoulder height, underside, roof, blend toward an elliptical section
STATIONS = [(ROOT_Z,1.31,2.559,.89,4.267,0),(-.83,1.287,2.58,.908,4.139,.14),
            (-1.20,1.232,2.638,.968,4.004,.27),(-1.56,1.144,2.715,1.08,3.925,.41),
            (-1.93,1.047,2.814,1.264,3.89,.59),(-2.28,.924,2.943,1.556,3.881,.72),
            (-2.60,.79,3.065,1.954,3.886,.86),(-2.86,.677,3.18,2.373,3.906,.94),
            (-3.09,.608,3.336,2.756,3.916,1),(-3.33,.564,3.339,2.822,3.855,1),
            (-3.80,.531,3.289,2.779,3.799,1),(-4.60,.505,3.265,2.768,3.762,1),
            (-6.50,.433,3.23,2.78,3.68,1),(-9.29,.31,3.124,2.79,3.458,1),
            (-9.92,.18,3.10,2.83,3.37,1)]
APERTURE_END = -3.33
CUT_SLOPE = .69
CUT_FLOOR = .88
CUT_FRONT = -.55


def _shell(lower_profile):
    from mpx.mesh import Mesh

    half_profile = lower_profile + SHOULDER
    first = len(lower_profile)
    vertices = []
    for z, width, mid, bottom, roof, blend in STATIONS:
        section = []
        for i, (x, y) in enumerate(half_profile):
            lower = i < first
            origin_height = 2.559 - .89 if lower else 4.267 - 2.559
            height = mid - bottom if lower else roof - mid
            fraction = (i-first) / (first if lower else len(half_profile)-1-first)
            angle = fraction * pi/2
            # Keep the original cabin section at the joint. The tail starts to
            # narrow and becomes a round section as the roof and floor approach it.
            radius = (1-blend)*x/1.31 + blend*cos(angle)
            rise = (1-blend)*(y-2.559)/origin_height + blend*sin(angle)
            section.append((width*radius, mid+height*rise, z))
        vertices.extend(section)
        vertices.extend((-x,y,z) for x,y,z in reversed(section[1:-1]))
    ring_size = 2*(len(half_profile)-1)
    triangles = []
    for ring in range(len(STATIONS)-1):
        for i in range(ring_size):
            a = ring*ring_size+i
            b = ring*ring_size+(i+1)%ring_size
            triangles.extend(((a,a+ring_size,b+ring_size),(a,b+ring_size,b)))
    last = (len(STATIONS)-1)*ring_size
    triangles.extend((last,last+i+1,last+i) for i in range(1,ring_size-1))
    count = len(triangles)
    return Mesh(vertices,triangles,[0]*count,[0]*count,[SKIN],["aft_skin"])


class _Surface:
    def __init__(self):
        self.vertices = []
        self.normals = []
        self.triangles = []
        self.indices = {}

    def add(self, polygon):
        ids = []
        for point, normal in polygon:
            key = tuple(np.round(point, 8))
            if key not in self.indices:
                self.indices[key] = len(self.vertices)
                self.vertices.append(point)
                self.normals.append(normal / np.linalg.norm(normal))
            ids.append(self.indices[key])
        self.triangles.extend((ids[0], ids[i], ids[i+1]) for i in range(1,len(ids)-1)
                              if len({ids[0],ids[i],ids[i+1]}) == 3)

    def mesh(self, name, material):
        from mpx.mesh import Mesh

        count = len(self.triangles)
        return Mesh(self.vertices,self.triangles,[0]*count,[0]*count,[material],[name],
                    normals=self.normals)


def _medical_cut(shell):
    """Split the curved exterior at the ramp seam and retain the original shading."""
    cabin = _Surface()
    panel = _Surface()
    normals = shell.vertex_normals()
    rim = {}
    for face in shell.triangles:
        points = shell.vertices[face]
        poly = list(zip(points,normals[face]))
        if min(points[:, 2]) < APERTURE_END:
            cabin.add(poly)
            continue
        distances = points[:, 1] + CUT_SLOPE*(points[:, 2]-CUT_FRONT) - CUT_FLOOR
        fixed, moving = [], []
        for i, vertex in enumerate(poly):
            j = (i+1)%3
            distance = distances[i]
            (fixed if distance >= 0 else moving).append(vertex)
            if (distance >= 0) != (distances[j] >= 0):
                t = distance/(distance-distances[j])
                point, normal = [a + t*(b-a) for a,b in zip(vertex,poly[j])]
                fixed.append((point,normal))
                moving.append((point,normal))
                rim[tuple(np.round(point,8))] = point
        if len(fixed) >= 3:
            cabin.add(fixed)
        if len(moving) >= 3:
            panel.add(moving)
    return cabin.mesh("aft_skin",SKIN), panel.mesh("ramp_skin",SKIN), list(rim.values())


def _square_aperture(cabin, panel, opening):
    """Widen the ramp mouth into a rounded rectangle and blend into the existing tail."""
    edge = np.asarray(opening)
    front = CUT_FRONT
    rear = edge[:,2].min()
    depth = front-rear
    width = 1.055
    base_y, top_y = 1.04, 2.65
    coords = np.column_stack((edge[:,0]/width, 2*(front-edge[:,2])/depth-1))
    # Radially project the oval edge onto a rounded rectangle in the ramp plane.
    distances = np.sum(np.abs(coords)**5.5,axis=1)**(1/5.5)
    rectangle = coords / distances[:,None]
    t = np.clip((rectangle[:,1]+1)*.5,0,1)
    target = np.column_stack((width*rectangle[:,0],base_y+(top_y-base_y)*t,front-depth*t))
    shift = target-edge

    for mesh in (cabin,panel):
        # The fixed skin and ramp share the transformation at the cut. The
        # radius limits the reshaping to the opening and preserves the boom.
        near = np.flatnonzero((mesh.vertices[:,2] < front+.3) &
                              (mesh.vertices[:,2] > rear-.62) &
                              (mesh.vertices[:,1] < top_y+.3))
        for vertex in near:
            distance = np.linalg.norm(edge-mesh.vertices[vertex],axis=1)
            closest = np.argmin(distance)
            if distance[closest] < 1e-7:
                mesh.vertices[vertex] += shift[closest]
                continue
            weights = np.maximum(1-distance/.57,0)**3 / distance**2
            total = weights.sum()
            if total > 0:
                mesh.vertices[vertex] += ((weights @ shift)/total *
                                           max(0,1-distance[closest]/.57)**2)
    return target, (top_y-base_y)/depth


def _aperture(rim):
    center = np.mean(rim,axis=0)
    return np.asarray(sorted(rim,key=lambda p: np.arctan2(p[2]-center[2],p[0]-center[0])))


def _trim(edge, inner, name):
    from mpx.mesh import Mesh

    vertices, triangles = [], []
    for i, point in enumerate(edge):
        j = (i+1)%len(edge)
        k = len(vertices)
        vertices.extend([point,edge[j],inner[j],inner[i]])
        triangles.extend([(k,k+1,k+2),(k,k+2,k+3)])
    count = len(triangles)
    return Mesh(vertices,triangles,[0]*count,[0]*count,[FRAME],[name])


def _ramp_interior(edge, slope):
    from mpx.mesh import Mesh, merge

    # The inner deck follows the cut contour on a plane without the shell's bulge.
    deck = edge + np.array([0,.105,.038])
    center = np.mean(deck,axis=0)
    vertices = [*deck,center]
    triangles = [(len(deck),(i+1)%len(deck),i) for i in range(len(deck))]
    materials = [0]*len(triangles)

    # Fit the anti-slip strips inside the rounded deck outline.
    for z in np.linspace(deck[:,2].min()+.19,deck[:,2].max()-.25,11):
        coordinates = []
        for a,b in zip(deck,np.roll(deck,-1,axis=0)):
            if (a[2] <= z < b[2]) or (b[2] <= z < a[2]):
                coordinates.append(a[0]+(b[0]-a[0])*(z-a[2])/(b[2]-a[2]))
        width = max(coordinates)-.088
        y = center[1] - slope*(z-center[2]) + .019
        k = len(vertices)
        vertices.extend([(-width,y,z),(width,y,z),(width,y-.019*slope,z+.019),
                         (-width,y-.019*slope,z+.019)])
        triangles.extend([(k,k+2,k+1),(k,k+3,k+2)])
        materials.extend((1,1))
    plate = Mesh(vertices,triangles,materials,[0]*len(triangles),[DECK,FRAME],["ramp_deck"])
    return merge(plate,_trim(edge,deck,"ramp_edge"))


def fit_aft(vehicle, hull, lower_profile):
    from mpx.mesh import merge

    shell = _shell(lower_profile)
    ramp = next((node for node in vehicle.nodes if node.name == "medical_ramp"), None)
    if ramp is None:
        hull.mesh = merge(hull.mesh,shell)
        return
    cabin, panel, opening = _medical_cut(shell)
    outline, slope = _square_aperture(cabin,panel,opening)
    edge = _aperture(outline)
    deck = _ramp_interior(edge,slope)
    # A thin seam around the closed door makes it distinguishable from the fixed skin.
    center = np.mean(outline,axis=0)
    for mesh in (panel,deck):
        mesh.vertices[:] = center + (mesh.vertices-center)*.982 - HINGE
    frame = _trim(edge,edge+np.array([0,.046,.065]),"ramp_sill")
    hull.mesh = merge(hull.mesh,cabin,frame)
    ramp.mesh = merge(ramp.mesh,panel,deck)
