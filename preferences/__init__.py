# Support dynamic reloading
if "bpy" in locals():
    import importlib
    if "pref_settings" in locals():
        importlib.reload(pref_settings)

from . import pref_settings

def register():
    pref_settings.register()

def unregister():
    pref_settings.unregister()
