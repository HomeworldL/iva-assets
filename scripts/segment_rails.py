"""Render station-wide handrail instance masks in standalone modules from MuJoCo geometry IDs, independent of load order."""

import argparse
import colorsys
import json
import math
import os

import mujoco as mj
import numpy as np
from builder.handrails.identify import COUNTS
from PIL import Image
from station import REPORTS, ROOT, VIEWS, model_path


def instance_lut(model):
    """By convention geom user[0] is the station rail ID, zero for background."""
    if not model.nuser_geom:
        return np.zeros(model.ngeom, dtype=np.uint8)
    values = model.geom_user[:, 0]
    if not np.array_equal(values, values.astype(np.uint8)):
        raise ValueError("Expected integral handrail IDs in [0,255]")
    return values.astype(np.uint8)


def instance_mask(segmentation, lut):
    """Map Classic renderer (object ID, object type) pixels to stable instance IDs."""
    ids, kinds = segmentation[..., 0], segmentation[..., 1]
    valid = (kinds == int(mj.mjtObj.mjOBJ_GEOM)) & (ids >= 0)
    result = np.zeros(ids.shape, dtype=lut.dtype)
    result[valid] = lut[ids[valid]]
    return result


def camera(eye, target):
    ray = np.subtract(target, eye)
    cam = mj.MjvCamera()
    cam.lookat[:] = target
    cam.distance = np.linalg.norm(ray)
    cam.azimuth = math.degrees(math.atan2(ray[1], ray[0]))
    cam.elevation = math.degrees(math.atan2(ray[2], np.linalg.norm(ray[:2])))
    return cam


def observers(key, center):
    axis = np.argmax(np.abs(VIEWS[key][0][2]))
    # Keep the camera in the aisle, looking outwards at the target.
    for distance in (0.0, 0.22, -0.22, 0.48, -0.48):
        eye = center * 0.35
        eye[axis] = center[axis] + distance
        if key == "cupola":
            eye[2] = -0.37 + distance / 2
        if np.linalg.norm(center - eye) > 0.025:
            yield eye
    # End walls and airlock recesses can occlude a view along the aisle.
    for offset in (0.4, 0.2, 0.1):
        for sign in (-1, 1):
            for direction in np.eye(3)[[axis, (axis + 1) % 3, (axis + 2) % 3]]:
                yield center + sign * offset * direction


def render_module(key):
    output = REPORTS / (key + "_masks")
    output.mkdir(exist_ok=True, parents=True)
    model = mj.MjModel.from_xml_path(model_path(key).relative_to(ROOT).as_posix())
    data = mj.MjData(model)
    mj.mj_forward(model, data)
    lut = instance_lut(model)
    rails = {}
    for gid in np.flatnonzero(lut):
        name = model.body(model.geom_bodyid[gid]).name
        rails[name] = int(lut[gid])
    assert len(rails) == len(set(rails.values())) == COUNTS[key]
    # MSAA blends encoded object IDs at edges. On the same geometry this can
    # introduce unrelated instance labels when body ordering changes geom IDs.
    model.vis.quality.offsamples = 0
    model.vis.global_.offwidth = 960
    model.vis.global_.offheight = 640
    model.vis.global_.fovy = 76
    model.vis.map.znear = 0.0005
    colors = np.array(
        [(0, 0, 0)]
        + [colorsys.hsv_to_rgb((i * 0.618034) % 1, 0.85, 1) for i in range(1, 256)]
    )
    colors = np.rint(colors * 255).astype(np.uint8)
    views = {
        "toward_harmony": ((0.3, 0, 0), (3.0, 0, 0)),
        "toward_unity": ((8.08, 0, 0), (4.0, 0, 0)),
        "aft_wall": ((3.2, -0.20, 0), (3.2, 1.03, 0)),
        "fwd_wall": ((6.33, 0.22, 0), (6.33, -1.03, 0)),
        "entry": ((1.45, 0.02, 0.08), (1.0, -0.67, 0.05)),
    }
    if key != "destiny":
        views = {name: (eye, np.add(eye, fwd)) for name, eye, fwd, _ in VIEWS[key]}
    report = {}
    (output / "instances").mkdir(exist_ok=True)
    with mj.Renderer(model, width=960, height=640) as render:

        def mask(eye, target):
            render.enable_segmentation_rendering()
            render.update_scene(data, camera=camera(eye, target))
            return instance_mask(render.render(), lut)

        for name, (eye, target) in views.items():
            seg = mask(eye, target)
            render.disable_segmentation_rendering()
            render.update_scene(data, camera=camera(eye, target))
            rgb = render.render()
            preview = rgb.copy()
            preview[seg > 0] = colors[seg[seg > 0]]
            Image.fromarray(seg).save(output / f"{name}_id.png")
            Image.fromarray(rgb).save(output / f"{name}_rgb.png")
            Image.fromarray(preview).save(output / f"{name}_overlay.png")
            assert np.array_equal(
                seg, np.asarray(Image.open(output / f"{name}_id.png"))
            )
            print(name, np.unique(seg).tolist(), flush=True)
        # Observe every label from inside the real cabin. Do not hide occluders.
        for name, instance_id in rails.items():
            center = data.site(name + "_center").xpos.copy()
            best = -1
            for eye in observers(key, center):
                seg = mask(eye, center)
                pixels = int(np.count_nonzero(seg == instance_id))
                if pixels > best:
                    best = pixels
                    Image.fromarray(seg).save(output / "instances" / f"{name}_id.png")
                    report[name] = {
                        "id": instance_id,
                        "pixels": pixels,
                        "eye_m": eye.tolist(),
                        "target_m": center.tolist(),
                        "fovy": 76,
                    }
                if pixels >= 100:
                    break
    (output / "coverage.json").write_text(
        json.dumps(report, indent=2), encoding="utf-8"
    )
    missing = [k for k, v in report.items() if v["pixels"] == 0]
    if missing:
        raise ValueError(f"No rendered pixels: {missing}")
    print(f"{key}: {len(report)} visible instances. Output: {output}", flush=True)
    return report


def gallery(summary):
    """Link the actual rendered overlays and training masks in a local contact sheet."""
    cards = []
    for key in COUNTS:
        group = [
            (name, row) for name, row in summary.items() if name.startswith(key + "_")
        ]
        links = "".join(
            f'<a href="{key}_masks/instances/{name}_id.png" title="{name} · {row["pixels"]} px">{row["id"]}</a>'
            for name, row in group
        )
        preset = VIEWS[key][0][0]
        src = f"{key}_masks/{preset}"
        title = "JLP" if key == "jlp" else key.upper() if key == "pmm" else key.title()
        cards.append(f"""
        <article><a href="{src}_overlay.png"><img src="{src}_overlay.png" alt="{title}"></a>
        <section><h2>{title} <small>{len(group)} 根</small></h2>
        <a href="{src}_rgb.png">原始视角</a>　<a href="{src}_id.png">ID 掩码</a>　
        <a href="{key}_masks/coverage.json">检查记录</a>
        <details><summary>逐根查看标签图</summary><nav>{links}</nav></details>
        </section></article>""")
    page = """<!doctype html><html lang="zh-CN"><meta charset="utf-8">
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <title>ISS E · 扶手实例</title><style>
    body{background:#0b111b;color:#ebf4f8;font:16px/1.7 system-ui,sans-serif;max-width:1380px;margin:32px auto;padding:0 4%}
    main{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(420px,100%),1fr));gap:24px}
    article{background:#192330;border-radius:16px;overflow:hidden}img{display:block;width:100%}
    section{padding:16px 24px}h2{margin:0 0 6px}small{float:right;font-size:16px;color:#9db2ce}
    a{color:#73e6dd;text-decoration:none}a:hover{text-decoration:underline}summary{cursor:pointer;margin:10px 0}
    nav{display:flex;flex-wrap:wrap;gap:6px}nav a{padding:2px 10px;background:#29364b;border-radius:6px}
    </style><header>IVA-ASSETS / ISS E<h1>舱内扶手实例分割</h1>
    <p>10 个舱段，共 248 根。每幅示例图只显示当前视角可见的扶手。点击彩色图放大，展开编号查看逐根定向渲染的单通道标签图。灰度值对应整站实例 ID，0 表示其他像素。</p>
    </header><main>"""
    (REPORTS / "handrails.html").write_text(
        page + "".join(cards) + "</main></html>", encoding="utf8"
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--module", choices=tuple(COUNTS), help="default: all modules with handrails"
    )
    args = parser.parse_args()
    os.chdir(ROOT)
    if args.module:
        render_module(args.module)
        return
    summary = {}
    for key, count in COUNTS.items():
        report = render_module(key)
        assert len(report) == count
        summary.update(report)
    assert sorted(r["id"] for r in summary.values()) == list(range(1, 249))
    gallery(summary)
    (REPORTS / "handrail-coverage.json").write_text(
        json.dumps(summary, indent=2), encoding="utf-8"
    )


if __name__ == "__main__":
    main()
