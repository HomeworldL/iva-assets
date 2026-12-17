"""Inspect the MJCF in MuJoCo with an orbit camera and interior presets."""

import argparse
import collections.abc
import math
import os
from typing import NamedTuple

import glfw
import mujoco as mj
import numpy as np
from builder.mechanisms.destiny.config import (
    MSG_OBSTRUCTED,
    MSRR,
    PANEL_CATCHES,
    msrr_latches,
)
from load_model import prepare_model
from OpenGL import GL
from station import (
    GROUPS,
    REPORTS,
    ROOT,
    STAGES,
    VIEWS,
    model_path,
    source_reports,
    stage_root,
)

DISPLAY_KEYS = {
    glfw.KEY_V: "visual",
    glfw.KEY_C: "collisions",
    glfw.KEY_B: "overlay",
}


class View(NamedTuple):
    name: str
    eye: np.ndarray
    forward: np.ndarray
    up: tuple
    group: str


def load_fused(path, module=None, *, joints=None, remove_joints=None):
    """Capture group metadata before MuJoCo removes the fixed body tree."""
    spec = prepare_model(path, joints, remove_joints=remove_joints)
    origins = {
        name: spec.body(name).pos.copy() for name in ([module] if module else GROUPS)
    }
    owners = {}
    for geom in spec.geoms:
        parent = geom.parent
        while parent.name not in origins:
            if parent.name == "world":
                raise ValueError(f"No module for {geom.name}")
            parent = parent.parent
        owners[geom.name] = parent.name
    model = spec.compile()
    if model.nbody != 1 + model.njnt or model.ngeom != len(owners):
        raise ValueError("Unexpected body or geom count after static fusion")
    return model, origins, owners


def presets(data, key=None, origins=None):
    return [
        View(
            name if key else slug + "_" + name,
            (data.body(slug).xpos if origins is None else origins[slug]) + pos,
            np.array(fwd),
            up,
            slug,
        )
        for slug in ([key] if key else GROUPS)
        for name, pos, fwd, up in VIEWS[slug]
    ]


def free_camera(model, fovy):
    model.vis.global_.fovy = fovy
    model.vis.map.znear = 0.0004
    model.vis.map.zfar = 110
    return mj.MjvCamera()


def camera_at(model, view):
    left = np.cross(view.up, view.forward)
    cam = free_camera(model, 79)
    # Native orbit controls enforce a minimum radius of 1% of the scene extent.
    cam.distance = max(0.25, model.stat.extent * 0.011)
    cam.lookat[:] = view.eye + cam.distance * view.forward
    cam.azimuth = math.degrees(math.atan2(-left[0], left[1]))
    cam.elevation = math.degrees(math.asin(view.forward[2]))
    return cam


def overview(model, data, geoms, aspect):
    """Fit the visible meshes in a perspective frustum, leaving a small margin."""
    cam = free_camera(model, 42)
    cam.azimuth, cam.elevation = 68, -49
    a, b = map(math.radians, (cam.azimuth, cam.elevation))
    forward = np.array(
        [math.cos(a) * math.cos(b), math.sin(a) * math.cos(b), math.sin(b)]
    )
    right = np.array([math.sin(a), -math.cos(a), 0])
    basis = np.column_stack((right, np.cross(right, forward), forward))
    points = []
    for gid in geoms:
        if model.geom_matid[gid] < 0 and model.geom_rgba[gid, 3] == 0:
            continue
        rotation = data.geom_xmat[gid].reshape(3, 3)
        if model.geom_type[gid] != mj.mjtGeom.mjGEOM_MESH:
            center = (rotation @ model.geom_aabb[gid, :3] + data.geom_xpos[gid]) @ basis
            radius = np.abs(basis.T @ rotation) @ model.geom_aabb[gid, 3:]
            points.append(np.stack([center - radius, center + radius]))
            continue
        mid = model.geom_dataid[gid]
        start = model.mesh_vertadr[mid]
        vertices = model.mesh_vert[start : start + model.mesh_vertnum[mid]]
        points.append(vertices @ (rotation.T @ basis) + data.geom_xpos[gid] @ basis)
    xyz = np.concatenate(points)
    z = xyz[:, 2]
    center = (z.min() + z.max()) / 2
    slopes = (
        np.array([aspect, 1.0])
        * math.tan(math.radians(model.vis.global_.fovy / 2))
        * 0.89
    )
    # Near vertices need more room than far ones. Fit each pair of frustum planes.
    depth = (z - center)[:, None] * slopes
    lower = (xyz[:, :2] + depth).min(axis=0)
    upper = (xyz[:, :2] - depth).max(axis=0)
    cam.lookat[:] = basis @ np.append((lower + upper) / 2, center)
    cam.distance = float(np.max((upper - lower) / (2 * slopes)))
    return cam


class Filament:
    """Retain the static station on the GPU across views."""

    def __init__(self, model, data, geom_groups=None):
        from mujoco import mjrf
        from mujoco.rendering.filament import model_scene

        if hasattr(collections.abc, "Buffer"):
            from mujoco.rendering.filament import renderer
        else:
            # MuJoCo 4.1 imports the Python 3.12 Buffer ABC even on 3.11.
            # Our only render targets are NumPy arrays. Limit the shim to import.
            from unittest.mock import patch

            with patch.object(collections.abc, "Buffer", np.ndarray, create=True):
                from mujoco.rendering.filament import renderer

        config = mjrf.ContextConfig()
        config.graphics_api = mjrf.GraphicsApi.GRAPHICS_API_OPENGL
        self.context = mjrf.Context(config)
        self.renderer = renderer.Renderer(self.context)
        self.scene = model_scene.ModelScene(
            self.context, model, self.renderer.scene("station")
        )
        self.scene.update(data)
        self.view = renderer.View(
            scene="station", target="rgb", headlight=True, skybox=False
        )
        self.layer = "visual"
        self.frame = None
        self.mode = "visual"
        self.isolated = None
        self.groups = {}
        owners = {0: None}
        for bid in range(1, model.nbody):
            name = model.body(bid).name
            owners[bid] = name if name in GROUPS else owners[model.body_parentid[bid]]
        for gid, mid in enumerate(model.geom_matid):
            if mid < 0 and model.geom_rgba[gid, 3] == 0:
                continue  # Hidden mechanical contact proxies have no material.
            obj = self.scene.get_renderable(mj.mjtObj.mjOBJ_GEOM, gid)
            layer = "visual"
            if model.geom_contype[gid] or model.geom_conaffinity[gid]:
                self.scene.scene.remove_renderable(obj)
                layer = "collisions"
            owner = (
                geom_groups[model.geom(gid).name]
                if geom_groups is not None
                else owners[model.geom_bodyid[gid]]
            )
            if owner is None and model.nbody == 2:
                owner = model.body(1).name
            assert owner is not None
            self.groups.setdefault(owner, {})[gid] = (layer, obj)
            if mid < 0:
                continue
            mat = obj.get_material()
            assert abs(mat.roughness - model.mat_roughness[mid]) < 1e-5
            for role in ("metallic", "normal"):
                index = getattr(mj.mjtTextureRole, "mjTEXROLE_" + role.upper())
                if model.mat_texid[mid, index] >= 0:
                    assert getattr(mat, role + "_texture") is not None

    def isolate(self, key):
        self._show(key, self.layer)

    def _show(self, key, layer):
        """Change scene membership without reloading meshes or altering the MJCF."""
        if (key, layer) == (self.isolated, self.layer):
            return
        scene = self.scene.scene
        for group, objects in self.groups.items():
            if self.isolated not in (None, group) and key not in (None, group):
                continue
            for tag, obj in objects.values():
                was_visible = self.isolated in (None, group) and tag == self.layer
                visible = key in (None, group) and tag == layer
                if was_visible != visible:
                    if visible:
                        scene.add_renderable(obj)
                    else:
                        scene.remove_renderable(obj)
        self.isolated, self.layer = key, layer

    def visible_geoms(self):
        for group, objects in self.groups.items():
            if self.isolated is None or group == self.isolated:
                for gid, (layer, _) in objects.items():
                    if self.mode in (layer, "overlay"):
                        yield gid

    def render(self, gl_camera, width, height):
        if self.frame is None or self.frame.shape[:2] != (height, width):
            self.frame = np.empty((height, width, 3), np.uint8)
            self.renderer.target("rgb", self.frame)
        self.view.camera = gl_camera
        if self.mode != "overlay":
            self._show(self.isolated, self.mode)
            self.renderer.render([self.view])
            return self.frame
        # Blend independent passes so recessed faces remain visible. Start with
        # the active layer to switch scene membership only once per frame.
        self.renderer.render([self.view])
        first = self.frame >> 1
        other = "visual" if self.layer == "collisions" else "collisions"
        self._show(self.isolated, other)
        self.renderer.render([self.view])
        return first + (self.frame >> 1)


def render_views(m, d):
    """Optional Filament checks for the station, independent of the interactive viewer."""
    from PIL import Image

    output = REPORTS / "renders"
    output.mkdir(exist_ok=True, parents=True)
    engine = Filament(m, d)
    sc = mj.MjvScene(m, maxgeom=max(2000, m.ngeom + m.nsite))
    images = {}
    for view in presets(d):
        cam = camera_at(m, view)
        mj.mjv_updateScene(m, d, mj.MjvOption(), None, cam, mj.mjtCatBit.mjCAT_ALL, sc)
        camera = mj.mjv_averageCamera(sc.camera[0], sc.camera[1])
        for _ in range(2):
            frame = engine.render(camera, 1280, 800)
        name = view.name
        images[name] = {"mean": float(frame.mean()), "std": float(frame.std())}
        print(name, round(frame.mean(), 1), round(frame.std(), 1), flush=True)
        Image.fromarray(frame).save(output / (name + ".png"))
        assert frame.std() > 8
    return images


def mechanism_camera(model, data, name):
    cam = free_camera(model, 43)
    if name.startswith("destiny_express_07"):
        cam.lookat[:] = data.body(name).xpos + [0, -0.15, 0.035]
        cam.azimuth, cam.elevation, cam.distance = 116, -18, 1.00
    elif not name.startswith("destiny_melfi_"):
        body = data.body(name)
        rot = body.xmat.reshape(3, 3)
        cam.lookat[:] = body.xpos - 0.12 * rot[:, 1]
        forward = rot @ np.array([0.25, 1, -0.12])
        cam.azimuth = np.rad2deg(np.arctan2(forward[1], forward[0]))
        cam.elevation = np.rad2deg(np.arctan2(forward[2], np.linalg.norm(forward[:2])))
        cam.distance = (
            1.34 if name.startswith("destiny_lab1") and "_bin_" not in name else 0.95
        )
        model.vis.global_.fovy = 69 if cam.distance > 1 else 50
    else:
        # The dewar base is fixed and gets fused. Locate its centre via the
        # hinge anchor, which stays at the pivot as the door moves.
        jid = model.joint(name + "_door_hinge").id
        cam.lookat[:] = data.xanchor[jid] + [0, 0.142, 0.19]
        cam.azimuth, cam.elevation, cam.distance = -64, -22, 1.0
    return cam


MECHANISMS = (
    [f"destiny_express_07_drawer_{i:02d}" for i in (2, 1)]
    + ["destiny_melfi_" + q for q in ("tl", "tr", "bl", "br")]
    + [
        "destiny_express_01_drawer_02",
        "destiny_express_02_drawer_01",
        "destiny_express_06_drawer",
    ]
)


def mechanism_views(model):
    extra = [
        model.body(b).name
        for b in model.jnt_bodyid
        if model.body(b).name not in MECHANISMS
        and not model.body(b).name.startswith("destiny_melfi_")
        and "_latch_" not in model.body(b).name
        and not model.body(b).name.endswith(("_release", "_bolts"))
    ]
    active = {model.body(b).name for b in model.jnt_bodyid}
    primary = []
    for name in MECHANISMS:
        if name.startswith("destiny_melfi_"):
            # The preview operates a whole dewar, including tray selection.
            if sum(body.startswith(name + "_") for body in active) == 6:
                primary.append(name)
        elif name in active:
            primary.append(name)
    return primary + sorted(extra)


def motion_steps(name):
    if name in PANEL_CATCHES:
        return len(msrr_latches(name)) + 1
    return 3 if name.startswith("destiny_melfi_") else 1


def preview_motion(model, data, name, phase, tray="tl"):
    """Interpolate inspection poses, without applying forces to the simulation."""
    data.qpos[:] = 0
    if name.startswith("destiny_express_") and any(
        model.eq(i).name == name + "_link" for i in range(model.neq)
    ):
        # One continuous pull first lifts the pins, then extends the drawer.
        for suffix in ("_release_slide", "_bolts_slide"):
            joint = name + suffix
            data.joint(joint).qpos[0] = model.joint(joint).range[1] * min(
                1, phase / 0.15
            )
        phase = (phase - 0.15) / 0.85
    if name in PANEL_CATCHES:
        sequence = [n + "_slide" for n in msrr_latches(name)] + [name + "_hinge"]
    elif not name.startswith("destiny_melfi_"):
        sequence = [model.joint(model.body(name).jntadr[0]).name]
    else:
        sequence = [
            name + "_latch_hinge",
            name + "_door_hinge",
            name + "_tray_" + tray + "_slide",
        ]
    for i, joint in enumerate(sequence):
        fraction = np.clip(phase - i, 0, 1)
        data.joint(joint).qpos[0] = model.joint(joint).range[1] * fraction
    mj.mj_forward(model, data)
    # Bracket the first obstruction, including the display in front of MSG.
    if ((name in MSRR or name == MSG_OBSTRUCTED) and phase > len(sequence) - 1) or (
        name == "destiny_express_07_drawer_01" and data.ncon
    ):
        position = data.joint(sequence[-1]).qpos
        low, high = 0.0, position[0]
        # A folded leaf can be clear again beyond the mount. Bracket the
        # first contact before bisection, even on a single jump to full open.
        if not data.ncon:
            for angle in np.linspace(0, high, 17)[1:]:
                position[0] = angle
                mj.mj_forward(model, data)
                if data.ncon:
                    high = angle
                    break
                low = angle
        while high - low > 1e-5:
            position[0] = (low + high) / 2
            mj.mj_forward(model, data)
            if data.ncon:
                high = position[0]
            else:
                low = position[0]
        position[0] = low
        mj.mj_forward(model, data)


def color_contacts(model):
    """Viewer-only colors. Keep the operation XML transparent and unmodified."""
    for i in np.flatnonzero(model.geom_contype | model.geom_conaffinity):
        model.geom_group[i] = 0
        name = model.geom(i).name
        color = (0.44, 0.59, 0.72)
        if "_handrail_" in name:
            color = (1, 0.57, 0.09)
        elif "_guide_" in name:
            color = (0.12, 0.8, 0.73)
        elif name.startswith("connectors_"):
            color = (0.13, 0.80, 0.66)
        elif "_closed_collision" in name:
            color = (0.96, 0.27, 0.18)
        elif name.startswith(
            ("destiny_p5_", "destiny_s5_", "destiny_msg_", "destiny_mss_")
        ):
            color = (
                (0.50, 0.80, 0.98)
                if "screen" in name or "monitor" in name
                else (0.47, 0.56, 0.85)
            )
        elif name.startswith("destiny_cevis_"):
            color = (0.75, 0.64, 0.88) if "strap" in name else (0.47, 0.71, 0.84)
        elif name.startswith(("destiny_lab1s1_bezel_", "destiny_lab1s1_rim_")):
            color = (0.38, 0.79, 0.82)
        elif model.geom_bodyid[i] != 0:
            color = (0.51, 0.78, 0.34)
        model.geom_rgba[i] = (*color, 1)


def run(
    window,
    path,
    smoke,
    module=None,
    operations=False,
    display="visual",
    joints=None,
    remove_joints=None,
):
    # Preserve the lightweight visual viewer unless a selection was requested.
    if (
        not operations
        and display == "visual"
        and joints is None
        and remove_joints is None
    ):
        joints = []
    model, origins, owners = load_fused(
        path, module, joints=joints, remove_joints=remove_joints
    )
    has_contacts = np.any(model.geom_contype | model.geom_conaffinity)
    color_contacts(model)
    print(
        f"Viewer: {model.njnt} joints, {model.nbody} bodies incl. world, {model.ngeom} geoms, {model.nsite} sites",
        flush=True,
    )
    data = mj.MjData(model)
    mj.mj_forward(model, data)
    views = presets(data, module, origins) if module is None or module in GROUPS else []
    if operations:
        active = mechanism_views(model)
        if not active:
            print("No complete active mechanisms. Showing the module overview.")
            operations = False
        else:
            views = active
    scene = mj.MjvScene(model, maxgeom=max(2000, model.ngeom + model.nsite))
    engine = Filament(model, data, owners)
    engine.mode = display
    assert set(engine.groups) == set(origins)
    glfw.make_context_current(window)
    GL.glPixelStorei(GL.GL_UNPACK_ALIGNMENT, 1)
    opt = mj.MjvOption()
    index = 0
    camera = None
    wide = False
    fitted_aspect = None
    phase = target = 0
    trays = ("tl", "tr", "bl", "br")
    tray_index = 0
    previous = glfw.get_time()

    def title():
        mode = module or (f"Solo {engine.isolated}" if engine.isolated else "Station")
        if has_contacts:
            mode = f"{engine.mode.title()} (V/C/B) | {mode}"
        controls = "" if module else "I: solo/all   Tab: group   "
        group = module or views[index].group
        label = (
            f"Overview ({group})"
            if wide
            else (views[index] if operations else views[index].name)
        )
        if operations:
            if views[index].startswith("destiny_melfi_"):
                label += f"  tray {trays[tray_index].upper()} (T)"
            if views[index] in PANEL_CATCHES:
                label += f"  {len(msrr_latches(views[index]))} catches, then door"
            controls = f"{index + 1}/{len(views)}   1-9: presets   Space: next   Backspace: reverse   "
        shortcuts = "Left/Right: views   " if views else ""
        glfw.set_window_title(
            window,
            f"ISS E PBR   |   {mode}   |   {label}   |   {controls}Home: overview   "
            f"{shortcuts}LMB: orbit   RMB: pan   MMB/wheel: zoom",
        )

    def fit():
        nonlocal camera, wide, fitted_aspect
        width, height = glfw.get_framebuffer_size(window)
        fitted_aspect = width / height if min(width, height) else 1.6
        camera = overview(model, data, engine.visible_geoms(), fitted_aspect)
        wide = True
        title()

    def preset(i, keep_overview=False):
        nonlocal index, camera, wide, fitted_aspect, phase, target
        index = i % len(views)
        if operations:
            wide, fitted_aspect = False, None
            phase = target = 0
            preview_motion(model, data, views[index], phase)
            engine.scene.update(data)
            camera = mechanism_camera(model, data, views[index])
            title()
            return
        if engine.isolated:
            engine.isolate(views[index].group)
        if keep_overview:
            fit()
        else:
            wide, fitted_aspect = False, None
            camera = camera_at(model, views[index])
            title()

    def select(win, code, scan, action, mods):
        nonlocal target, tray_index
        if action != glfw.PRESS:
            return
        if code == glfw.KEY_ESCAPE:
            glfw.set_window_should_close(win, True)
        elif code in DISPLAY_KEYS and has_contacts:
            engine.mode = DISPLAY_KEYS[code]
            title()
        elif (
            operations
            and code == glfw.KEY_T
            and views[index].startswith("destiny_melfi_")
            and max(phase, target) <= 2
        ):
            tray_index = (tray_index + 1) % len(trays)
            title()
        elif operations and code in (glfw.KEY_SPACE, glfw.KEY_BACKSPACE):
            maximum = motion_steps(views[index])
            target = (
                min(maximum, target + 1)
                if code == glfw.KEY_SPACE
                else max(0, target - 1)
            )
        elif code in (glfw.KEY_HOME, glfw.KEY_0):
            fit()
        elif not module and code == glfw.KEY_I:
            engine.isolate(None if engine.isolated else views[index].group)
            if wide:
                fit()
            else:
                title()
        elif not module and code == glfw.KEY_TAB:
            groups = list(GROUPS)
            step = -1 if mods & glfw.MOD_SHIFT else 1
            group = groups[(groups.index(views[index].group) + step) % len(groups)]
            first = next(i for i, view in enumerate(views) if view.group == group)
            preset(first, keep_overview=wide and engine.isolated is not None)
        elif views and code in (glfw.KEY_RIGHT, glfw.KEY_LEFT):
            preset(index if wide else index + (1 if code == glfw.KEY_RIGHT else -1))
        elif glfw.KEY_1 <= code <= glfw.KEY_9 and code - glfw.KEY_1 < len(views):
            preset(code - glfw.KEY_1)

    mouse = mj.mjtMouse

    def move(action, dx, dy):
        nonlocal fitted_aspect
        fitted_aspect = None
        mj.mjv_moveCamera(model, action, dx, dy, camera)

    def scroll(win, dx, dy):
        move(mouse.mjMOUSE_ZOOM, 0, 0.05 * dy)

    def drag(button, shift, dx, dy):
        if button == glfw.MOUSE_BUTTON_RIGHT:
            action = mouse.mjMOUSE_MOVE_H if shift else mouse.mjMOUSE_MOVE_V
        elif button == glfw.MOUSE_BUTTON_LEFT:
            action = mouse.mjMOUSE_ROTATE_H if shift else mouse.mjMOUSE_ROTATE_V
        else:
            action = mouse.mjMOUSE_ZOOM
        move(action, dx, dy)

    last = glfw.get_cursor_pos(window)

    def cursor(win, x, y):
        nonlocal last
        dx, dy = x - last[0], y - last[1]
        last = x, y
        height = glfw.get_window_size(win)[1]
        if not height:
            return
        for button in (
            glfw.MOUSE_BUTTON_RIGHT,
            glfw.MOUSE_BUTTON_LEFT,
            glfw.MOUSE_BUTTON_MIDDLE,
        ):
            if glfw.get_mouse_button(win, button):
                shift = glfw.get_key(win, glfw.KEY_LEFT_SHIFT) or glfw.get_key(
                    win, glfw.KEY_RIGHT_SHIFT
                )
                drag(button, shift, dx / height, dy / height)
                break

    if operations:
        preset(0)
    else:
        fit()
    glfw.set_key_callback(window, select)
    glfw.set_cursor_pos_callback(window, cursor)
    glfw.set_scroll_callback(window, scroll)
    check_display = smoke and has_contacts
    restored = False
    while not glfw.window_should_close(window):
        glfw.poll_events()
        if operations:
            now = glfw.get_time()
            step = 1.4 * (now - previous)
            previous = now
            if phase != target:
                # Backspace on an open latched panel closes it. At the frame
                # all catches reset together, as in the passive model.
                name = views[index]
                closing = (
                    phase > target
                    and name in PANEL_CATCHES
                    and phase > motion_steps(name) - 1
                )
                phase += np.clip(target - phase, -step, step)
                if closing and phase <= motion_steps(name) - 1:
                    phase = target = 0
                preview_motion(model, data, views[index], phase, trays[tray_index])
                engine.scene.update(data)
        size = glfw.get_framebuffer_size(window)
        if min(size) <= 0:
            glfw.wait_events_timeout(0.1)
            continue
        if fitted_aspect is not None and fitted_aspect != size[0] / size[1]:
            fit()
        mj.mjv_updateScene(
            model, data, opt, None, camera, mj.mjtCatBit.mjCAT_ALL, scene
        )
        gl_camera = mj.mjv_averageCamera(scene.camera[0], scene.camera[1])
        frame = engine.render(gl_camera, *size)
        GL.glViewport(0, 0, *size)
        GL.glWindowPos2i(0, size[1])
        GL.glPixelZoom(1, -1)
        GL.glDrawPixels(*size, GL.GL_RGB, GL.GL_UNSIGNED_BYTE, frame)
        if smoke:
            pixels = np.zeros((size[1], size[0], 3), np.uint8)
            GL.glPixelStorei(GL.GL_PACK_ALIGNMENT, 1)
            GL.glReadPixels(0, 0, *size, GL.GL_RGB, GL.GL_UNSIGNED_BYTE, pixels)
            assert np.abs(pixels[::-1].astype(float) - frame).mean() < 2
            if check_display:
                state = camera, index, engine.isolated
                select(window, glfw.KEY_V, 0, glfw.PRESS, 0)
                visual = engine.render(gl_camera, *size).copy()
                select(window, glfw.KEY_C, 0, glfw.PRESS, 0)
                collisions = engine.render(gl_camera, *size).copy()
                select(window, glfw.KEY_B, 0, glfw.PRESS, 0)
                overlay = engine.render(gl_camera, *size)
                assert (camera, index, engine.isolated) == state
                assert not np.array_equal(visual, collisions)
                expected = (visual.astype(float) + collisions) / 2
                assert np.abs(overlay - expected).mean() < 2
                engine.mode = display
                check_display = False
            if operations:
                assert pixels.std() > 8 and not data.ncon
                maximum = motion_steps(views[index])
                if target < maximum:
                    if views[index].startswith("destiny_melfi_") and target == 2:
                        select(window, glfw.KEY_T, 0, glfw.PRESS, 0)
                    select(window, glfw.KEY_SPACE, 0, glfw.PRESS, 0)
                    previous -= 1
                elif index + 1 < len(views):
                    preset(index + 1)
                else:
                    print("Destiny mechanisms OK")
                    break
                continue
            if wide:
                assert pixels.std() > 4
                distance = camera.distance
                scroll(window, 0, 1)
                assert camera.distance < distance
                azimuth = camera.azimuth
                drag(glfw.MOUSE_BUTTON_LEFT, False, 0.05, 0.02)
                assert camera.azimuth != azimuth
                target = camera.lookat.copy()
                drag(glfw.MOUSE_BUTTON_RIGHT, False, 0.05, 0.02)
                assert not np.allclose(target, camera.lookat)
                target = camera.lookat.copy()
                drag(glfw.MOUSE_BUTTON_RIGHT, True, 0.05, 0.02)
                assert target[2] == camera.lookat[2] and not np.allclose(
                    target, camera.lookat
                )
                zoomed = camera.distance
                drag(glfw.MOUSE_BUTTON_MIDDLE, False, 0, -0.02)
                assert camera.distance > zoomed
                select(window, glfw.KEY_HOME, 0, glfw.PRESS, 0)
                assert camera.distance == distance
                if not views:
                    print("Rack viewer OK", module)
                    break
                if not module:
                    select(window, glfw.KEY_I, 0, glfw.PRESS, 0)
                    assert engine.isolated == "destiny" and camera.distance < distance
                    select(window, glfw.KEY_TAB, 0, glfw.PRESS, 0)
                    assert wide and engine.isolated == "unity"
                    select(window, glfw.KEY_TAB, 0, glfw.PRESS, glfw.MOD_SHIFT)
                    select(window, glfw.KEY_I, 0, glfw.PRESS, 0)
                    assert engine.isolated is None and camera.distance == distance
                select(window, glfw.KEY_RIGHT, 0, glfw.PRESS, 0)
                continue
            assert pixels.std() > 10
            assert np.linalg.norm(gl_camera.forward - views[index].forward) < 0.01
            assert np.linalg.norm(gl_camera.pos - views[index].eye) < 5e-5
            if not module and index == 0 and not engine.isolated and not restored:
                select(window, glfw.KEY_I, 0, glfw.PRESS, 0)
                assert engine.isolated == "destiny"
                select(window, glfw.KEY_TAB, 0, glfw.PRESS, 0)
                assert engine.isolated == "unity"
                # The previous Destiny camera looks away from Unity. Everything
                # in front of it should have disappeared in the actual renderer.
                assert engine.render(gl_camera, *size).std() < 2
                select(window, glfw.KEY_TAB, 0, glfw.PRESS, glfw.MOD_SHIFT)
                assert engine.isolated == "destiny"
                continue
            if engine.isolated:
                assert engine.isolated == views[index].group
            if index + 1 < len(views) and not restored:
                select(window, glfw.KEY_RIGHT, 0, glfw.PRESS, 0)
                continue
            if engine.isolated:
                select(window, glfw.KEY_I, 0, glfw.PRESS, 0)
                assert engine.isolated is None
                restored = True
                continue
            print("Viewer render OK", size, "overview +", len(views), "presets")
            break
        glfw.swap_buffers(window)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--stage",
        choices=STAGES,
        default="mechanisms",
        help="open a built stage (default: mechanisms)",
    )
    display = parser.add_mutually_exclusive_group()
    for mode, help_text in (
        ("visual", "show visual geometry only (V, default)"),
        ("collisions", "show collision shapes only (C)"),
        ("overlay", "blend visual and collision geometry (B)"),
    ):
        flags = ["--" + mode]
        if mode == "overlay":
            flags.append("--叠加")
        display.add_argument(
            *flags, dest="display", action="store_const", const=mode, help=help_text
        )
    parser.set_defaults(display="visual")
    selection = parser.add_mutually_exclusive_group()
    selection.add_argument("--rack", help="open one source rack inspection view")
    selection.add_argument(
        "--operations",
        action="store_true",
        help="inspect Destiny rack and locker motion",
    )
    selection.add_argument(
        "--module",
        nargs="?",
        const="destiny",
        choices=list(GROUPS),
        help="open one module",
    )
    parser.add_argument(
        "--smoke", action="store_true", help="check all presets in a hidden window"
    )
    parser.add_argument(
        "--pbr", action="store_true", help=argparse.SUPPRESS
    )  # Older local launchers.
    filtering = parser.add_mutually_exclusive_group()
    filtering.add_argument(
        "--remove-joints",
        nargs="+",
        metavar="SCOPE",
        help="freeze all, a module, or selected racks (e.g. destiny:O1 destiny:O3)",
    )
    filtering.add_argument(
        "--keep-joints",
        nargs="+",
        metavar="SCOPE",
        help="keep only these modules, racks or joint patterns",
    )
    args = parser.parse_args()
    if args.rack and (args.remove_joints or args.keep_joints):
        parser.error("Source rack previews have no joints to select.")
    if args.display != "visual" and args.rack:
        parser.error(
            "Rack reference models have no collisions. Use --module or --operations."
        )
    os.chdir(ROOT)
    if args.operations:
        args.module = "destiny"
    if args.stage != "mechanisms" and (
        args.operations or args.remove_joints or args.keep_joints
    ):
        parser.error(
            "Operation previews and joint selectors require the mechanisms stage."
        )
    if args.stage == "visual" and args.display != "visual":
        parser.error("The visual stage has no collision shapes.")
    path = model_path(args.module, stage_root(args.stage))
    if not args.rack and not path.is_file():
        parser.error(
            f"Missing {path}. Run python scripts/build.py --stage {args.stage}"
        )
    if args.rack:
        racks = {
            p.stem: p for p in (source_reports(args.stage) / "racks").glob("*.xml")
        }
        if args.rack not in racks:
            parser.error(
                f"Build with --stage {args.stage} --keep-intermediate. Available racks: "
                + ", ".join(sorted(racks))
            )
        path = racks[args.rack]
    if args.smoke and not __debug__:
        parser.error("Run without -O to enable checks")
    if not glfw.init():
        raise RuntimeError("GLFW could not start")
    if args.smoke:
        glfw.window_hint(glfw.VISIBLE, glfw.FALSE)
    try:
        window = glfw.create_window(1280, 800, "ISS E | Loading...", None, None)
        if not window:
            raise RuntimeError("OpenGL window unavailable")
        glfw.make_context_current(window)
        glfw.swap_interval(1)
        run(
            window,
            path.relative_to(ROOT).as_posix(),
            args.smoke,
            args.module or args.rack,
            args.operations,
            args.display,
            args.keep_joints,
            args.remove_joints,
        )
    finally:
        glfw.terminate()


if __name__ == "__main__":
    main()
