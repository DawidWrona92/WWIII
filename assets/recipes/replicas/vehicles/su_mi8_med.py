"""Mi-8T sanitarny: nosze w dwóch rzędach, czerwone krzyże, tył kadłuba opuszczany jako rampa (rozwiązanie na potrzeby gry)."""
from mi8 import Mi8, P, RAMP


class Replica(Mi8):
    NUMBER, MEDICAL = "", True
    NODES = {**Mi8.NODES, "medical_ramp": RAMP}

    def doors(self, shell):
        rear = [P(1718, 576), P(2120, 566), P(2120, 900), P(1588, 900), P(1588, 872)]
        taken = [shell.take(way, rear) for way in "lr"]
        ramp = [m.mesh("paint") for m in taken] + [self.inside(m) for m in taken]
        a, b = (RAMP[1] + .01, RAMP[2] - .02), (1.70, -2.05)
        ramp += [self.loft([[(x, y - q, z) for x, q in ((1.10*k, 0), (-1.10*k, 0), (-1.10*k, .03), (1.10*k, .03), (1.10*k, 0))] for (y, z), k in ((a, 1.), (b, .62))], "deck")]
        for t in (.12, .28, .44, .60, .76, .92):
            y, z = a[0] + (b[0] - a[0])*t, a[1] + (b[1] - a[1])*t
            ramp.append(self.box((0, y + .012, z), (1.2, .02, .035), "steel", (20, 0, 0), .004))
        return {"medical_ramp": ramp}

    def inside(self, shell):
        """Wykładzina: to samo poszycie 3 cm głębiej, odwrócone do środka."""
        m = shell.mesh("liner", -.03)
        m.triangles = m.triangles[:, ::-1]
        m.normals = -m.normals
        return m

    def cabin(self):
        return []

    def litter(self, at, blanket):
        x, y, z = at
        q = [self.tube([(x + s*.27, y, z - 1.0), (x + s*.27, y, z + 1.0)], .018, "steel", 6) for s in (1, -1)] + [self.box((x, y + .005, z), (.52, .02, 1.75), "seat", bevel=.006)]
        if blanket:
            q += [self.box((x, y + .07, z - .10), (.46, .11, 1.35), "cloth", bevel=.045), self.box((x, y + .07, z + .76), (.36, .10, .24), "white", bevel=.04)]
        return q

    def kit(self):
        out = []
        for s in (1, -1):
            for z in (1.35, 3.55):
                for y in (1.20, 1.62, 2.04):
                    out += self.litter((s*.76, y, z), y < 2 and (z < 2) == (s > 0))
                out += [self.tube([(s*.47, .96, z + k), (s*.47, 2.55, z + k)], .018, "steel", 6) for k in (-.8, .8)]
        return out + [self.box((.0, 1.15, 4.75), (.5, .4, .3), "white", bevel=.02)]


Replica.MATERIALS = {**Mi8.MATERIALS, "deck": dict(color=(70, 74, 64), rough=.9, dust=.3)}
