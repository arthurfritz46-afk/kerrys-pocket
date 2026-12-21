#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
================================================================================
 GENERATEUR DE MODELE 3D ANATOMIQUE — SCAPULA DROITE (OMOPLATE)
================================================================================
 Methode : champ de distance signe (SDF) construit a partir de primitives
 anatomiques -> Marching Cubes (scikit-image) -> lissage Taubin -> decimation
 -> classification anatomique des regions (couleurs de sommets) -> export GLB.

 Repere (os droit, vue posterieure) :
   +X = lateral (vers la glene)   -X = medial (bord vertebral)
   +Y = superieur (angle sup.)   -Y = inferieur (angle inf.)
   +Z = anterieur (face costale)  -Z = posterieur (face dorsale)

 Conventions de couleurs (modeles anatomiques classiques) :
   ROUGE  = ORIGINE musculaire    BLEU = INSERTION musculaire
   TURQUOISE / BLEU PALE = surface articulaire (cartilage)
================================================================================
"""
import math
import os
import sys
import time

import numpy as np
from scipy import ndimage
import skimage.measure as measure
import trimesh
import fast_simplification

# ---------------------------------------------------------------- parametres
H = 0.75                      # pas de la grille (mm)
X0, X1 = -88.0, 134.0
Y0, Y1 = -102.0, 92.0
Z0, Z1 = -38.0, 72.0
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT_DIR = os.path.join(ROOT, "assets")
PREV_DIR = os.path.join(ROOT, "previews")

# ------------------------------------------------------------- utilitaires math
def smin(a, b, k):
    h = np.clip(0.5 + 0.5 * (b - a) / k, 0.0, 1.0)
    return b * (1.0 - h) + a * h - k * h * (1.0 - h)

def smax(a, b, k):
    return -smin(-a, -b, k)

def sstep(e0, e1, x):
    t = np.clip((x - e0) / (e1 - e0), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)

def sd_ellipsoid(p, c, r, rot_y=0.0):
    q = p - np.asarray(c, dtype=np.float64)[:, None, None, None]
    if rot_y:
        a = math.radians(rot_y)
        ca, sa = math.cos(a), math.sin(a)
        x = q[0] * ca - q[2] * sa
        z = q[0] * sa + q[2] * ca
        q = np.stack([x, q[1], z])
    k0 = np.sqrt((q[0] / r[0]) ** 2 + (q[1] / r[1]) ** 2 + (q[2] / r[2]) ** 2)
    k1 = np.sqrt((q[0] / r[0] ** 2) ** 2 + (q[1] / r[1] ** 2) ** 2 + (q[2] / r[2] ** 2) ** 2)
    return k0 * (k0 - 1.0) / np.maximum(k1, 1e-9)

def sd_round_cone(p, a, b, ra, rb):
    """Cone arrondi (rayons ra -> rb), formule d'Inigo Quilez, vectorisee."""
    a = np.asarray(a, dtype=np.float64)
    b = np.asarray(b, dtype=np.float64)
    ba = b - a
    L2 = float(ba @ ba)
    rr = ra - rb
    a2 = L2 - rr * rr
    il2 = 1.0 / max(L2, 1e-9)
    pa = p - a[:, None, None, None]
    y = (pa * ba[:, None, None, None]).sum(axis=0)
    z = y - L2
    xv = pa * L2 - ba[:, None, None, None] * y
    x2 = (xv * xv).sum(axis=0)
    y2 = y * y * L2
    z2 = z * z * L2
    k = math.copysign(rr * rr, rr) * x2
    d1 = np.sqrt(np.maximum(x2 + z2, 0.0)) * il2 - rb
    d2_ = np.sqrt(np.maximum(x2 + y2, 0.0)) * il2 - ra
    d3 = (np.sqrt(np.maximum(x2 * a2 * il2, 0.0)) + y * rr) * il2 - ra
    return np.where(np.sign(z) * a2 * z2 > k, d1,
                    np.where(np.sign(y) * a2 * y2 < k, d2_, d3))

def poly_sdf_2d(X, Y, pts):
    """SDF 2D d'un polygone (negatif a l'interieur)."""
    n = len(pts)
    dmin = np.full(np.shape(X), 1e9, dtype=np.float64)
    inside = np.zeros(np.shape(X), dtype=bool)
    for i in range(n):
        ax, ay = pts[i]
        bx, by = pts[(i + 1) % n]
        vx, vy = bx - ax, by - ay
        wx = X - ax
        wy = Y - ay
        t = np.clip((wx * vx + wy * vy) / (vx * vx + vy * vy), 0.0, 1.0)
        dx = wx - t * vx
        dy = wy - t * vy
        dmin = np.minimum(dmin, np.sqrt(dx * dx + dy * dy))
        cond = ((ay > Y) != (by > Y)) & (X < (bx - ax) * (Y - ay) / (by - ay + 1e-12) + ax)
        inside ^= cond
    return np.where(inside, -dmin, dmin)

def dist_to_polyline(V, pts):
    """Distance euclidienne de points (N,3) a une polyligne 3D."""
    best = np.full(len(V), 1e9)
    for i in range(len(pts) - 1):
        a = np.asarray(pts[i], dtype=np.float64)
        b = np.asarray(pts[i + 1], dtype=np.float64)
        ba = b - a
        L2 = float(ba @ ba)
        t = np.clip(((V - a) @ ba) / max(L2, 1e-9), 0.0, 1.0)
        d = np.linalg.norm(V - (a + t[:, None] * ba), axis=1)
        best = np.minimum(best, d)
    return best

# ------------------------------------------------------------- geometrie 2D
# Contour de la scapula droite (vue posterieure), mm
OUTLINE = [
    (-66.0, 74.0),   # angle superieur
    (-40.0, 79.0),   # bord superieur
    (-14.0, 78.0),
    (6.0, 72.0),     # encoche scapulaire / racine coracoide
    (40.0, 47.0),    # bord superieur descendant vers le col
    (68.0, 26.0),    # tubercule supraglenoidal (rim posterosuperieur)
    (84.0, 8.0),     # rim glene (vus de dos : bande laterale)
    (84.0, -6.0),
    (74.0, -17.0),   # tubercule infraglenoidal
    (44.0, -52.0),   # bord lateral (axillaire)
    (6.0, -78.0),
    (-56.0, -94.0),  # angle inferieur
    (-62.0, -40.0),  # bord medial (vertebral)
    (-66.0, 20.0),
]

# Polyligne du processus coracoide (pour les couleurs)
CORACOID_PATH = [(4.0, 70.0, -2.0), (8.0, 79.0, 12.0), (16.0, 75.0, 30.0),
                 (25.0, 66.0, 44.0), (33.0, 58.0, 52.0)]

def spine_y(x):
    """Ligne de l'epine de la scapula (y en fonction de x)."""
    return 30.0 + 0.115 * (x + 63.0)

def zc_fn(X, Y):
    """Surface moyenne du lame (medial anterieur + hemi-inferieur anterieur)."""
    return -0.22 * X + 0.09 * np.maximum(0.0, -Y)

def half_t_fn(d2, X, Y):
    """Demi-epaisseur : fin au centre, epais aux bords, col renforce."""
    s_edge = 1.0 - sstep(2.0, 26.0, -d2)
    ht = 2.40 + 2.35 * np.power(s_edge, 1.3)
    wY = np.clip(sstep(-34.0, -24.0, Y) - sstep(30.0, 40.0, Y), 0.0, 1.0)
    ht = ht + 3.6 * sstep(30.0, 46.0, X) * wY                 # col
    ht = ht + 1.7 * s_edge * sstep(25.0, 50.0, X) * (1.0 - sstep(-10.0, 12.0, Y))  # bord axillaire
    return ht

def fossa_carves(X, Y):
    """Creux des fosses (mm) : subscapulaire (ant.), supra/infra-epineuses (post.)."""
    gA = np.exp(-0.5 * (((X + 18.0) / 58.0) ** 2 + ((Y + 6.0) / 60.0) ** 2))
    maskA = 1.0 - sstep(48.0, 66.0, Y)
    carvA = 1.30 * gA * maskA
    sy = spine_y(X)
    gInf = (np.exp(-0.5 * ((X / 56.0) ** 2 + ((Y + 22.0) / 44.0) ** 2))
            * (1.0 - sstep(sy - 2.0, sy + 8.0, Y)))
    gSup = (np.exp(-0.5 * (((X + 6.0) / 46.0) ** 2 + ((Y - 55.0) / 15.0) ** 2))
            * sstep(sy + 3.0, sy + 11.0, Y) * (1.0 - sstep(62.0, 74.0, Y)))
    carvP = 1.18 * gInf + 0.95 * gSup
    tot = carvA + carvP
    sc = np.minimum(1.0, 1.25 / np.maximum(tot, 1e-9))
    return carvA * sc, carvP * sc

def fbm(shape, seed=0):
    """Bruit lisse multi-octaves (grilles aleatoires + zoom cubique)."""
    rng = np.random.default_rng(seed)
    out = np.zeros(shape, dtype=np.float64)
    amp, tot = 1.0, 0.0
    for cell in (40, 16, 7):
        ns = [max(4, int(np.ceil(s / cell)) + 2) for s in shape]
        g = rng.standard_normal(ns)
        z = ndimage.zoom(g, [s / n for s, n in zip(shape, ns)], order=3)
        z = _fit(z, shape)
        out += amp * z
        tot += amp
        amp *= 0.55
    return out / tot

def _fit(z, shape):
    """Recadre un tableau a la taille visee (crop ou replissage par bords)."""
    out = np.zeros(shape)
    slices = []
    src = []
    for s, sz in zip(shape, z.shape):
        if sz >= s:
            off = (sz - s) // 2
            slices.append(slice(off, off + s))
            src.append(slice(0, s))
        else:
            slices.append(slice(0, sz))
            src.append(slice(0, sz))
    out[tuple(slices)] = z[tuple(src)]
    # complements par repetition du bord
    for ax in range(len(shape)):
        if z.shape[ax] < shape[ax]:
            idx = [slice(None)] * len(shape)
            idx[ax] = slice(z.shape[ax], shape[ax])
            fill = [slice(None)] * len(shape)
            fill[ax] = slice(z.shape[ax] - 1, z.shape[ax])
            out[tuple(idx)] = out[tuple(fill)]
    return out

# ------------------------------------------------------------- champ de distance
def back_surface_z(px, py):
    """Z de la surface posterieure en un point (scalaire)."""
    d2v = float(poly_sdf_2d(np.array([[px]]), np.array([[py]]), OUTLINE)[0, 0])
    zcv = float(zc_fn(np.array([[px]]), np.array([[py]]))[0, 0])
    htv = float(half_t_fn(np.array([[d2v]]), np.array([[px]]), np.array([[py]]))[0, 0])
    _, cP = fossa_carves(np.array([[px]]), np.array([[py]]))
    return zcv - htv + float(cP[0, 0])

def build_sdf():
    t0 = time.time()
    xs = np.arange(X0, X1, H)
    ys = np.arange(Y0, Y1, H)
    zs = np.arange(Z0, Z1, H)
    X, Y, Z = np.meshgrid(xs, ys, zs, indexing="ij")
    print(f"  grille : {X.shape} = {X.size / 1e6:.1f} M voxels", flush=True)
    P = np.stack([X, Y, Z])

    # ---- 1. lame : contour 2D extrude entre deux surfaces courbees ----
    d2 = poly_sdf_2d(X, Y, OUTLINE)
    zc = zc_fn(X, Y)
    half_t = half_t_fn(d2, X, Y)
    carvA, carvP = fossa_carves(X, Y)
    z_front = zc + half_t - carvA
    z_back = zc - half_t + carvP
    d_slab = np.maximum(Z - z_front, z_back - Z)
    d = smax(d2, d_slab, 2.2)

    # ---- 2. epine de la scapula (crete posterieure) ----
    sp_pts = [(-63.0, 27.0), (-40.0, 30.0), (-15.0, 33.0), (10.0, 36.0),
              (30.0, 39.0), (46.0, 42.0)]
    centers = [(px, py, back_surface_z(px, py) - 1.2) for (px, py) in sp_pts]
    d_spine = None
    for i in range(len(centers) - 1):
        ra = 5.2 - 0.6 * i / (len(centers) - 2)
        rb = 5.2 - 0.6 * (i + 1) / (len(centers) - 2)
        seg = sd_round_cone(P, centers[i], centers[i + 1], ra, rb)
        d_spine = seg if d_spine is None else smin(d_spine, seg, 3.0)
    d = smin(d, d_spine, 3.0)

    # ---- 3. acromion (plateau aplat, continue l'epine, surplombe la glene) ----
    acrom = [
        ((58.0, 43.5, -18.0), (15.0, 3.6, 14.0), 12.0),
        ((82.0, 42.5, -15.5), (16.0, 3.6, 16.0), 32.0),
        ((106.0, 37.5, -7.0), (14.0, 3.6, 15.0), 55.0),
    ]
    d_acro = None
    for c, r, rot in acrom:
        e = sd_ellipsoid(P, c, r, rot_y=rot)
        d_acro = e if d_acro is None else smin(d_acro, e, 7.0)
    d = smin(d, d_acro, 4.5)

    # ---- 4. processus coracoide (crochet anterieur) ----
    cora_r = [7.0, 6.4, 6.0, 5.4, 4.6]
    d_cora = None
    for i in range(len(CORACOID_PATH) - 1):
        seg = sd_round_cone(P, CORACOID_PATH[i], CORACOID_PATH[i + 1], cora_r[i], cora_r[i + 1])
        d_cora = seg if d_cora is None else smin(d_cora, seg, 3.0)
    d = smin(d, d_cora, 3.0)

    # ---- 5. encoche scapulaire (U dans le bord superieur) ----
    zc_notch = float(zc_fn(np.array([[[-10.0]]]), np.array([[[79.5]]]))[0, 0, 0])
    notch = sd_ellipsoid(P, (-10.0, 79.5, zc_notch), (8.0, 9.0, 12.0))
    d = smax(d, -notch, 1.5)

    # ---- 6. angle glenoidal : col + plateforme en poire + cup concave ----
    gl_ell = [
        ((80.0, -4.0, -15.0), (7.6, 10.0, 12.6)),
        ((80.0, 8.0, -15.0), (6.6, 8.6, 11.6)),
    ]
    d_gl = None
    for c, r in gl_ell:
        e = sd_ellipsoid(P, c, r)
        d_gl = e if d_gl is None else smin(d_gl, e, 3.0)
    d = smin(d, d_gl, 3.0)
    n = np.array([0.93, 0.10, 0.36])
    n = n / np.linalg.norm(n)
    # sphere de taille moyenne : creuse une vraie cup concave (~4 mm) avec un bourrelet
    R = 23.0
    cup_c = np.array([80.0, 2.0, -15.0]) + n * (R + 4.0)
    d_cup = np.sqrt(((P - cup_c[:, None, None, None]) ** 2).sum(axis=0)) - R
    d = smax(d, -d_cup, 1.0)

    # tubercules supraglenoidal / infraglenoidal
    d = smin(d, sd_ellipsoid(P, (76.5, 17.0, -11.0), (5.5, 5.5, 5.5)), 2.5)
    d = smin(d, sd_ellipsoid(P, (75.5, -16.0, -15.0), (5.5, 5.5, 5.5)), 2.5)

    # ---- 7. micro-relief osseux (realisme) ----
    amp = 0.30 + 0.40 * np.exp(-0.5 * ((X / 60.0) ** 2 + ((Y + 20.0) / 55.0) ** 2))
    d = d + amp * fbm(X.shape, seed=7)

    print(f"  SDF construit en {time.time() - t0:.1f}s", flush=True)
    return d

# ------------------------------------------------------------- maillage
def sdf_to_mesh(d):
    t0 = time.time()
    verts, faces, _, _ = measure.marching_cubes(d, level=0.0, spacing=(H, H, H))
    verts = verts + np.array([X0, Y0, Z0])
    print(f"  marching cubes : {len(verts)} sommets, {len(faces)} tris ({time.time() - t0:.1f}s)", flush=True)
    mesh = trimesh.Trimesh(vertices=verts, faces=faces, process=False)
    trimesh.smoothing.filter_taubin(mesh, iterations=6, lamb=0.5, nu=0.53)
    target_faces = 130000
    if len(mesh.faces) > target_faces:
        pts, fcs = fast_simplification.simplify(
            np.asarray(mesh.vertices, dtype=np.float32),
            np.asarray(mesh.faces, dtype=np.int32),
            target_reduction=1.0 - target_faces / len(mesh.faces))
        mesh = trimesh.Trimesh(vertices=pts, faces=fcs, process=False)
    try:
        mesh.update_faces(mesh.nondegenerate_faces())
    except Exception:
        pass
    mesh.remove_unreferenced_vertices()
    mesh.fix_normals()
    print(f"  maillage final : {len(mesh.vertices)} sommets, {len(mesh.faces)} tris", flush=True)
    return mesh

# ------------------------------------------------------------- couleurs anatomiques
IVORY = np.array([0.93, 0.88, 0.74])
RED_O = np.array([0.86, 0.20, 0.14])     # origine
RED_O2 = np.array([0.94, 0.42, 0.14])    # origine (variante)
RED_O3 = np.array([0.78, 0.12, 0.32])    # origine (variante foncee)
BLUE_I = np.array([0.10, 0.34, 0.82])    # insertion
BLUE_I2 = np.array([0.16, 0.55, 0.92])   # insertion (variante)
CART = np.array([0.70, 0.90, 0.93])      # cartilage
LABRUM = np.array([0.42, 0.74, 0.80])    # bourrelet

def classify_colors(mesh):
    V = np.asarray(mesh.vertices, dtype=np.float64)
    N = np.asarray(mesh.vertex_normals, dtype=np.float64)
    X, Y, Z = V[:, 0], V[:, 1], V[:, 2]
    n = len(V)

    d2 = poly_sdf_2d(X, Y, OUTLINE)
    inside = d2 < 4.0
    posterior = N[:, 2] < -0.15
    anterior = N[:, 2] > 0.15
    sy = spine_y(X)

    col = np.tile(IVORY, (n, 1))
    # teinte os variable (realisme) + fosses legerement plus sombres
    col *= (0.945 + 0.055 * np.sin(X * 0.17) * np.cos(Y * 0.13))[:, None]
    _, carvP = fossa_carves(X, Y)
    col *= (1.0 - 0.10 * np.clip(carvP, 0, 1.5) / 1.5)[:, None]

    # --- voisinetage des sommets + bruit 3D pour les bords des zones ---
    from scipy import sparse as _sp
    E = np.asarray(mesh.faces)[:, [0, 1, 1, 2, 2, 0]].reshape(-1, 2)
    A = _sp.coo_matrix((np.ones(E.shape[0]), (E[:, 0], E[:, 1])), shape=(n, n))
    dgr = np.asarray(A.sum(1)).ravel()
    dgr[dgr == 0] = 1.0
    Wavg = _sp.diags(1.0 / dgr) @ A
    _rng = np.random.default_rng(7)
    coarse = ndimage.gaussian_filter(_rng.standard_normal((30, 30, 30)), 2.0)
    span = (V.max(0) - V.min(0)) + 1e-9
    coords = ((V - V.min(0)) / span).T * 29.0
    nz = ndimage.map_coordinates(coarse, coords, order=1)
    nz /= (np.abs(nz).max() + 1e-9)

    def soften(w, iters=3, k=0.62):
        w = np.clip(w, 0.0, 1.0)
        for _ in range(iters):
            w = (1.0 - k) * w + k * (Wavg @ w)
        return w

    def paint(mask, color, strength=1.0):
        # bords feutres + irreguliers (carte d'insertion realiste, pas de
        # rectangles a bords vifs)
        w = np.asarray(mask, dtype=np.float64)
        w = soften(w, 2, 0.55)
        band = (w > 0.04) & (w < 0.96)
        w = np.clip(w + nz * 0.55 * band, 0.0, 1.0)
        w = soften(w, 3, 0.62) * strength
        col[:] = col * (1.0 - w[:, None]) + color * w[:, None]

    d_cor = dist_to_polyline(V, CORACOID_PATH)

    # ===================== ORIGINES (rouges) =====================
    # fosse supra-epineuse : m. supra-epineux
    m = inside & posterior & (Y > sy + 6) & (X < 56) & (Y < 78)
    paint(m, RED_O)
    # fosse infra-epineuse : m. infra-epineux
    m = inside & posterior & (Y < sy - 4) & (X < 52) & (Y > -96)
    paint(m, RED_O2)
    # petit rond : bord lateral posterieur superieur
    m = posterior & (X > 34) & (Y < 8) & (Y > -62) & (d2 < 16)
    paint(m, RED_O3, 0.95)
    # grand rond : angle inferieur posterieur + bord lateral inferieur
    m = posterior & (Y < -58) & (X > -66) & (d2 < 30)
    paint(m, RED_O3, 0.9)
    # rhomboides + piege : bord medial posterieur
    m = posterior & (X < -52) & (Y < 70) & (d2 < 22)
    paint(m, RED_O2, 0.95)
    # levateur du trapeze : angle superieur posterieur
    m = posterior & (Y > 62) & (X < -38)
    paint(m, RED_O, 0.95)
    # deltoide : epine + acromion
    m = ((posterior | (N[:, 1] > 0.35)) & (X < 124) &
         (np.abs(Y - spine_y(X)) < 14) | ((X > 50) & (Y > 26) & (d_cor > 11)))
    paint(m, RED_O, 0.95)
    # subscapulaire : fosse subscapulaire (anterieure)
    gA = np.exp(-0.5 * (((X + 18.0) / 58.0) ** 2 + ((Y + 6.0) / 60.0) ** 2))
    no_medial = ~((X < -46.0) & (d2 < 30.0))
    m = inside & anterior & (gA > 0.30) & no_medial
    paint(m, RED_O2, 0.98)
    # coracoide : biceps court + coracobrachial (hors bord medial)
    m = (d_cor < 11.0) & (Z > 6.0) & ~((N[:, 0] < -0.2) & (Z > 18.0))
    paint(m, RED_O, 0.98)
    # tubercule supraglenoidal : biceps long | infraglenoidal : triceps long
    paint(np.linalg.norm(V - [76.5, 17.0, -11.0], axis=1) < 9.5, RED_O, 0.95)
    paint(np.linalg.norm(V - [75.5, -16.0, -15.0], axis=1) < 9.5, RED_O, 0.95)

    # ===================== INSERTIONS (bleues) =====================
    # grand dentele : bande sur le bord medial anterieur + deux angles
    m = anterior & (d2 < 25.0) & (X < -38.0) & (Y < 68.0)
    paint(m, BLUE_I, 0.97)
    d_sup = np.sqrt((X + 66.0) ** 2 + (Y - 74.0) ** 2)
    m = anterior & (d_sup < 42.0) & (d2 < 34.0)
    paint(m, BLUE_I, 0.95)
    d_inf = np.sqrt((X + 56.0) ** 2 + (Y + 94.0) ** 2)
    m = anterior & (d_inf < 52.0) & (d2 < 34.0)
    paint(m, BLUE_I, 0.95)
    # pectoral petit : bord medial + surface superieure du coracoide
    m = (d_cor < 11.0) & (Z > 6.0) & (((N[:, 0] < -0.2) & (Z > 18.0)) | (N[:, 1] > 0.45))
    paint(m, BLUE_I2, 0.97)

    # ===================== SURFACES ARTICULAIRES =====================
    # cavite glenoidale (cartilage)
    m = (X > 76.0) & (N[:, 0] > 0.55) & (Y > -15.5) & (Y < 17.5)
    paint(m, CART, 1.0)
    # bourrelet (labrum) : pourtour de la glene
    dts = np.minimum(np.linalg.norm(V - [76.5, 17.0, -11.0], axis=1),
                     np.linalg.norm(V - [75.5, -16.0, -15.0], axis=1))
    m = ((X > 73.5) & (X < 90.0) & (N[:, 0] <= 0.55) & (N[:, 0] > -0.4) &
         (Y > -17.5) & (Y < 19.5) & (d2 < 30) & (dts > 9.0))
    paint(m, LABRUM, 0.9)
    # facette acromioclaviculaire
    m = (X > 107.0) & (N[:, 0] > 0.45) & (Y > 27.0) & (Y < 50.0)
    paint(m, CART, 1.0)

    return np.clip(col, 0.0, 1.0)

# ------------------------------------------------------------- rendu de controle
def render_preview(mesh, colors, eye, out_path, size=760):
    """Rasterizer z-buffer maison (numpy) pour verifier l'anatomie hors navigateur."""
    from PIL import Image
    V = np.asarray(mesh.vertices, dtype=np.float64)
    F = np.asarray(mesh.faces)
    eye = np.asarray(eye, dtype=np.float64)
    eye = eye / np.linalg.norm(eye)
    target = np.array([8.0, -6.0, 0.0])
    cam_pos = target + eye * 430.0
    zax = cam_pos - target
    zax = zax / np.linalg.norm(zax)
    xax = np.cross([0.0, 1.0, 0.0], zax)
    xax = xax / np.linalg.norm(xax)
    yax = np.cross(zax, xax)
    R = np.stack([xax, yax, zax])
    Pc = (V - cam_pos) @ R.T
    depth = -Pc[:, 2]
    ok = depth > 1.0
    f = 950.0
    sx = size / 2 + f * Pc[:, 0] / np.maximum(depth, 1e-6)
    sy = size / 2 - f * Pc[:, 1] / np.maximum(depth, 1e-6)
    # fond degrade
    yy = np.linspace(0.10, 0.26, size)[:, None]
    img = np.empty((size, size, 3))
    img[..., 0] = yy * 0.72
    img[..., 1] = yy * 0.83
    img[..., 2] = yy * 1.15
    img = np.broadcast_to(img, (size, size, 3)).copy()
    zbuf = np.full((size, size), 1e9)
    # lumiere type "headlight" directionnee depuis la camera (pour bien voir les couleurs)
    light = np.asarray(eye, dtype=np.float64) * 0.75 + np.array([0.0, 0.5, 0.0])
    light = light / np.linalg.norm(light)
    for i0, i1, i2 in F:
        if not (ok[i0] or ok[i1] or ok[i2]):
            continue
        # culling : normale face a la camera
        n = np.cross(V[i1] - V[i0], V[i2] - V[i0])
        nn = np.linalg.norm(n)
        if nn < 1e-9:
            continue
        n = n / nn
        if n @ (cam_pos - V[i0]) <= 0:
            continue
        ax, ay, bx, by, cx, cy = sx[i0], sy[i0], sx[i1], sy[i1], sx[i2], sy[i2]
        x0 = int(max(0, math.floor(min(ax, bx, cx))))
        x1 = int(min(size - 1, math.ceil(max(ax, bx, cx))))
        y0 = int(max(0, math.floor(min(ay, by, cy))))
        y1 = int(min(size - 1, math.ceil(max(ay, by, cy))))
        if x1 < x0 or y1 < y0:
            continue
        gx = np.arange(x0, x1 + 1) + 0.5
        gy = np.arange(y0, y1 + 1) + 0.5
        GX, GY = np.meshgrid(gx, gy)
        den = (by - cy) * (ax - cx) + (cx - bx) * (ay - cy)
        if abs(den) < 1e-12:
            continue
        l0 = ((by - cy) * (GX - cx) + (cx - bx) * (GY - cy)) / den
        l1 = ((cy - ay) * (GX - cx) + (ax - cx) * (GY - cy)) / den
        l2 = 1.0 - l0 - l1
        mask = (l0 >= 0) & (l1 >= 0) & (l2 >= 0)
        if not mask.any():
            continue
        z = l0 * depth[i0] + l1 * depth[i1] + l2 * depth[i2]
        sub_z = zbuf[y0:y1 + 1, x0:x1 + 1]
        upd = mask & (z < sub_z)
        if not upd.any():
            continue
        lam = max(0.0, float(n @ light)) * 0.85 + 0.30
        c = np.clip((colors[i0] + colors[i1] + colors[i2]) / 3.0 * lam, 0, 1)
        img[y0:y1 + 1, x0:x1 + 1][upd] = c
        sub_z[upd] = z[upd]
    Image.fromarray((img * 255).astype(np.uint8)).save(out_path)
    print(f"  apercu -> {os.path.basename(out_path)}", flush=True)

# ------------------------------------------------------------- principal
def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    os.makedirs(PREV_DIR, exist_ok=True)
    print("== 1/4 Generation du SDF anatomique ==")
    d = build_sdf()
    print("== 2/4 Marching cubes + lissage + decimation ==")
    mesh = sdf_to_mesh(d)
    print("== 3/4 Classification anatomique (couleurs) ==")
    colors = classify_colors(mesh)
    mesh.visual.vertex_colors = (np.clip(colors, 0, 1) * 255).astype(np.uint8)
    # Le modele est construit en miroir : on inverse X pour obtenir une omoplate DROITE
    v = np.array(mesh.vertices)
    v[:, 0] *= -1.0
    mesh.vertices = v
    mesh.fix_normals()
    glb = os.path.join(OUT_DIR, "scapula.glb")
    ply = os.path.join(OUT_DIR, "scapula.ply")
    mesh.export(ply)
    # three.js interprete COLOR_0 comme des couleurs LINEAIRES : convertir
    # sRGB -> linaires pour que les rouges/bleus s'affichent aussi vifs que
    # sur les apercus Python (qui, eux, affichent le sRGB brut).
    lin = np.where(colors <= 0.04045, colors / 12.92,
                   ((colors + 0.055) / 1.055) ** 2.4)
    glb_mesh = mesh.copy()
    glb_mesh.visual.vertex_colors = (np.clip(lin, 0, 1) * 255).astype(np.uint8)
    glb_mesh.export(glb)
    print(f"  export : scapula.glb ({os.path.getsize(glb) / 1e6:.1f} MB)")
    print("== 4/4 Apercus de controle ==")
    try:
        import PIL  # noqa
    except ImportError:
        os.system(f"{sys.executable} -m pip install --quiet pillow")
    views = {
        "posterior": (0.15, 0.12, -1.0),
        "anterior": (-0.1, 0.1, 1.0),
        "lateral": (-1.0, 0.12, 0.1),
        "superolateral": (-0.75, 0.7, -0.6),
    }
    for name, eye in views.items():
        render_preview(mesh, colors, eye, os.path.join(PREV_DIR, f"{name}.png"))
    print("== Termine ==")

if __name__ == "__main__":
    main()
