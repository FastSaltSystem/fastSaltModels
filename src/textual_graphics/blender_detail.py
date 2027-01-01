"""Reduce round pipe sweeps only when preparing a Blender viewing file.

Build and check geometry at full detail first. Call save_model at the end of
the builder. It replaces eligible meshes in memory, so reopen the full source
for any subsequent edits, analyses or different detail level.
"""
from pathlib import Path
import re

import bpy
import numpy as np


DEFAULT_DETAIL = "compact"
COMPACT = (12, 2.0)  # shell sides, maximum sampled path error in millimetres
PROFILES = {"fine": (48, .2), "balanced": (24, .45), "adaptive": (24, .45),
            "light": (16, 1.), "compact": COMPACT}
_BASIC = {"position", ".corner_vert", ".corner_edge", ".edge_verts", "sharp_face",
          ".select_vert", ".select_edge", ".select_poly"}
_MARK = "fast_salt_display_detail"


def add_detail_argument(parser):
    parser.add_argument("--detail", choices=("compact", "full"), default=DEFAULT_DETAIL,
                        help="Pipe mesh detail for the saved model (default: compact)")


def model_path(path, detail=DEFAULT_DETAIL):
    path = Path(path)
    if detail == "compact":
        return path
    if detail == "full":
        return path.with_name(path.stem + "-full.blend")
    raise ValueError(f"Unknown model detail {detail!r}")


# The original annular mesh has two 48-point rings at each path station.
# Accept only the exact winding/closing pattern, or the open 14-point sweeps.
def _faces(count, n, hollow):
    width = n * (2 if hollow else 1)
    i = np.arange((count-1)*width, dtype=np.int32)
    nxt = np.where(i%n == n-1, i+1-n, i+1)
    a = np.stack((i,nxt,nxt+width,i+width),axis=1)
    if hollow:
        a[i%width >= n] = a[i%width >= n, ::-1]
        i = np.arange(n, dtype=np.int32)
        nxt = (i+1)%n
        rim = np.stack((i,nxt,nxt+n,i+n),axis=1)
        a = np.concatenate([a, rim[:,::-1], rim+(count-1)*width])
    return a


def _candidate(m):
    if m.library or m.animation_data or any(a.name not in _BASIC for a in m.attributes):
        return None
    if len(m.vertices)<200 or not m.polygons:
        return None
    width = m.polygons[0].vertices[3] if len(m.polygons[0].vertices)==4 else 0
    if width not in (96,14) or len(m.vertices)%width:
        return None
    n = 48 if width==96 else 14
    count = len(m.vertices)//width
    if m.users != 1 or len(m.materials)!=1 or m.shape_keys or m.uv_layers or m.has_custom_normals:
        return None
    if len(m.loops)!=4*len(m.polygons) or m.color_attributes or m.keys():
        return None
    idx = np.empty(len(m.loops),dtype=np.int32)
    m.loops.foreach_get('vertex_index',idx)
    if not np.array_equal(idx,_faces(count,n,n==48).ravel()):
        return None
    smooth = np.empty(len(m.polygons),dtype=bool)
    m.polygons.foreach_get('use_smooth',smooth)
    if not smooth[:(count-1)*width].all() or smooth[(count-1)*width:].any():
        return None
    verts = np.empty(len(m.vertices)*3,dtype=np.float32)
    m.vertices.foreach_get('co',verts)
    return verts.reshape(count,width,3)


def _stations(arr, tolerance):
    # Bound the departure at every sampled surface point, including the inner wall.
    # For each section interpolate all its points at the same fraction of the chord.
    a = arr.astype(np.float64)
    keep = {0,len(a)-1}
    todo = [(0,len(a)-1)]
    while todo:
        l,r = todo.pop()
        if r-l <= 1:
            continue
        v = a[r]-a[l]
        d = a[l+1:r]-a[l]
        t = (np.einsum('ijk,jk->i',d,v) / max((v*v).sum(),1e-20)).clip(0,1)
        e = d-t[:,None,None]*v
        err = np.einsum('ijk,ijk->ij',e,e).max(axis=1)
        p = int(err.argmax())
        if err[p] <= tolerance*tolerance and (np.diff(t)>=-1e-7).all():
            continue
        k = l+1+p
        keep.add(k)
        todo.extend([(l,k),(k,r)])
    return sorted(keep)


def simplify_pipes(objects, profile=DEFAULT_DETAIL):
    """Apply one display profile to supported sweeps, returning vertex counts by object."""
    sides, mm = PROFILES[profile]
    candidates = {}
    for o in objects:
        if (o.type != "MESH" or o.library or o.vertex_groups or _MARK in o
                or any(mod.type != "BEVEL" for mod in o.modifiers)):
            continue
        xyz = _candidate(o.data)
        if xyz is None:
            continue
        # Recognize older generated routes, including those imported as fixed services.
        if xyz.shape[1] == 14 and "start_xyz" not in o:
            continue
        if xyz.shape[1] == 96 and not ("outside_diameter_m" in o or "source_id" in o):
            continue
        scale = max(o.matrix_world.to_scale())
        if scale > 0:
            candidates[o.name] = (o, xyz, _stations(xyz, mm*.001/scale))

    # Match the paired cladding even when Blender appends an instance suffix.
    for name, (_, xyz, keep) in candidates.items():
        outer = re.sub(r"\.insulation(?=\.|$)", ".cladding", name)
        if outer != name and outer in candidates:
            _, other, keep_outer = candidates[outer]
            if xyz.shape == other.shape:
                keep[:] = keep_outer[:] = sorted(set(keep + keep_outer))

    changed = {}
    for name, (o, xyz, keep) in candidates.items():
        hollow = xyz.shape[1] == 96
        n = sides if hollow else 14
        if hollow and profile == "adaptive":
            diameter = np.linalg.norm(xyz[0, 0] - xyz[0, 24])
            n = 16 if diameter < .08 else 24
        data = xyz[keep, ::(48//n if hollow else 1)]
        if data.size == xyz.size:
            continue
        old = o.data
        before = xyz[[0, -1]].mean(1, dtype=float)
        after = data[[0, -1]].mean(1, dtype=float)
        if np.max(abs(before - after)) >= .00001:
            continue  # Non-circular or edited end, retain the original mesh.
        faces = _faces(len(data), n, hollow)
        new = bpy.data.meshes.new("Display pipe")
        new.from_pydata(data.reshape(-1, 3).tolist(), [], faces.tolist())
        new.materials.append(old.materials[0])
        smooth = np.ones(len(faces), dtype=bool)
        if hollow:
            smooth[-2*n:] = False
        new.polygons.foreach_set("use_smooth", smooth)
        new.update()
        if (new.validate() or len(new.vertices) != data.size//3 or
                len(new.edges) != 2*len(new.vertices) - (0 if hollow else n)):
            raise ValueError(f"Invalid pipe display mesh for {name}")
        changed[name] = [len(old.vertices), len(new.vertices)]
        old_name = old.name
        o.data = new
        bpy.data.meshes.remove(old)
        new.name = old_name
        o[_MARK] = profile
    return changed


def build_input(path):
    """Prefer the full intermediate beside a viewing model. Legacy inputs have no suffix."""
    full = model_path(path, "full")
    return full if full.is_file() else Path(path)


def save_model(path, detail=DEFAULT_DETAIL, *, intermediate=False):
    """Final export from full geometry. A full export gets a separate filename."""
    dest = model_path(path, detail)
    objects = bpy.data.objects
    if any(_MARK in obj for obj in objects):
        raise ValueError("This build already contains display meshes. Rebuild from full geometry.")
    if intermediate and detail == "compact":
        # Some builders are also sources for the next installation stage.
        # Preserve a fully detailed input before editing any meshes.
        save_model(path, "full")
    changes = simplify_pipes(objects) if detail == "compact" else {}
    bpy.context.scene[_MARK] = detail
    status = bpy.ops.wm.save_as_mainfile(filepath=str(dest), compress=True)
    if "FINISHED" not in status:
        raise RuntimeError(f"Could not save {dest}")
    print(f"Saved {dest.name} ({detail}), {len(changes)} pipe meshes simplified", flush=True)
    return dict(detail=detail, file=dest.name, meshes_changed=len(changes),
                vertices_saved=sum(a-b for a,b in changes.values()), bytes=dest.stat().st_size)
