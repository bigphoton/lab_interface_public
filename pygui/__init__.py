# Add the trunk to the system path
import os, sys

folder = os.path.dirname(__file__)
top_level = folder.split(os.sep)[:-1]
trunk = os.sep.join(top_level)
sys.path.append(trunk)