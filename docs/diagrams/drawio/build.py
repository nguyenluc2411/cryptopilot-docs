"""Writes the two draw.io files of the SDD diagrams: python build.py <output dir>."""
import os
import sys

import activities
import states
from lib import write

out = sys.argv[1] if len(sys.argv) > 1 else os.path.dirname(os.path.abspath(__file__))
write(os.path.join(out, "CryptoPilot_SDD_State_Machines.drawio"), states.diagrams())
write(os.path.join(out, "CryptoPilot_SDD_Activity.drawio"), activities.diagrams())
print("written to", out)
