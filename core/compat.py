"""Compatibility layer: PyBots 2.1.5 imports a function of Tinyscript 1 that was removed in Tinyscript 2."""
import tinyscript.helpers


if not hasattr(tinyscript.helpers, "u"):
    tinyscript.helpers.u = tinyscript.helpers.ensure_str
