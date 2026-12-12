"""Inspect the static MJCF in MuJoCo with a movable camera inside ISS E."""

import argparse
import math
import os
from typing import NamedTuple

import glfw
import mujoco as mj
import numpy as np
from OpenGL import GL
from station import CACHE, GROUPS, ROOT, VIEWS, model_path


class View(NamedTuple):
    name: str
    eye: np.ndarray
    forward: np.ndarray
    up: tuple
    group: str


def presets(data, key=None):
    return [
        View(
            name if key else slug + "_" + name, data.body(slug).xpos + pos, np.array(fwd), up, slug
        )
        for slug in ([key] if key else GROUPS)
        for name, pos, fwd, up in VIEWS[slug]
    ]


def camera_at(model, view):
    left = np.cross(view.up, view.forward)
    cam = mj.MjvCamera()
    cam.distance = 0.25
    cam.lookat[:] = view.eye + cam.distance * view.forward
    cam.azimuth = math.degrees(math.atan2(-left[0], left[1]))
    cam.elevation = math.degrees(math.asin(view.forward[2]))
    model.vis.global_.fovy = 79
    model.vis.map.znear = 0.0004
    model.vis.map.zfar = 10
    return cam


class Filament:
    """Retain the static station on the GPU across views."""

    def __init__(self, model, data):
        from mujoco import mjrf
        from mujoco.rendering.filament import model_scene, renderer

        config = mjrf.ContextConfig()
        config.graphics_api = mjrf.GraphicsApi.GRAPHICS_API_OPENGL
        self.context = mjrf.Context(config)
        self.renderer = renderer.Renderer(self.context)
        self.scene = model_scene.ModelScene(self.context, model, self.renderer.scene("station"))
        self.scene.update(data)
        self.frame = None
        self.view = renderer.View(scene="station", target="rgb", headlight=True, skybox=False)
        self.isolated = None
        self.groups = {}
        owners = {0: None}
        for bid in range(1, model.nbody):
            name = model.body(bid).name
            owners[bid] = name if name in GROUPS else owners[model.body_parentid[bid]]
        for gid, mid in enumerate(model.geom_matid):
            obj = self.scene.get_renderable(mj.mjtObj.mjOBJ_GEOM, gid)
            owner = owners[model.geom_bodyid[gid]]
            assert owner in GROUPS
            self.groups.setdefault(owner, []).append(obj)
            mat = obj.get_material()
            assert abs(mat.roughness - model.mat_roughness[mid]) < 1e-5
            for role in ("metallic", "normal"):
                index = getattr(mj.mjtTextureRole, "mjTEXROLE_" + role.upper())
                if model.mat_texid[mid, index] >= 0:
                    assert getattr(mat, role + "_texture") is not None

    def isolate(self, key):
        """Change scene membership without reloading meshes or altering the MJCF."""
        scene = self.scene.scene
        for group, objects in self.groups.items():
            visible = key is None or key == group
            if visible == (self.isolated is None or self.isolated == group):
                continue
            update = scene.add_renderable if visible else scene.remove_renderable
            for obj in objects:
                update(obj)
        self.isolated = key

    def render(self, gl_camera, width, height):
        if self.frame is None or self.frame.shape[:2] != (height, width):
            self.frame = np.zeros((height, width, 3), np.uint8)
            self.renderer.target("rgb", self.frame)
        self.view.camera = gl_camera
        self.renderer.render([self.view])
        return self.frame


def render_views(m, d):
    """Optional Filament checks for the station, independent of the interactive viewer."""
    from PIL import Image

    output = CACHE / "renders"
    output.mkdir(exist_ok=True)
    engine = Filament(m, d)
    sc = mj.MjvScene(m, maxgeom=2000)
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


def run(window, path, smoke, module=None):
    model = mj.MjModel.from_xml_path(path)
    data = mj.MjData(model)
    mj.mj_forward(model, data)
    views = presets(data, module)
    model.vis.global_.fovy = 79
    scene = mj.MjvScene(model, maxgeom=2000)
    engine = Filament(model, data)
    glfw.make_context_current(window)
    GL.glPixelStorei(GL.GL_UNPACK_ALIGNMENT, 1)
    camera = camera_at(model, views[0])
    opt = mj.MjvOption()
    eye = np.zeros(3)
    yaw, pitch, index = 0.0, 0.0, 0

    def preset(i):
        nonlocal yaw, pitch, index
        index = i % len(views)
        eye[:] = views[index].eye
        preset_cam = camera_at(model, views[index])
        yaw, pitch = preset_cam.azimuth, preset_cam.elevation
        if engine.isolated:
            engine.isolate(views[index].group)
        title()

    def title():
        mode = module or (f"Solo {engine.isolated}" if engine.isolated else "Station")
        controls = "" if module else "I: solo/all   Tab: next group   "
        glfw.set_window_title(
            window,
            f"ISS E PBR   |   {mode}   |   {views[index].name}   |   {index + 1}/{len(views)}"
            f"   |   {controls}Left/Right: views    drag: look    WASD Q/E: move    Esc: exit",
        )

    def select(win, code, scan, action, mods):
        if action != glfw.PRESS:
            return
        if not module and code == glfw.KEY_I:
            engine.isolate(None if engine.isolated else views[index].group)
            title()
        if not module and code == glfw.KEY_TAB:
            groups = list(GROUPS)
            step = -1 if mods & glfw.MOD_SHIFT else 1
            target = groups[(groups.index(views[index].group) + step) % len(groups)]
            preset(next(i for i, view in enumerate(views) if view.group == target))
        if code in (glfw.KEY_RIGHT, glfw.KEY_LEFT):
            preset(index + (1 if code == glfw.KEY_RIGHT else -1))
        if glfw.KEY_1 <= code <= glfw.KEY_9 and code - glfw.KEY_1 < len(views):
            preset(code - glfw.KEY_1)
        if code == glfw.KEY_HOME:
            preset(0)

    preset(0)
    glfw.set_key_callback(window, select)
    last = glfw.get_cursor_pos(window)
    prev = glfw.get_time()

    def key(k):
        return glfw.get_key(window, k) == glfw.PRESS

    restored = False
    while not glfw.window_should_close(window):
        glfw.poll_events()
        if key(glfw.KEY_ESCAPE):
            break
        now = glfw.get_time()
        step = min(now - prev, 0.08) * (2.4 if key(glfw.KEY_LEFT_SHIFT) else 0.8)
        prev = now
        x, y = glfw.get_cursor_pos(window)
        if glfw.get_mouse_button(window, glfw.MOUSE_BUTTON_LEFT):
            yaw -= (x - last[0]) * 0.2
            pitch = max(-89, min(89, pitch - (y - last[1]) * 0.2))
        last = x, y
        a, b = map(math.radians, (yaw, pitch))
        forward = np.array([math.cos(a) * math.cos(b), math.sin(a) * math.cos(b), math.sin(b)])
        right = np.array([math.sin(a), -math.cos(a), 0])
        eye += step * (
            (key(glfw.KEY_W) - key(glfw.KEY_S)) * forward
            + (key(glfw.KEY_D) - key(glfw.KEY_A)) * right
        )
        eye[2] += step * (key(glfw.KEY_E) - key(glfw.KEY_Q))
        camera.lookat[:] = eye + camera.distance * forward
        camera.azimuth, camera.elevation = yaw, pitch
        size = glfw.get_framebuffer_size(window)
        if min(size) <= 0:
            glfw.wait_events_timeout(0.1)
            continue
        mj.mjv_updateScene(model, data, opt, None, camera, mj.mjtCatBit.mjCAT_ALL, scene)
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
            assert pixels.std() > 10 and np.linalg.norm(scene.camera[0].forward - forward) < 0.01
            assert np.linalg.norm(forward - views[index].forward) < 0.01
            assert np.linalg.norm((scene.camera[0].pos + scene.camera[1].pos) / 2 - eye) < 5e-5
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
            print("Viewer render OK", size, len(views), "views")
            break
        glfw.swap_buffers(window)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--module", nargs="?", const="destiny", choices=list(GROUPS), help="open one module"
    )
    parser.add_argument("--smoke", action="store_true", help="check all presets in a hidden window")
    parser.add_argument(
        "--pbr", action="store_true", help=argparse.SUPPRESS
    )  # Older local launchers.
    args = parser.parse_args()
    os.chdir(ROOT)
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
        path = model_path(args.module)
        run(window, path.relative_to(ROOT).as_posix(), args.smoke, args.module)
    finally:
        glfw.terminate()


if __name__ == "__main__":
    main()
