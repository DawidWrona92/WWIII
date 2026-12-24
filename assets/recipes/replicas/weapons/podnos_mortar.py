"""Moździerz 2B14 „Podnos” kal. 82 mm: okrągła wklęsła płyta, dwójnóg z kolumną, bezpiecznik podwójnego ładowania na wylocie.

Proporcje ze zdjęcia egzemplarza z wystawy (źródło w podnos_mortar.json); skala z kalibru. Długość lufy 1220 mm przyjęta, niezweryfikowana. Początek układu: ziemia pod gniazdem płyty."""
import numpy as np
import m224_mortar
from su_common import MATERIALS

L, UP = 1220., m224_mortar.UP


class Gun(m224_mortar.Gun):
    ID, REAR = "podnos_mortar", 0.
    SOCKETS = dict(muzzle=(0, 75 + L*np.sin(UP), L*np.cos(UP)))
    MATERIALS = MATERIALS

    def barrel(self):
        body = [(0, -30), (22, -26), (26, -8), (26, 14), (46, 26), (52, 40), (52, 116), (47, 126), (47, 520), (52, 522), (52, 556), (47, 558), (47, 860), (51, 862), (51, 890), (47, 892), (47, L - 150), (54, L - 146), (54, L - 100), (49, L - 96), (49, L - 70), (56, L - 64), (58, L), (50, L), (43, L - 60), (41, L - 220)]
        out = [self.turn(body, "od", 0, 30), self.turn([(41, L - 220), (0, L - 220)], "inside", 0, 26)]
        out += [self.plate([(L - 140, 50), (L - 60, 50), (L - 66, 68), (L - 134, 68)], 26, "od", bevel=4), self.rod([-66, 0, L - 118], [66, 0, L - 118], 11, "steel", 12), self.rod([60, 0, L - 118], [66, 34, L - 90], 9, "steel", 8)]
        return self.lean(out)

    def plate_(self):
        out = [self.column([(0, 34), (70, 36), (150, 52), (232, 84), (262, 98), (270, 92), (268, 80), (232, 66), (150, 30), (60, 12), (0, 12)], "od", 40), self.column([(0, 34), (52, 34), (56, 40), (56, 74), (40, 84), (0, 84)], "od", 24)]
        for a in range(0, 360, 60):                                                   # żebra i lemiesze od spodu
            s, c = np.sin(np.radians(a)), np.cos(np.radians(a))
            out.append(self.rod([s*60, 20, c*60], [s*240, 66, c*240], 12, "od", 8))
        for a in (35, 215):
            s, c = np.sin(np.radians(a)), np.cos(np.radians(a))
            out += [self.rod([s*262 - c*40, 98, c*262 + s*40], [s*286 - c*34, 128, c*286 + s*34], 5, "steel", 8), self.rod([s*286 - c*34, 128, c*286 + s*34], [s*286 + c*34, 128, c*286 - s*34], 5, "steel", 8), self.rod([s*286 + c*34, 128, c*286 - s*34], [s*262 + c*40, 98, c*262 - s*40], 5, "steel", 8)]
        return out

    def bipod(self):
        m, top = "steel", 760.
        a = np.array([0, 75 + top*np.sin(UP) - 52*np.cos(UP), top*np.cos(UP) + 52*np.sin(UP)])
        out = [self.rod(a + [-150, 0, 26], a + [130, 0, 26], 13, m, 12), self.rod(a + [-60, 0, 26], a + [80, 0, 26], 22, "od", 14), self.rod(a + [130, -22, 26], a + [130, 40, 26], 17, "od", 12), self.rod(a + [-150, 0, 26], a + [-176, 0, 26], 26, m, 12), self.rod(a + [-176, 22, 26], a + [-206, 22, 26], 8, "polymer", 10)]
        foot0, knee = a + [0, -430, 90], a + [0, -250, 62]
        out += [self.rod(a + [0, 0, 26], a + [0, -120, 42], 14, m, 12), self.rod(a + [0, -90, 38], foot0, 22, "od", 14), self.rod(foot0, foot0 + [0, -26, 6], 15, m, 10)]
        out += [self.rod(knee + [-46, 0, 0], knee + [46, 0, 0], 17, "od", 12)]
        feet = []
        for s in (-1, 1):
            foot = np.array([s*300, 26, knee[2] + 190])
            feet.append(foot)
            out += [self.rod(knee + [s*40, 0, 0], foot, 15, "od", 12), self.rod(foot + [0, 4, 0], foot + [0, -14, 0], 52, "od", 16), self.rod(foot + [0, -14, 0], foot + [0, -40, 8], 12, "od", 8)]
        chain = [feet[0]*(1 - t) + feet[1]*t + [0, 60 - 200*t*(1 - t)*.25, 0] for t in np.linspace(0, 1, 9)]
        out += [self.rod(p, q, 4, m, 6) for p, q in zip(chain[:-1], chain[1:])]
        mid = foot0*.6 + knee*.4                                                      # ramię poziomowania
        out += [self.rod(mid, knee + (feet[1] - knee)*.42, 11, m, 10)]
        eye = a + [-92, 66, -6]                                                       # celownik MPM-44M po lewej stronie celowniczego
        return out + [self.rod(eye - [0, 60, 0], eye, 12, m, 10), self.rod(eye + [0, 16, -58], eye + [0, 16, 52], 16, "polymer", 14), self.rod(eye - [30, 24, 0], eye + [34, -24, 0], 15, m, 12)]
