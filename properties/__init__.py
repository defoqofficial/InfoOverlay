# Support dynamic reloading
if "bpy" in locals():
    import importlib
    if "settings" in locals():
        importlib.reload(settings)

from . import settings

def register():
    settings.register()

def unregister():
    settings.unregister()
