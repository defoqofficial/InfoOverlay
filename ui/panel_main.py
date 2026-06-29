import bpy

class VIEW3D_PT_realtime_overlay_main(bpy.types.Panel):
    """Main Sidebar Panel for Realtime Overlay"""
    bl_space_type = 'VIEW_3D'
    bl_region_type = 'UI'
    bl_category = 'Realtime Overlay'
    bl_label = 'Realtime Overlay'
    bl_idname = 'VIEW3D_PT_realtime_overlay_main'

    def draw(self, context):
        layout = self.layout
        scene = context.scene
        settings = scene.realtime_overlay
        active_obj = context.active_object

        # Context validation
        if active_obj is None:
            layout.label(text="Select an object first", icon='ERROR')
            return
        elif active_obj.type != 'MESH':
            layout.label(text="Active object must be a Mesh", icon='ERROR')
            return
            
        # Draw main overlay toggle
        overlay_icon = 'HIDE_OFF' if settings.show_overlay else 'HIDE_ON'
        layout.prop(settings, "show_overlay", text="Viewport Overlay", icon=overlay_icon, toggle=True)
        
        # If overlay is enabled, draw its sub-panels
        if settings.show_overlay:
            # Update Trigger Configuration
            update_box = layout.box()
            update_box.label(text="Update Configuration", icon='FILE_REFRESH')
            col_update = update_box.column(align=True)
            col_update.prop(settings, "update_mode", text="Update Mode")
            if settings.update_mode == 'INTERVAL':
                col_update.prop(settings, "update_interval", slider=True, text="Interval (s)")
                
            if settings.update_mode in {'MANUAL', 'INTERVAL'}:
                row_btn = col_update.row(align=True)
                if settings.update_mode == 'MANUAL':
                    row_btn.scale_y = 1.15
                    row_btn.operator("mesh.realtime_overlay_analyze", text="Analyze Mesh", icon='FILE_REFRESH')
                else:
                    row_btn.operator("mesh.realtime_overlay_analyze", text="Analyze Mesh Now", icon='FILE_REFRESH')
            
            # Import cache safely
            from .viewport_overlay import _overlay_cache
            active_name = _overlay_cache.get("active_object_name")
            limit_exceeded = _overlay_cache.get("limit_exceeded", False)
            vertex_count = _overlay_cache.get("vertex_count", 0)
            
            # Live analysis stats display inside the sidebar
            if active_name and active_obj and active_name == active_obj.name:
                stats_box = layout.box()
                stats_box.label(text="Live Analysis Stats", icon='INFO')
                
                if limit_exceeded:
                    row_warn = stats_box.row()
                    row_warn.alert = True
                    row_warn.label(text="Mesh too large!", icon='ERROR')
                    stats_box.label(text=f"Verts: {vertex_count:,} (Max: {settings.max_vertices:,})")
                else:
                    counts = _overlay_cache.get("counts", {})
                    
                    # Highlight critical issues (manifold errors) and count others
                    issue_configs = [
                        ("multishared_edges", "Non-Manifold Edges", settings.check_multishared_edges, 'CANCEL', True),
                        ("non_manifold_verts", "Non-Manifold Verts", settings.check_non_manifold_verts, 'DOT', True),
                        ("non_contiguous_edges", "Flipped Normals (Local)", settings.check_non_contiguous_edges, 'MOD_NORMALEDIT', False),
                        ("flipped_faces", "Inside-Out Shells", settings.check_flipped_normals, 'ORIENTATION_LOCAL', False),
                        ("wire_edges", "Wire Edges", settings.check_wire_edges, 'ERROR', False),
                        ("boundary_edges", "Boundary Edges", settings.check_boundary_edges, 'MESH_PLANE', False),
                        ("ngon_faces", "N-Gons", settings.check_ngons, 'OVERLAY', False),
                        ("tri_faces", "Triangles", settings.check_tris, 'MESH_GRID', False),
                        ("degenerate_edges", "Degenerate Edges", settings.check_degenerate, 'KEYTYPE_BREAKDOWN_VEC', True),
                        ("degenerate_faces", "Degenerate Faces", settings.check_degenerate, 'PROP_OFF', True),
                        ("poles_3", "N-Poles (3-val)", settings.check_poles, 'VERTEXSEL', False),
                        ("poles_5", "E-Poles (5-val)", settings.check_poles, 'VERTEXSEL', False),
                        ("poles_6", "Complex Poles (6+)", settings.check_poles, 'VERTEXSEL', False),
                        ("interior_faces", "Interior Faces", settings.check_interior_faces, 'MESH_ICOSPHERE', True),
                        ("overhang_faces", "Overhangs", settings.check_overhangs, 'FREEZE', False)
                    ]
                    
                    has_issues = False
                    grid = stats_box.grid_flow(columns=2, align=True)
                    for key, label, enabled, icon, alert in issue_configs:
                        if enabled:
                            count = counts.get(key, 0)
                            if count > 0:
                                row_item = grid.row()
                                row_item.alert = alert
                                row_item.label(text=f"{label}: {count}", icon=icon)
                                has_issues = True
                                
                    if not has_issues:
                        stats_box.label(text="All checks passed! ✨", icon='CHECKMARK')
            elif active_obj and active_obj.type == 'MESH':
                stats_box = layout.box()
                stats_box.label(text="Evaluating geometry...", icon='FILE_REFRESH')
                
            # 1. Topology Checks
            check_box = layout.box()
            check_box.label(text="Geometry Checks", icon='FILTER')
            col = check_box.column(align=True)
            
            # Non-Manifold Edges
            row = col.row(align=True)
            if settings.check_multishared_edges:
                split = row.split(factor=0.85, align=True)
                split.prop(settings, "check_multishared_edges")
                split.prop(settings, "color_multishared", text="")
            else:
                row.prop(settings, "check_multishared_edges")
                
            # Inconsistent Normals
            row = col.row(align=True)
            if settings.check_non_contiguous_edges:
                split = row.split(factor=0.85, align=True)
                split.prop(settings, "check_non_contiguous_edges")
                split.prop(settings, "color_non_contiguous", text="")
            else:
                row.prop(settings, "check_non_contiguous_edges")
                
            # Non-Manifold Vertices
            row = col.row(align=True)
            if settings.check_non_manifold_verts:
                split = row.split(factor=0.85, align=True)
                split.prop(settings, "check_non_manifold_verts")
                split.prop(settings, "color_non_manifold_verts", text="")
            else:
                row.prop(settings, "check_non_manifold_verts")
                
            # Flipped Normals (Closed)
            row = col.row(align=True)
            if settings.check_flipped_normals:
                split = row.split(factor=0.85, align=True)
                split.prop(settings, "check_flipped_normals")
                split.prop(settings, "color_flipped_normals", text="")
            else:
                row.prop(settings, "check_flipped_normals")
                
            # Wire Edges
            row = col.row(align=True)
            if settings.check_wire_edges:
                split = row.split(factor=0.85, align=True)
                split.prop(settings, "check_wire_edges")
                split.prop(settings, "color_wire", text="")
            else:
                row.prop(settings, "check_wire_edges")
                
            # Boundary Edges
            row = col.row(align=True)
            if settings.check_boundary_edges:
                split = row.split(factor=0.85, align=True)
                split.prop(settings, "check_boundary_edges")
                split.prop(settings, "color_boundary", text="")
            else:
                row.prop(settings, "check_boundary_edges")
                
            # N-Gons
            row = col.row(align=True)
            if settings.check_ngons:
                split = row.split(factor=0.85, align=True)
                split.prop(settings, "check_ngons")
                split.prop(settings, "color_ngons", text="")
            else:
                row.prop(settings, "check_ngons")
                
            # Triangles
            row = col.row(align=True)
            if settings.check_tris:
                split = row.split(factor=0.85, align=True)
                split.prop(settings, "check_tris")
                split.prop(settings, "color_tris", text="")
            else:
                row.prop(settings, "check_tris")
                
            # Degenerate Geometry
            row = col.row(align=True)
            if settings.check_degenerate:
                split = row.split(factor=0.85, align=True)
                split.prop(settings, "check_degenerate")
                split.prop(settings, "color_degenerate", text="")
            else:
                row.prop(settings, "check_degenerate")
                
            # Topology Poles
            row = col.row(align=True)
            if settings.check_poles:
                split = row.split(factor=0.55, align=True)
                split.prop(settings, "check_poles")
                row_colors = split.row(align=True)
                row_colors.prop(settings, "color_pole_3", text="")
                row_colors.prop(settings, "color_pole_5", text="")
                row_colors.prop(settings, "color_pole_6", text="")
            else:
                row.prop(settings, "check_poles")
                
            # Interior Faces
            row = col.row(align=True)
            if settings.check_interior_faces:
                split = row.split(factor=0.85, align=True)
                split.prop(settings, "check_interior_faces")
                split.prop(settings, "color_interior_faces", text="")
            else:
                row.prop(settings, "check_interior_faces")
                
            # 3D Print Overhangs
            row = col.row(align=True)
            if settings.check_overhangs:
                split = row.split(factor=0.85, align=True)
                split.prop(settings, "check_overhangs")
                split.prop(settings, "color_overhangs", text="")
                
                # Expose overhang_angle slider directly below the checkbox
                col_angle = col.column(align=True)
                col_angle.prop(settings, "overhang_angle", slider=True, text="Overhang Angle")
            else:
                row.prop(settings, "check_overhangs")
            
            # Bevel Clamp Overlaps
            row = col.row(align=True)
            if settings.check_bevel_clamp:
                split = row.split(factor=0.85, align=True)
                split.prop(settings, "check_bevel_clamp")
                split.prop(settings, "color_bevel_clamp", text="")
                
                # Check for active bevel modifier
                bev_mod = None
                for mod in active_obj.modifiers:
                    if mod.type == 'BEVEL' and mod.show_viewport:
                        bev_mod = mod
                        break
                
                col_bevel = col.column(align=True)
                col_bevel.prop(settings, "bevel_clamp_use_modifier")
                
                if settings.bevel_clamp_use_modifier and bev_mod:
                    # Inform user we are using modifier settings
                    limit_desc = bev_mod.limit_method
                    if limit_desc == 'NONE':
                        limit_desc = "All Edges"
                    elif limit_desc == 'ANGLE':
                        import math
                        limit_desc = f"Angle >= {math.degrees(bev_mod.angle_limit):.1f}°"
                    elif limit_desc == 'WEIGHT':
                        limit_desc = "Bevel Weights"
                    elif limit_desc == 'VGROUP':
                        limit_desc = f"Group: {bev_mod.vertex_group}"
                    
                    row_info = col_bevel.row()
                    row_info.enabled = False  # Make it read-only
                    row_info.label(text=f"Sync: {bev_mod.width * 1000.0:.2f}mm ({limit_desc})", icon='LINKED')
                else:
                    if settings.bevel_clamp_use_modifier:
                        row_warn = col_bevel.row()
                        row_warn.alert = True
                        row_warn.label(text="No active Bevel modifier found!", icon='ERROR')
                    col_bevel.prop(settings, "bevel_clamp_threshold", slider=True, text="Threshold")
            else:
                row.prop(settings, "check_bevel_clamp")
            
            # 2. Viewport Style & HUD configuration
            style_box = layout.box()
            style_box.label(text="Viewport & HUD Styles", icon='RESTRICT_VIEW_OFF')
            col = style_box.column(align=True)
            col.prop(settings, "edge_width", slider=True)
            col.prop(settings, "vertex_size", slider=True)
            col.prop(settings, "max_vertices")
            
            col.separator()
            col.prop(settings, "hud_show")
            if settings.hud_show:
                col.prop(settings, "hud_position")
                row_bg = col.row(align=True)
                split_bg = row_bg.split(factor=0.75, align=True)
                split_bg.label(text="HUD Background")
                split_bg.prop(settings, "color_hud_bg", text="")
                row_text = col.row(align=True)
                split_text = row_text.split(factor=0.75, align=True)
                split_text.label(text="HUD Text")
                split_text.prop(settings, "color_hud_text", text="")
                
            col.separator()

        # Developer / Preference shortcut section
        prefs = None
        try:
            from .. import __package__ as base_package
            prefs = context.preferences.addons[base_package].preferences
        except Exception:
            try:
                alternative = base_package.split('.')[-1]
                prefs = context.preferences.addons[alternative].preferences
            except Exception:
                pass
                
        if prefs and getattr(prefs, "developer_mode", False):
            dev_box = layout.box()
            dev_box.label(text="Developer Settings", icon='CONSOLE')
            dev_box.label(text=f"Active Mode: {context.mode}", icon='CONSOLE')
            dev_box.label(text=f"Select Mode: {str(context.tool_settings.mesh_select_mode[:])}", icon='VERTEXSEL')
