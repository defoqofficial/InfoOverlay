import bpy
from .. import __package__ as base_package

class MeshToolkitPreferences(bpy.types.AddonPreferences):
    # This must match the name of the root package directory name
    bl_idname = base_package

    show_advanced_settings: bpy.props.BoolProperty(
        name="Show Advanced Settings",
        description="Enable advanced features and settings in the UI",
        default=False
    )

    developer_mode: bpy.props.BoolProperty(
        name="Developer Mode",
        description="Display additional debugging parameters and options",
        default=False
    )

    def draw(self, context):
        layout = self.layout
        column = layout.column(align=True)

        row = column.row()
        row.prop(self, "show_advanced_settings", toggle=True)
        row.prop(self, "developer_mode", toggle=True)

        if self.show_advanced_settings:
            box = column.box()
            box.label(text="Advanced Settings (Blender 5.1 Extensions)", icon='SETTINGS')
            box.label(text=f"Package ID: {base_package}", icon='INFO')
            # You can add more complex configuration fields here.

def register():
    bpy.utils.register_class(MeshToolkitPreferences)

def unregister():
    bpy.utils.unregister_class(MeshToolkitPreferences)
