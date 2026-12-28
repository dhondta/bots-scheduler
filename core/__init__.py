"""Core of Bots Scheduler, on top of NdScheduler.

The order matters: call core.config.configure before importing core.server.
"""
from . import compat
