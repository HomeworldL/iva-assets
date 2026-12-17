"""Small contact-only MuJoCo model used by the station and mechanism tests."""

import copy
import xml.etree.ElementTree as ET

import mujoco as mj
from builder.common.mjcf import VISUAL


def probe_model(xml, radius, mass=1.0):
    """Compile a contact-only copy with a free sphere of known mass and radius."""
    root = copy.deepcopy(xml.getroot())
    root.find("compiler").set("fusestatic", "true")
    for body in root.iter("body"):
        for geom in body.findall("geom"):
            if geom.get("class") == VISUAL:
                body.remove(geom)
    meshes = {g.get("mesh") for g in root.find("worldbody").iter("geom")}
    asset = root.find("asset")
    for item in list(asset):
        if item.tag != "mesh" or item.get("name") not in meshes:
            asset.remove(item)
    probe = ET.SubElement(root.find("worldbody"), "body", name="probe")
    ET.SubElement(probe, "freejoint")
    inertia = 0.4 * mass * radius**2
    ET.SubElement(
        probe,
        "inertial",
        pos="0 0 0",
        mass=str(mass),
        diaginertia=" ".join([str(inertia)] * 3),
    )
    ET.SubElement(probe, "geom", name="probe", type="sphere", size=str(radius))
    m = mj.MjModel.from_xml_string(ET.tostring(root, encoding="unicode"))
    d = mj.MjData(m)
    mj.mj_forward(m, d)
    gid = m.geom("probe").id

    def touch(p):
        d.body("probe").xfrc_applied[:] = 0
        d.qpos[-7:-4] = p
        mj.mj_forward(m, d)
        return {
            m.geom(i).name
            for c in d.contact
            if gid in c.geom
            for i in c.geom
            if i != gid
        }

    return m, d, touch
