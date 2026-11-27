from __future__ import annotations

from typing import Optional
from pathlib import Path


def load_wireframe_edges(path: str, max_faces: int = 10000) -> Optional[list[tuple[tuple[float, float, float], tuple[float, float, float]]]]:
    """Load a mesh file and return a list of unique edges (as 3D point pairs).

    - Uses trimesh if available. On failure, returns None.
    - Decimates mesh if it exceeds max_faces (requires open3d if available).
    """
    mesh_path = Path(path)
    if not mesh_path.exists():
        return None
    try:
        import trimesh  # type: ignore
    except Exception:
        return None

    try:
        mesh = trimesh.load_mesh(str(mesh_path), force='mesh')
        if mesh is None:
            return None
        # If scene, combine geoms
        if isinstance(mesh, trimesh.Scene):
            mesh = trimesh.util.concatenate(tuple(g for g in mesh.geometry.values()))

        # Decimate if too dense (try open3d, then pyfqmr; else skip)
        if hasattr(mesh, 'faces') and mesh.faces is not None:
            face_count = len(mesh.faces)
        else:
            face_count = 0

        if face_count and face_count > max_faces:
            # Try open3d first
            try:
                import open3d as o3d  # type: ignore
                m = o3d.geometry.TriangleMesh(
                    o3d.utility.Vector3dVector(mesh.vertices),
                    o3d.utility.Vector3iVector(mesh.faces),
                )
                target = int(max_faces)
                m = m.simplify_quadric_decimation(target)
                verts = list(map(tuple, (v.tolist() for v in m.vertices)))
                faces = list(map(tuple, (f.tolist() for f in m.triangles)))
            except Exception:
                # Try pyfqmr as a pure-Python fallback
                try:
                    from pyfqmr import Simplify  # type: ignore
                    simplify = Simplify()
                    simplify.setMesh(mesh.vertices, mesh.faces)
                    simplify.simplify_mesh(int(max_faces))
                    v_out, f_out, _ = simplify.getMesh()
                    verts = list(map(tuple, (v.tolist() for v in v_out)))
                    faces = list(map(tuple, (f.tolist() for f in f_out)))
                except Exception:
                    # No decimation available; proceed as-is
                    verts = list(map(tuple, (v.tolist() for v in mesh.vertices)))
                    faces = list(map(tuple, (f.tolist() for f in mesh.faces)))
        else:
            verts = list(map(tuple, (v.tolist() for v in mesh.vertices)))
            faces = list(map(tuple, (f.tolist() for f in mesh.faces)))

        # Normalize to centered unit box then scale to ~3.0 units
        xs = [v[0] for v in verts]
        ys = [v[1] for v in verts]
        zs = [v[2] for v in verts]
        cx = (min(xs) + max(xs)) / 2.0
        cy = (min(ys) + max(ys)) / 2.0
        cz = (min(zs) + max(zs)) / 2.0
        sx = max(xs) - min(xs) or 1.0
        sy = max(ys) - min(ys) or 1.0
        sz = max(zs) - min(zs) or 1.0
        max_dim = max(sx, sy, sz)
        target = 3.0
        scale = target / max_dim

        nverts = [((x - cx) * scale, (y - cy) * scale, (z - cz) * scale) for (x, y, z) in verts]

        # Build unique edges
        edges_set: set[tuple[int, int]] = set()
        for a, b, c in faces:
            for u, v in [(a, b), (b, c), (c, a)]:
                i, j = (u, v) if u < v else (v, u)
                edges_set.add((i, j))

        edges = [
            (nverts[i], nverts[j])
            for i, j in edges_set
        ]
        return edges
    except Exception:
        return None

