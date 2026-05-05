"""Compatibility exports for importing from the parent workspace.

When the project root itself is on ``sys.path`` this file is ignored and the
inner ``translator_agent`` package is imported directly. When the parent
workspace is on ``sys.path``, this module re-exports the inner package so older
local imports keep working.
"""

from __future__ import annotations

import sys

from . import translator_agent as _package
from .translator_agent import *  # noqa: F401,F403
from .translator_agent import agent as _agent
from .translator_agent import config as _config
from .translator_agent import prompts as _prompts
from .translator_agent import schemas as _schemas

sys.modules[__name__ + ".agent"] = _agent
sys.modules[__name__ + ".config"] = _config
sys.modules[__name__ + ".prompts"] = _prompts
sys.modules[__name__ + ".schemas"] = _schemas

__all__ = _package.__all__
