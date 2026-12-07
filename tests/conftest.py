"""Pytest configuration: keep skill folders pure text by disabling .pyc bytecode writes."""

from __future__ import annotations

import sys

sys.dont_write_bytecode = True
