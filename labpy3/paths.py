import os
from sys import platform


########################################################
# Path for SWIR Dropbox
########################################################
if platform == "linux" or platform == "linux2":
    # Linux
    swir_dropbox = os.path.expanduser("~/Dropbox/SWIR/")
elif platform == "win32":
    # Windows
    swir_dropbox = os.path.expanduser("~/Dropbox (Personal)/SWIR/")
else:
    raise EnvironmentError("Unsupported platform: {}".format(platform))


########################################################
# Paths for specific experiments
########################################################
cryo_kerr = swir_dropbox + "Experiments/CRYO_KERR/"


########################################################
# Check paths are valid and report
########################################################
if __name__ == "__main__":
    print("SWIR Dropbox Path: ", swir_dropbox)
    if os.path.exists(swir_dropbox):
        print("SWIR Dropbox path is valid.")
    print("CRYO_KERR Path: ", cryo_kerr)
    if os.path.exists(cryo_kerr):
        print("CRYO_KERR path is valid.")


