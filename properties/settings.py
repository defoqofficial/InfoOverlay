import bpy

def update_viewport(self, context):
    """Callback to force redraw the 3D viewport immediately when settings change."""
    # Mark cache dirty so geometry is analyzed again on toggle/limit change
    try:
        from ..ui.viewport_overlay import _overlay_cache
        _overlay_cache["dirty"] = True
        _overlay_cache["active_object_name"] = None  # Force full re-analysis
    except Exception:
        pass
        
    if context.screen:
        for area in context.screen.areas:
            if area.type == 'VIEW_3D':
                area.tag_redraw()

class MeshToolkitSettings(bpy.types.PropertyGroup):
    # --- Viewport Overlay Settings ---
    show_overlay: bpy.props.BoolProperty(
        name="Show Viewport Overlay",
        description="Enable real-time mesh analysis overlay in the 3D Viewport",
        default=False,
        update=update_viewport
    )

    update_mode: bpy.props.EnumProperty(
        name="Update Mode",
        description="Select when the viewport overlay is updated",
        items=[
            ('REALTIME', "Realtime", "Automatically updates on every mesh edit"),
            ('INTERVAL', "Interval", "Automatically updates at a set interval"),
            ('MANUAL', "Manual", "Only updates when Analyze Mesh button is clicked")
        ],
        default='REALTIME',
        update=update_viewport
    )

    update_interval: bpy.props.FloatProperty(
        name="Update Interval",
        description="Minimum time (in seconds) between automatic updates in Interval mode",
        default=0.5,
        min=0.1,
        max=10.0,
        update=update_viewport
    )

    # --- Topology Toggles ---
    check_boundary_edges: bpy.props.BoolProperty(
        name="Boundary Edges",
        description="Show open/boundary edges (edges with exactly 1 face)",
        default=True,
        update=update_viewport
    )

    check_wire_edges: bpy.props.BoolProperty(
        name="Wire Edges",
        description="Show wire edges (edges with 0 connected faces)",
        default=True,
        update=update_viewport
    )

    check_multishared_edges: bpy.props.BoolProperty(
        name="Non-Manifold Edges",
        description="Show non-manifold edges (edges shared by more than 2 faces)",
        default=True,
        update=update_viewport
    )

    check_non_contiguous_edges: bpy.props.BoolProperty(
        name="Flipped Normals (Local)",
        description="Show edges where face winding is flipped relative to adjacent neighbors (patchwork)",
        default=True,
        update=update_viewport
    )

    check_non_manifold_verts: bpy.props.BoolProperty(
        name="Non-Manifold Vertices",
        description="Show vertices shared by disconnected face loops",
        default=True,
        update=update_viewport
    )

    check_flipped_normals: bpy.props.BoolProperty(
        name="Inside-Out Shells (Closed)",
        description="Show closed watertight meshes that are completely inside-out (inverted volume)",
        default=True,
        update=update_viewport
    )

    check_ngons: bpy.props.BoolProperty(
        name="N-Gons",
        description="Show faces with more than 4 vertices",
        default=False,
        update=update_viewport
    )

    check_tris: bpy.props.BoolProperty(
        name="Triangles",
        description="Show triangular faces (useful for quad-only modeling)",
        default=False,
        update=update_viewport
    )

    check_degenerate: bpy.props.BoolProperty(
        name="Degenerate Geometry",
        description="Show zero-length edges and zero-area faces",
        default=True,
        update=update_viewport
    )

    check_poles: bpy.props.BoolProperty(
        name="Topology Poles",
        description="Show topology poles (vertices with valence 3, 5, or 6+)",
        default=False,
        update=update_viewport
    )

    check_interior_faces: bpy.props.BoolProperty(
        name="Interior Faces",
        description="Show hidden faces inside the mesh volume",
        default=True,
        update=update_viewport
    )

    check_overhangs: bpy.props.BoolProperty(
        name="3D Print Overhangs",
        description="Show faces tilted downwards more than a threshold angle",
        default=False,
        update=update_viewport
    )

    overhang_angle: bpy.props.FloatProperty(
        name="Overhang Angle Limit",
        description="Angle threshold (in degrees) relative to the print direction (downwards)",
        default=45.0,
        min=0.0,
        max=90.0,
        update=update_viewport
    )

    # --- Performance Safety ---
    max_vertices: bpy.props.IntProperty(
        name="Max Vertices",
        description="Disable real-time overlay on meshes with more vertices than this to maintain performance",
        default=100000,
        min=1000,
        max=5000000,
        update=update_viewport
    )

    # --- HUD Configuration ---
    hud_show: bpy.props.BoolProperty(
        name="Show HUD Card",
        description="Draw a summary HUD card in the viewport",
        default=True,
        update=update_viewport
    )

    hud_position: bpy.props.EnumProperty(
        name="HUD Position",
        description="Position of the HUD card in the viewport",
        items=[
            ('BOTTOM_LEFT', "Bottom Left", "Bottom Left corner"),
            ('BOTTOM_RIGHT', "Bottom Right", "Bottom Right corner"),
            ('TOP_LEFT', "Top Left", "Top Left corner"),
            ('TOP_RIGHT', "Top Right", "Top Right corner"),
        ],
        default='BOTTOM_LEFT',
        update=update_viewport
    )

    # --- Viewport Styles ---
    edge_width: bpy.props.FloatProperty(
        name="Edge Thickness",
        description="Line width of highlighted edges in the viewport",
        default=5.0,
        min=1.0,
        max=10.0,
        update=update_viewport
    )

    vertex_size: bpy.props.FloatProperty(
        name="Vertex Size",
        description="Dot diameter of highlighted vertices in the viewport",
        default=12.0,
        min=1.0,
        max=20.0,
        update=update_viewport
    )

    check_bevel_clamp: bpy.props.BoolProperty(
        name="Bevel Clamp Overlap",
        description="Show vertices and edges that limit the bevel modifier width due to overlap clamping",
        default=False,
        update=update_viewport
    )

    bevel_clamp_use_modifier: bpy.props.BoolProperty(
        name="Sync with Bevel Modifier",
        description="Dynamically use the active Bevel modifier's width and limits as the threshold",
        default=True,
        update=update_viewport
    )

    bevel_clamp_threshold: bpy.props.FloatProperty(
        name="Bevel Clamp Threshold",
        description="Manual width threshold for bevel clamping when sync is off or no modifier is found",
        default=0.01,
        min=0.0001,
        max=10.0,
        step=0.001,
        unit='LENGTH',
        update=update_viewport
    )

    color_bevel_clamp: bpy.props.FloatVectorProperty(
        name="Bevel Clamp Color",
        subtype='COLOR',
        size=4,
        default=(1.0, 0.1, 0.1, 1.0),
        min=0.0, max=1.0,
        update=update_viewport
    )

    # --- Customizable Colors ---
    color_boundary: bpy.props.FloatVectorProperty(
        name="Boundary Edges Color",
        subtype='COLOR',
        size=4,
        default=(0.9, 0.9, 0.0, 1.0),
        min=0.0, max=1.0,
        update=update_viewport
    )

    color_wire: bpy.props.FloatVectorProperty(
        name="Wire Edges Color",
        subtype='COLOR',
        size=4,
        default=(0.9, 0.0, 0.9, 1.0),
        min=0.0, max=1.0,
        update=update_viewport
    )

    color_multishared: bpy.props.FloatVectorProperty(
        name="Non-Manifold Edges Color",
        subtype='COLOR',
        size=4,
        default=(1.0, 0.1, 0.1, 1.0),
        min=0.0, max=1.0,
        update=update_viewport
    )

    color_non_contiguous: bpy.props.FloatVectorProperty(
        name="Inconsistent Normals Color",
        subtype='COLOR',
        size=4,
        default=(1.0, 0.5, 0.0, 0.2),
        min=0.0, max=1.0,
        update=update_viewport
    )

    color_non_manifold_verts: bpy.props.FloatVectorProperty(
        name="Non-Manifold Verts Color",
        subtype='COLOR',
        size=4,
        default=(1.0, 0.1, 0.1, 1.0),
        min=0.0, max=1.0,
        update=update_viewport
    )

    color_flipped_normals: bpy.props.FloatVectorProperty(
        name="Flipped Faces Color",
        subtype='COLOR',
        size=4,
        default=(1.0, 0.2, 0.0, 0.2),
        min=0.0, max=1.0,
        update=update_viewport
    )

    color_ngons: bpy.props.FloatVectorProperty(
        name="N-Gons Color",
        subtype='COLOR',
        size=4,
        default=(0.5, 0.0, 0.8, 0.2),
        min=0.0, max=1.0,
        update=update_viewport
    )

    color_tris: bpy.props.FloatVectorProperty(
        name="Triangles Color",
        subtype='COLOR',
        size=4,
        default=(0.0, 0.4, 0.8, 0.15),
        min=0.0, max=1.0,
        update=update_viewport
    )

    color_degenerate: bpy.props.FloatVectorProperty(
        name="Degenerate Color",
        subtype='COLOR',
        size=4,
        default=(0.8, 0.0, 0.2, 1.0),
        min=0.0, max=1.0,
        update=update_viewport
    )

    color_pole_3: bpy.props.FloatVectorProperty(
        name="N-Poles Color (3-val)",
        subtype='COLOR',
        size=4,
        default=(0.1, 0.6, 1.0, 1.0),
        min=0.0, max=1.0,
        update=update_viewport
    )

    color_pole_5: bpy.props.FloatVectorProperty(
        name="E-Poles Color (5-val)",
        subtype='COLOR',
        size=4,
        default=(1.0, 0.6, 0.1, 1.0),
        min=0.0, max=1.0,
        update=update_viewport
    )

    color_pole_6: bpy.props.FloatVectorProperty(
        name="Complex Poles Color (6+ val)",
        subtype='COLOR',
        size=4,
        default=(1.0, 0.2, 0.2, 1.0),
        min=0.0, max=1.0,
        update=update_viewport
    )

    color_interior_faces: bpy.props.FloatVectorProperty(
        name="Interior Faces Color",
        subtype='COLOR',
        size=4,
        default=(1.0, 0.05, 0.5, 0.2),
        min=0.0, max=1.0,
        update=update_viewport
    )

    color_overhangs: bpy.props.FloatVectorProperty(
        name="Overhangs Color",
        subtype='COLOR',
        size=4,
        default=(0.9, 0.1, 0.1, 0.25),
        min=0.0, max=1.0,
        update=update_viewport
    )

    color_hud_bg: bpy.props.FloatVectorProperty(
        name="HUD Background",
        subtype='COLOR',
        size=4,
        default=(0.02, 0.02, 0.02, 0.75),
        min=0.0, max=1.0,
        update=update_viewport
    )

    color_hud_text: bpy.props.FloatVectorProperty(
        name="HUD Text",
        subtype='COLOR',
        size=4,
        default=(0.9, 0.9, 0.9, 1.0),
        min=0.0, max=1.0,
        update=update_viewport
    )

def register():
    bpy.utils.register_class(MeshToolkitSettings)
    bpy.types.Scene.realtime_overlay = bpy.props.PointerProperty(type=MeshToolkitSettings)

def unregister():
    if hasattr(bpy.types.Scene, "realtime_overlay"):
        del bpy.types.Scene.realtime_overlay
    bpy.utils.unregister_class(MeshToolkitSettings)
