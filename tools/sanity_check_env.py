import os, shutil, sys
print("Python:", sys.version)
print("Cores:", os.cpu_count())
try:
    import openvino
    print("OpenVINO:", openvino.__version__)
except Exception as e:
    print("OpenVINO: not available -", e)
print("VTune:", shutil.which("vtune") or "NOT FOUND")
print("Advisor:", shutil.which("advisor") or "NOT FOUND")
print("Blender:", os.environ.get("BLENDER_EXE","(not set)"))
