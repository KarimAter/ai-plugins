"""Run ai_bridge.py with the "no delegate on Windows" rule lifted, so the job code can be tested with a fake tool.

Only tests use this. ai_bridge.py itself has no switch that lifts the rule.
"""
import os
import sys

PLUGIN = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(PLUGIN, "skills", "ai-bridge", "scripts"))
import bridge_platform  # noqa: E402

bridge_platform.check_delegate = lambda target: None
import ai_bridge  # noqa: E402

ai_bridge.__file__ = os.path.abspath(__file__)  # the background runner must start through this file too
if __name__ == "__main__":
    sys.exit(ai_bridge.main())
