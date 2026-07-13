"""
PyInstaller runtime hook for PyTorch.
Adds torch DLL directories to the DLL search path so that c10.dll
and its dependencies can be found at runtime in a frozen (packaged) build.
"""
import os
import sys

# When frozen by PyInstaller, sys._MEIPASS points to the _internal folder
if getattr(sys, 'frozen', False):
    base = sys._MEIPASS

    # Directories that contain torch DLLs (check both root and _internal)
    torch_dirs = [
        os.path.join(base, 'torch', 'lib'),
        os.path.join(base, 'torch', 'bin'),
        os.path.join(base, 'torch'),
        os.path.join(base, '_internal', 'torch', 'lib'),
        os.path.join(base, '_internal', 'torch', 'bin'),
        os.path.join(base, '_internal', 'torch'),
    ]

    all_dirs = torch_dirs

    for d in all_dirs:
        if os.path.isdir(d):
            # Python 3.8+ on Windows: os.add_dll_directory
            try:
                os.add_dll_directory(d)
            except (OSError, AttributeError):
                pass
            # Also prepend to PATH as fallback
            os.environ['PATH'] = d + os.pathsep + os.environ.get('PATH', '')
