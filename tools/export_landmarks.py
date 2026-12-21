#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Exporte les reperes d'etiquettes 3D (landmarks) pour le visualiseur web.

Chaque repere est echantillonne sur le maillage final (coordonnees post-miroir,
c'est a-dire l'os droit tel qu'exporte dans scapula.glb).
"""
import json
import os

import numpy as np
import trimesh

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GLB = os.path.join(ROOT, "assets", "scapula.glb")
OUT = os.path.join(ROOT, "site", "data", "landmarks.json")

# (id, cible pre-miroir [x, y, z], direction normale desiree [x,y,z])
# Le maillage exporte est le miroir en X des coordonnees de conception.
LANDMARKS = [
    ("epine",            (-10.0, 33.0, -5.0),  (0.0, 0.2, -1.0)),
    ("acromion",         (88.0, 44.0, -17.0),  (0.0, 1.0, -0.2)),
    ("coracoide",        (16.0, 75.0, 32.0),   (0.0, 0.3, 1.0)),
    ("glene",            (83.0, 2.0, -13.0),   (1.0, 0.1, 0.3)),
    ("col",              (72.0, -4.0, -24.0),  (0.2, 0.0, -1.0)),
    ("fosse_supra",      (0.0, 55.0, -5.0),    (0.0, 0.0, -1.0)),
    ("fosse_infra",      (0.0, -25.0, -8.0),   (0.0, 0.0, -1.0)),
    ("fosse_subscap",    (-18.0, -6.0, 8.0),   (0.0, 0.0, 1.0)),
    ("bord_medial",      (-64.0, 0.0, 12.0),   (-0.5, 0.0, -1.0)),
    ("bord_lateral",     (30.0, -60.0, -8.0),  (0.3, 0.0, -1.0)),
    ("bord_superieur",   (-30.0, 76.0, 4.0),   (0.0, 0.4, -1.0)),
    ("encoche",          (-10.0, 74.0, 2.0),   (0.0, 0.6, -1.0)),
    ("angle_sup",        (-63.0, 70.0, 12.0),  (-0.3, 0.2, -1.0)),
    ("angle_inf",        (-54.0, -90.0, 18.0), (0.0, -0.3, -1.0)),
    ("tubercule_supra",  (77.0, 18.0, -9.0),   (0.6, 0.6, -0.4)),
    ("tubercule_infra",  (76.0, -17.0, -14.0), (0.6, -0.5, -0.4)),
]

def main():
    mesh = trimesh.load(GLB, force="mesh")
    V = np.asarray(mesh.vertices, dtype=np.float64)
    N = np.asarray(mesh.vertex_normals, dtype=np.float64)
    out = {}
    for lid, target, ndir in LANDMARKS:
        # la cible est en coords de conception (pre-miroir) : on la reflete aussi
        t = np.array(target, dtype=np.float64)
        t[0] *= -1.0
        nd = np.array(ndir, dtype=np.float64)
        if nd[0] != 0.0:
            nd[0] *= -1.0  # la normale desiree reflete aussi en X
        nd = nd / np.linalg.norm(nd)
        d = np.linalg.norm(V - t, axis=1)
        # prefere les sommets dont la normale va vers la direction desiree
        score = d - 25.0 * np.clip(N @ nd, 0.0, 1.0)
        i = int(np.argmin(score))
        p = V[i] + N[i] * 2.0   # leggerement en dehors de la surface
        out[lid] = [round(float(p[0]), 2), round(float(p[1]), 2), round(float(p[2]), 2)]
        print(f"{lid:16s} -> {out[lid]}  (dist {d[i]:.1f} mm)")
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(out, f, indent=1, ensure_ascii=False)
    print(f"ecrit : {OUT}")

if __name__ == "__main__":
    main()
