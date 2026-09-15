"""
three.jsビューア用のサンプルglTF(.glb)モデルを生成するスクリプト。
外部ライブラリに依存せず、標準ライブラリのみでglTF 2.0のGLBコンテナを直接組み立てる。

実行方法:
    uv run python scripts/generate_samples.py
"""

import json
import math
import struct
from pathlib import Path

SAMPLES_DIR = Path(__file__).resolve().parent.parent / "samples"

COMPONENT_TYPE_FLOAT = 5126
COMPONENT_TYPE_UNSIGNED_SHORT = 5123


def _pad(data: bytes, alignment: int, pad_byte: bytes) -> bytes:
    remainder = len(data) % alignment
    if remainder == 0:
        return data
    return data + pad_byte * (alignment - remainder)


def _pack_f32(values):
    return struct.pack(f"<{len(values)}f", *values)


def _pack_u16(values):
    return struct.pack(f"<{len(values)}H", *values)


def build_glb(positions, normals, uvs, indices, base_color, name: str) -> bytes:
    """positions/normals/uvsはVEC3/VEC3/VEC2のflatなfloatリスト、indicesはuint16のflatなリスト。"""

    pos_bytes = _pack_f32(positions)
    norm_bytes = _pack_f32(normals)
    uv_bytes = _pack_f32(uvs)
    idx_bytes = _pack_u16(indices)
    # glTFの仕様上、各bufferViewはアラインメントを揃えておくのが安全
    idx_bytes_padded = _pad(idx_bytes, 4, b"\x00")

    buffer = pos_bytes + norm_bytes + uv_bytes + idx_bytes_padded
    offsets = {
        "position": 0,
        "normal": len(pos_bytes),
        "uv": len(pos_bytes) + len(norm_bytes),
        "index": len(pos_bytes) + len(norm_bytes) + len(uv_bytes),
    }

    vertex_count = len(positions) // 3
    triangle_index_count = len(indices)

    xs = positions[0::3]
    ys = positions[1::3]
    zs = positions[2::3]

    gltf = {
        "asset": {"version": "2.0", "generator": "asset-viewer-threejs sample generator"},
        "scene": 0,
        "scenes": [{"nodes": [0]}],
        "nodes": [{"mesh": 0, "name": name}],
        "meshes": [
            {
                "name": name,
                "primitives": [
                    {
                        "attributes": {"POSITION": 0, "NORMAL": 1, "TEXCOORD_0": 2},
                        "indices": 3,
                        "material": 0,
                    }
                ],
            }
        ],
        "materials": [
            {
                "name": f"{name}_Material",
                "pbrMetallicRoughness": {
                    "baseColorFactor": [*base_color, 1.0],
                    "metallicFactor": 0.15,
                    "roughnessFactor": 0.55,
                },
            }
        ],
        "buffers": [{"byteLength": len(buffer)}],
        "bufferViews": [
            {
                "buffer": 0,
                "byteOffset": offsets["position"],
                "byteLength": len(pos_bytes),
                "target": 34962,
            },
            {
                "buffer": 0,
                "byteOffset": offsets["normal"],
                "byteLength": len(norm_bytes),
                "target": 34962,
            },
            {
                "buffer": 0,
                "byteOffset": offsets["uv"],
                "byteLength": len(uv_bytes),
                "target": 34962,
            },
            {
                "buffer": 0,
                "byteOffset": offsets["index"],
                "byteLength": len(idx_bytes),
                "target": 34963,
            },
        ],
        "accessors": [
            {
                "bufferView": 0,
                "componentType": COMPONENT_TYPE_FLOAT,
                "count": vertex_count,
                "type": "VEC3",
                "min": [min(xs), min(ys), min(zs)],
                "max": [max(xs), max(ys), max(zs)],
            },
            {
                "bufferView": 1,
                "componentType": COMPONENT_TYPE_FLOAT,
                "count": vertex_count,
                "type": "VEC3",
            },
            {
                "bufferView": 2,
                "componentType": COMPONENT_TYPE_FLOAT,
                "count": vertex_count,
                "type": "VEC2",
            },
            {
                "bufferView": 3,
                "componentType": COMPONENT_TYPE_UNSIGNED_SHORT,
                "count": triangle_index_count,
                "type": "SCALAR",
            },
        ],
    }

    json_bytes = json.dumps(gltf, separators=(",", ":")).encode("utf-8")
    json_bytes = _pad(json_bytes, 4, b" ")

    json_chunk_header = struct.pack("<II", len(json_bytes), 0x4E4F534A)  # 'JSON'
    bin_chunk_header = struct.pack("<II", len(buffer), 0x004E4942)  # 'BIN\0'

    total_length = (
        12 + len(json_chunk_header) + len(json_bytes) + len(bin_chunk_header) + len(buffer)
    )
    header = struct.pack("<4sII", b"glTF", 2, total_length)

    return header + json_chunk_header + json_bytes + bin_chunk_header + buffer


# --- クレート(立方体、フラットシェーディング) ---

def build_crate():
    faces = [
        ((0, 0, 1), [(-1, -1, 1), (1, -1, 1), (1, 1, 1), (-1, 1, 1)]),      # +Z
        ((0, 0, -1), [(1, -1, -1), (-1, -1, -1), (-1, 1, -1), (1, 1, -1)]),  # -Z
        ((0, 1, 0), [(-1, 1, 1), (1, 1, 1), (1, 1, -1), (-1, 1, -1)]),       # +Y
        ((0, -1, 0), [(-1, -1, -1), (1, -1, -1), (1, -1, 1), (-1, -1, 1)]),  # -Y
        ((1, 0, 0), [(1, -1, 1), (1, -1, -1), (1, 1, -1), (1, 1, 1)]),       # +X
        ((-1, 0, 0), [(-1, -1, -1), (-1, -1, 1), (-1, 1, 1), (-1, 1, -1)]),  # -X
    ]

    positions, normals, uvs, indices = [], [], [], []
    face_uvs = [(0, 0), (1, 0), (1, 1), (0, 1)]

    for normal, corners in faces:
        base_index = len(positions) // 3
        for corner, uv in zip(corners, face_uvs):
            positions.extend(corner)
            normals.extend(normal)
            uvs.extend(uv)
        indices.extend([base_index, base_index + 1, base_index + 2])
        indices.extend([base_index, base_index + 2, base_index + 3])

    return positions, normals, uvs, indices


# --- ジェム(アイコスフィアを1回分割、スムーズシェーディング) ---

def _normalize(v):
    length = math.sqrt(sum(c * c for c in v))
    return tuple(c / length for c in v)


def _midpoint(a, b):
    return _normalize(((a[0] + b[0]) / 2, (a[1] + b[1]) / 2, (a[2] + b[2]) / 2))


def build_gem():
    t = (1.0 + math.sqrt(5.0)) / 2.0
    raw_vertices = [
        (-1, t, 0), (1, t, 0), (-1, -t, 0), (1, -t, 0),
        (0, -1, t), (0, 1, t), (0, -1, -t), (0, 1, -t),
        (t, 0, -1), (t, 0, 1), (-t, 0, -1), (-t, 0, 1),
    ]
    vertices = [_normalize(v) for v in raw_vertices]

    faces = [
        (0, 11, 5), (0, 5, 1), (0, 1, 7), (0, 7, 10), (0, 10, 11),
        (1, 5, 9), (5, 11, 4), (11, 10, 2), (10, 7, 6), (7, 1, 8),
        (3, 9, 4), (3, 4, 2), (3, 2, 6), (3, 6, 8), (3, 8, 9),
        (4, 9, 5), (2, 4, 11), (6, 2, 10), (8, 6, 7), (9, 8, 1),
    ]

    midpoint_cache = {}

    def get_midpoint(i1, i2):
        key = tuple(sorted((i1, i2)))
        if key not in midpoint_cache:
            midpoint_cache[key] = len(vertices)
            vertices.append(_midpoint(vertices[i1], vertices[i2]))
        return midpoint_cache[key]

    subdivided_faces = []
    for a, b, c in faces:
        ab = get_midpoint(a, b)
        bc = get_midpoint(b, c)
        ca = get_midpoint(c, a)
        subdivided_faces.append((a, ab, ca))
        subdivided_faces.append((b, bc, ab))
        subdivided_faces.append((c, ca, bc))
        subdivided_faces.append((ab, bc, ca))

    positions, normals, uvs = [], [], []
    for vx, vy, vz in vertices:
        positions.extend((vx, vy, vz))
        normals.extend((vx, vy, vz))
        u = 0.5 + math.atan2(vz, vx) / (2 * math.pi)
        v = 0.5 - math.asin(max(-1.0, min(1.0, vy))) / math.pi
        uvs.extend((u, v))

    indices = [idx for face in subdivided_faces for idx in face]
    return positions, normals, uvs, indices


def main():
    SAMPLES_DIR.mkdir(parents=True, exist_ok=True)

    crate = build_crate()
    gem = build_gem()

    crate_glb = build_glb(*crate, base_color=(0.82, 0.47, 0.22), name="SM_Crate_01")
    gem_glb = build_glb(*gem, base_color=(0.42, 0.78, 0.75), name="SM_Gem_01")

    (SAMPLES_DIR / "SM_Crate_01.glb").write_bytes(crate_glb)
    (SAMPLES_DIR / "SM_Gem_01.glb").write_bytes(gem_glb)

    print(f"SM_Crate_01.glb: {len(crate_glb)} bytes, {len(crate[3]) // 3} triangles")
    print(f"SM_Gem_01.glb: {len(gem_glb)} bytes, {len(gem[3]) // 3} triangles")


if __name__ == "__main__":
    main()
