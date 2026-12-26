import bpy

assert bpy.app.version == (5, 2, 6), bpy.app.version
prefs = bpy.context.preferences.addons['cycles'].preferences
prefs.refresh_devices()
print("Cycles devices:", [(d.name, d.type) for d in prefs.devices])
print("OptiX available:", any(d.type == 'OPTIX' for d in prefs.devices))
