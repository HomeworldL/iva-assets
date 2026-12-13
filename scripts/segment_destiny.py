"""Backward-compatible Destiny entry point. See segment_rails.py for all groups."""

import os

from segment_rails import camera, instance_lut, instance_mask, render_module
from station import ROOT

__all__ = ["camera", "instance_lut", "instance_mask"]


if __name__ == "__main__":
    os.chdir(ROOT)
    render_module("destiny")
