import bpy
import gpu
import blf
import time
from gpu_extras.batch import batch_for_shader
from ..utils.mesh_analysis import analyze_mesh

# Globals for update trigger rate-limiting
_last_update_time = 0.0
_interval_update_pending = False

# Global singleton cache for analysis data and compiled GPU batches
_overlay_cache = {
    "dirty": True,
    "active_object_name": None,
    "limit_exceeded": False,
    "vertex_count": 0,
    "counts": {},
    "coords": {},
    "batches": {}
}

# Viewport handler references
_draw_handler_view = None
_draw_handler_pixel = None

def clear_gpu_batches():
    """Frees compiled GPU batch objects."""
    global _overlay_cache
    _overlay_cache["batches"].clear()

def clear_cache_data():
    """Clears all cached geometry data and counts."""
    global _overlay_cache
    _overlay_cache["coords"].clear()
    _overlay_cache["counts"].clear()
    clear_gpu_batches()

def rebuild_gpu_batches(coords):
    """Compiles coordinate lists into GPU draw batches."""
    global _overlay_cache
    clear_gpu_batches()
    
    if not coords:
        _overlay_cache["dirty"] = False
        return
        
    batches = {}
    
    # 1. Line Primitives (Edges)
    try:
        shader_line = gpu.shader.from_builtin('POLYLINE_UNIFORM_COLOR')
    except Exception:
        shader_line = gpu.shader.from_builtin('UNIFORM_COLOR')
        
    line_keys = [
        "wire_edges", "boundary_edges", "multishared_edges", 
        "degenerate_edges"
    ]
    for key in line_keys:
        pts = coords.get(key, [])
        if pts:
            try:
                batches[key] = batch_for_shader(shader_line, 'LINES', {"pos": pts})
            except Exception as e:
                print(f"Mesh Toolkit: failed to compile batch for {key}: {e}")
                
    # 2. Point Primitives (Vertices)
    point_keys = ["non_manifold_verts", "ngon_verts", "poles_3", "poles_5", "poles_6"]
    for key in point_keys:
        pts = coords.get(key, [])
        if pts:
            try:
                shader_point = gpu.shader.from_builtin('POINT_UNIFORM_COLOR')
                batches[key] = (batch_for_shader(shader_point, 'POINTS', {"pos": pts}), True)
            except Exception:
                shader_point = gpu.shader.from_builtin('UNIFORM_COLOR')
                batches[key] = (batch_for_shader(shader_point, 'POINTS', {"pos": pts}), False)
            
    # 3. Triangle Primitives (Faces)
    try:
        shader_face = gpu.shader.from_builtin('UNIFORM_COLOR')
    except Exception:
        shader_face = gpu.shader.from_builtin('3D_UNIFORM_COLOR')
        
    face_keys = [
        "flipped_faces", "non_contiguous_faces", "ngon_faces", 
        "tri_faces", "degenerate_faces", "interior_faces", "overhang_faces"
    ]
    for key in face_keys:
        pts = coords.get(key, [])
        if pts:
            try:
                batches[key] = batch_for_shader(shader_face, 'TRIS', {"pos": pts})
            except Exception as e:
                print(f"Mesh Toolkit: failed to compile batch for {key}: {e}")
                
    _overlay_cache["batches"] = batches
    _overlay_cache["dirty"] = False

def draw_viewport_callback_view():
    """3D Space Drawing Callback (runs POST_VIEW in 3D world space)."""
    context = bpy.context
    
    # Verify settings availability
    if not hasattr(context.scene, "realtime_overlay"):
        return
        
    settings = context.scene.realtime_overlay
    if not settings.show_overlay:
        return
        
    global _overlay_cache
    if not _overlay_cache["active_object_name"]:
        return
        
    # Recompile batches inside the GPU drawing context if marked dirty
    if _overlay_cache["dirty"]:
        rebuild_gpu_batches(_overlay_cache["coords"])
        
    batches = _overlay_cache["batches"]
    if not batches:
        return
        
    viewport_size = gpu.state.viewport_get()[2:]
    
    # Save previous depth test state
    try:
        prev_depth_test = gpu.state.depth_test_get()
    except Exception:
        prev_depth_test = 'NONE'
        
    # Enable depth testing so overlays are occluded by mesh geometry
    gpu.state.depth_test_set('LESS_EQUAL')
    
    # 1. Draw Transparent Face Overlays (TRIS)
    gpu.state.blend_set('ALPHA')
    gpu.state.face_culling_set('NONE') # Disable culling so overlays show on both front and back faces
    try:
        shader_face = gpu.shader.from_builtin('UNIFORM_COLOR')
    except Exception:
        shader_face = gpu.shader.from_builtin('3D_UNIFORM_COLOR')
        
    shader_face.bind()
    
    face_configs = [
        ("flipped_faces", settings.color_flipped_normals),
        ("non_contiguous_faces", settings.color_non_contiguous),
        ("ngon_faces", settings.color_ngons),
        ("tri_faces", settings.color_tris),
        ("degenerate_faces", settings.color_degenerate),
        ("interior_faces", settings.color_interior_faces),
        ("overhang_faces", settings.color_overhangs)
    ]
    
    for key, color in face_configs:
        batch = batches.get(key)
        if batch:
            shader_face.uniform_float("color", color)
            batch.draw(shader_face)
            
    gpu.state.face_culling_set('BACK') # Restore default face culling
            
    # 2. Draw Thick Line Overlays (LINES)
    try:
        shader_line = gpu.shader.from_builtin('POLYLINE_UNIFORM_COLOR')
        shader_line.bind()
        shader_line.uniform_float("viewportSize", viewport_size)
        shader_line.uniform_float("lineWidth", settings.edge_width)
        use_polyline_shader = True
    except Exception:
        # Fallback to older line drawing
        shader_line = gpu.shader.from_builtin('UNIFORM_COLOR')
        shader_line.bind()
        gpu.state.line_width_set(settings.edge_width)
        use_polyline_shader = False
        
    line_configs = [
        ("wire_edges", settings.color_wire),
        ("boundary_edges", settings.color_boundary),
        ("multishared_edges", settings.color_multishared),
        ("degenerate_edges", settings.color_degenerate)
    ]
    
    for key, color in line_configs:
        batch = batches.get(key)
        if batch:
            shader_line.uniform_float("color", color)
            batch.draw(shader_line)
            
    if not use_polyline_shader:
        gpu.state.line_width_set(1.0) # Reset fallback
        
    # 3. Draw Point Overlays (VERTICES)
    point_configs = [
        ("non_manifold_verts", settings.color_non_manifold_verts),
        ("ngon_verts", settings.color_ngons),
        ("poles_3", settings.color_pole_3),
        ("poles_5", settings.color_pole_5),
        ("poles_6", settings.color_pole_6)
    ]
    for key, color in point_configs:
        pt_data = batches.get(key)
        if pt_data:
            batch, is_point_shader = pt_data
            color_opaque = (color[0], color[1], color[2], 1.0) # Force solid alpha for visibility
            if is_point_shader:
                # Enable program point size so the shader size uniform controls vertex size
                has_program_pt = hasattr(gpu.state, 'program_point_size_set')
                if has_program_pt:
                    try:
                        gpu.state.program_point_size_set(True)
                    except Exception:
                        pass
                        
                shader_point = gpu.shader.from_builtin('POINT_UNIFORM_COLOR')
                shader_point.bind()
                shader_point.uniform_float("color", color_opaque)
                shader_point.uniform_float("size", settings.vertex_size)
                batch.draw(shader_point)
                
                if has_program_pt:
                    try:
                        gpu.state.program_point_size_set(False)
                    except Exception:
                        pass
            else:
                shader_point = gpu.shader.from_builtin('UNIFORM_COLOR')
                shader_point.bind()
                shader_point.uniform_float("color", color_opaque)
                gpu.state.point_size_set(settings.vertex_size)
                batch.draw(shader_point)
                gpu.state.point_size_set(1.0) # Reset fallback
            
    # Restore previous states
    gpu.state.blend_set('NONE')
    gpu.state.depth_test_set(prev_depth_test)

def draw_viewport_callback_pixel():
    """2D Screen Space Drawing Callback (runs POST_PIXEL for the HUD)."""
    context = bpy.context
    
    if not hasattr(context.scene, "realtime_overlay"):
        return
        
    settings = context.scene.realtime_overlay
    if not settings.show_overlay or not settings.hud_show:
        return
        
    global _overlay_cache
    active_name = _overlay_cache.get("active_object_name")
    if not active_name:
        return
        
    counts = _overlay_cache.get("counts", {})
    limit_exceeded = _overlay_cache.get("limit_exceeded", False)
    vertex_count = _overlay_cache.get("vertex_count", 0)
    
    # 1. Build Left Column Content (Info & Stats)
    left_lines = [f"Mesh: {active_name}"]
    
    if limit_exceeded:
        left_lines.append("⚠️ Limit Exceeded!")
        left_lines.append(f"Verts: {vertex_count:,} (Max: {settings.max_vertices:,})")
    else:
        left_lines.append(f"Verts: {vertex_count:,}")
        
        issue_configs = [
            ("wire_edges", "Wire Edges", settings.check_wire_edges),
            ("boundary_edges", "Boundary Edges", settings.check_boundary_edges),
            ("multishared_edges", "Non-Manifold Edges", settings.check_multishared_edges),
            ("non_contiguous_edges", "Flipped Normals (Local)", settings.check_non_contiguous_edges),
            ("non_manifold_verts", "Non-Manifold Verts", settings.check_non_manifold_verts),
            ("flipped_faces", "Inside-Out Shells", settings.check_flipped_normals),
            ("ngon_faces", "N-Gons", settings.check_ngons),
            ("tri_faces", "Triangles", settings.check_tris),
            ("degenerate_edges", "Degenerate Edges", settings.check_degenerate),
            ("degenerate_faces", "Degenerate Faces", settings.check_degenerate),
            ("poles_3", "N-Poles (3-val)", settings.check_poles),
            ("poles_5", "E-Poles (5-val)", settings.check_poles),
            ("poles_6", "Complex Poles (6+ val)", settings.check_poles),
            ("interior_faces", "Interior Faces", settings.check_interior_faces),
            ("overhang_faces", "Overhangs", settings.check_overhangs)
        ]
        
        has_issues = False
        issue_lines = []
        for key, label, enabled in issue_configs:
            if enabled:
                count = counts.get(key, 0)
                if count > 0:
                    issue_lines.append(f"  {label}: {count}")
                    has_issues = True
                    
        if has_issues:
            left_lines.append("Issues:")
            left_lines.extend(issue_lines)
        else:
            left_lines.append("All checks passed! ✨")
            
    # 2. Build Right Column Content (Legend)
    right_lines = []
    right_colors = []
    
    legend_configs = [
        ("check_multishared_edges", "Non-Manifold Edges", "color_multishared"),
        ("check_non_contiguous_edges", "Flipped Normals (Local)", "color_non_contiguous"),
        ("check_non_manifold_verts", "Non-Manifold Verts", "color_non_manifold_verts"),
        ("check_flipped_normals", "Inside-Out Shells", "color_flipped_normals"),
        ("check_wire_edges", "Wire Edges", "color_wire"),
        ("check_boundary_edges", "Boundary Edges", "color_boundary"),
        ("check_ngons", "N-Gons", "color_ngons"),
        ("check_tris", "Triangles", "color_tris"),
        ("check_degenerate", "Degenerate Elements", "color_degenerate"),
        ("check_poles", "N-Poles (3-val)", "color_pole_3"),
        ("check_poles", "E-Poles (5-val)", "color_pole_5"),
        ("check_poles", "Complex Poles (6+)", "color_pole_6"),
        ("check_interior_faces", "Interior Faces", "color_interior_faces"),
        ("check_overhangs", "3D Print Overhangs", "color_overhangs")
    ]
    
    for prop_name, label, color_name in legend_configs:
        if getattr(settings, prop_name, False):
            color = getattr(settings, color_name, None)
            if color is not None:
                right_lines.append(label)
                right_colors.append(color)
                
    if right_lines:
        right_lines.insert(0, "Legend:")
        right_colors.insert(0, None)
        
    # 3. Dimensions & Coordinates
    line_height = 18
    box_padding = 12
    col_spacing = 24
    
    font_id = 0
    blf.size(font_id, 13)
    
    # Calculate column widths dynamically
    max_left_width = 0
    for line in left_lines:
        w, h = blf.dimensions(font_id, line)
        if w > max_left_width:
            max_left_width = w
            
    max_right_width = 0
    for i, line in enumerate(right_lines):
        w, h = blf.dimensions(font_id, line)
        row_w = w + (18 if right_colors[i] else 0)
        if row_w > max_right_width:
            max_right_width = row_w
            
    left_col_width = max(130, max_left_width)
    right_col_width = max(130, max_right_width) if right_lines else 0
    actual_spacing = col_spacing if right_lines else 0
    
    box_width = left_col_width + actual_spacing + right_col_width + box_padding * 2
    max_lines = max(len(left_lines), len(right_lines))
    box_height = max_lines * line_height + box_padding * 2
    
    region_width = context.region.width
    region_height = context.region.height
    
    if settings.hud_position == 'TOP_LEFT':
        x = 20
        y = region_height - box_height - 20
    elif settings.hud_position == 'TOP_RIGHT':
        x = region_width - box_width - 20
        y = region_height - box_height - 20
    elif settings.hud_position == 'BOTTOM_RIGHT':
        x = region_width - box_width - 20
        y = 20
    else: # BOTTOM_LEFT
        x = 20
        y = 20
        
    x1, y1 = x, y
    x2, y2 = x + box_width, y + box_height
    
    # 4. Compile background shader
    try:
        shader_2d = gpu.shader.from_builtin('2D_UNIFORM_COLOR')
        vertices = [(x1, y1), (x2, y1), (x2, y2), (x1, y1), (x2, y2), (x1, y2)]
        is_shader_2d = True
    except Exception:
        shader_2d = gpu.shader.from_builtin('UNIFORM_COLOR')
        vertices = [(x1, y1, 0.0), (x2, y1, 0.0), (x2, y2, 0.0), (x1, y1, 0.0), (x2, y2, 0.0), (x1, y2, 0.0)]
        is_shader_2d = False
        
    batch_bg = batch_for_shader(shader_2d, 'TRIS', {"pos": vertices})
    
    gpu.state.blend_set('ALPHA')
    shader_2d.bind()
    shader_2d.uniform_float("color", settings.color_hud_bg)
    batch_bg.draw(shader_2d)
    
    # Draw vertical separator line between columns if legend is present
    if right_lines:
        sep_x = x1 + box_padding + left_col_width + (actual_spacing / 2.0)
        sep_y1 = y1 + box_padding
        sep_y2 = y2 - box_padding
        sx1 = sep_x - 0.5
        sx2 = sep_x + 0.5
        if is_shader_2d:
            s_verts = [(sx1, sep_y1), (sx2, sep_y1), (sx2, sep_y2), (sx1, sep_y1), (sx2, sep_y2), (sx1, sep_y2)]
        else:
            s_verts = [(sx1, sep_y1, 0.0), (sx2, sep_y1, 0.0), (sx2, sep_y2, 0.0), (sx1, sep_y1, 0.0), (sx2, sep_y2, 0.0), (sx1, sep_y2, 0.0)]
        
        batch_sep = batch_for_shader(shader_2d, 'TRIS', {"pos": s_verts})
        shader_2d.bind()
        sep_color = (settings.color_hud_text[0], settings.color_hud_text[1], settings.color_hud_text[2], 0.15)
        shader_2d.uniform_float("color", sep_color)
        batch_sep.draw(shader_2d)
        
    # 5. Draw Left Column Text
    blf.size(font_id, 13)
    blf.color(font_id, settings.color_hud_text[0], settings.color_hud_text[1], settings.color_hud_text[2], 1.0)
    
    for i, line in enumerate(left_lines):
        line_y = y2 - box_padding - (i + 1) * line_height + 4
        blf.position(font_id, x + box_padding, line_y, 0)
        if i == 0:
            blf.size(font_id, 14)
            blf.draw(font_id, line)
            blf.size(font_id, 13)
        else:
            blf.draw(font_id, line)
            
    # 6. Draw Right Column Text (Legend)
    if right_lines:
        for i, line in enumerate(right_lines):
            line_y = y2 - box_padding - (i + 1) * line_height + 4
            rx = x + box_padding + left_col_width + actual_spacing
            
            color = right_colors[i]
            text_x_offset = 18 if color is not None else 0
            
            blf.position(font_id, rx + text_x_offset, line_y, 0)
            blf.color(font_id, settings.color_hud_text[0], settings.color_hud_text[1], settings.color_hud_text[2], 1.0)
            
            if i == 0:
                blf.size(font_id, 14)
                blf.draw(font_id, line)
                blf.size(font_id, 13)
            else:
                blf.draw(font_id, line)
                
            # Draw color block
            if color is not None:
                bx1 = rx
                by1 = line_y + 2
                bx2 = bx1 + 10
                by2 = by1 + 10
                
                if is_shader_2d:
                    b_verts = [(bx1, by1), (bx2, by1), (bx2, by2), (bx1, by1), (bx2, by2), (bx1, by2)]
                else:
                    b_verts = [(bx1, by1, 0.0), (bx2, by1, 0.0), (bx2, by2, 0.0), (bx1, by1, 0.0), (bx2, by2, 0.0), (bx1, by2, 0.0)]
                    
                batch_indicator = batch_for_shader(shader_2d, 'TRIS', {"pos": b_verts})
                shader_2d.bind()
                shader_2d.uniform_float("color", (color[0], color[1], color[2], 1.0))
                batch_indicator.draw(shader_2d)
                
    gpu.state.blend_set('NONE')

def force_recalculate_overlay():
    """Manually forces a recalculation of the active object's overlay data."""
    context = bpy.context
    active_obj = context.active_object
    if not active_obj or active_obj.type != 'MESH':
        return
        
    settings = context.scene.realtime_overlay
    res = analyze_mesh(active_obj, settings)
    if res:
        global _overlay_cache
        _overlay_cache["active_object_name"] = active_obj.name
        _overlay_cache["limit_exceeded"] = res["limit_exceeded"]
        _overlay_cache["vertex_count"] = res["vertex_count"]
        _overlay_cache["counts"] = res["counts"]
        _overlay_cache["coords"] = res["coords"]
        _overlay_cache["dirty"] = True
        
        if context.screen:
            for area in context.screen.areas:
                if area.type == 'VIEW_3D':
                    area.tag_redraw()

class MESH_OT_realtime_overlay_analyze(bpy.types.Operator):
    """Manually analyze the active mesh for geometry issues"""
    bl_idname = "mesh.realtime_overlay_analyze"
    bl_label = "Analyze Mesh"
    bl_description = "Manually analyze the active mesh for geometry issues"
    bl_options = {'REGISTER', 'UNDO'}
    
    @classmethod
    def poll(cls, context):
        return context.active_object and context.active_object.type == 'MESH'
        
    def execute(self, context):
        force_recalculate_overlay()
        return {'FINISHED'}

def interval_timer_callback():
    """Periodically checks if an update is pending in Interval mode and executes it."""
    context = bpy.context
    if not context or not hasattr(context, "scene") or not context.scene:
        return 0.1
        
    settings = getattr(context.scene, "realtime_overlay", None)
    if not settings or not settings.show_overlay:
        return 0.1
        
    if settings.update_mode != 'INTERVAL':
        return 0.1
        
    global _interval_update_pending, _last_update_time
    if _interval_update_pending:
        now = time.time()
        if now - _last_update_time >= settings.update_interval:
            force_recalculate_overlay()
            _last_update_time = now
            _interval_update_pending = False
            
    return 0.1

@bpy.app.handlers.persistent
def depsgraph_update_handler(scene, depsgraph):
    """Event handler that detects mesh changes and recalculates issue coordinates."""
    settings = scene.realtime_overlay
    if not settings.show_overlay:
        return
        
    context = bpy.context
    active_obj = context.active_object
    
    if not active_obj or active_obj.type != 'MESH':
        global _overlay_cache
        if _overlay_cache["active_object_name"] is not None:
            _overlay_cache["active_object_name"] = None
            _overlay_cache["dirty"] = True
            clear_cache_data()
        return
        
    # Recalculate if active object name changed or depsgraph shows it was updated
    is_updated = False
    if _overlay_cache["active_object_name"] != active_obj.name:
        is_updated = True
    else:
        for update in depsgraph.updates:
            uid = update.id
            # Direct match
            if uid == active_obj or uid == active_obj.data:
                is_updated = True
                break
            # Match via evaluated .original references
            orig = getattr(uid, "original", None)
            if orig and (orig == active_obj or orig == active_obj.data):
                is_updated = True
                break
            # Name-based match (evaluated IDs have the same name)
            if uid.name == active_obj.name or uid.name == active_obj.data.name:
                is_updated = True
                break
                
    if is_updated:
        # If the active object changed, clear the old cache immediately to prevent ghost overlays
        if _overlay_cache["active_object_name"] != active_obj.name:
            _overlay_cache["active_object_name"] = None
            _overlay_cache["dirty"] = True
            clear_cache_data()
            if context.screen:
                for area in context.screen.areas:
                    if area.type == 'VIEW_3D':
                        area.tag_redraw()
                        
        if settings.update_mode == 'REALTIME':
            # Run core analyzer immediately
            res = analyze_mesh(active_obj, settings)
            if res:
                _overlay_cache["active_object_name"] = active_obj.name
                _overlay_cache["limit_exceeded"] = res["limit_exceeded"]
                _overlay_cache["vertex_count"] = res["vertex_count"]
                _overlay_cache["counts"] = res["counts"]
                _overlay_cache["coords"] = res["coords"]
                _overlay_cache["dirty"] = True
                
                # Request viewport redraw so updates render instantly
                if context.screen:
                    for area in context.screen.areas:
                        if area.type == 'VIEW_3D':
                            area.tag_redraw()
        elif settings.update_mode == 'INTERVAL':
            global _interval_update_pending
            _interval_update_pending = True

def register():
    """Registers viewport draw handlers and depsgraph observers."""
    global _draw_handler_view, _draw_handler_pixel
    
    # 1. Register operator class
    bpy.utils.register_class(MESH_OT_realtime_overlay_analyze)
    
    # 2. Register Depsgraph updates
    if depsgraph_update_handler not in bpy.app.handlers.depsgraph_update_post:
        bpy.app.handlers.depsgraph_update_post.append(depsgraph_update_handler)
        
    # 3. Register Draw Handlers
    if _draw_handler_view is None:
        _draw_handler_view = bpy.types.SpaceView3D.draw_handler_add(
            draw_viewport_callback_view, (), 'WINDOW', 'POST_VIEW'
        )
    if _draw_handler_pixel is None:
        _draw_handler_pixel = bpy.types.SpaceView3D.draw_handler_add(
            draw_viewport_callback_pixel, (), 'WINDOW', 'POST_PIXEL'
        )
        
    # 4. Register App Timer for Interval mode
    try:
        bpy.app.timers.register(interval_timer_callback, first_interval=0.1)
    except Exception:
        pass

def unregister():
    """Unregisters draw handlers and depsgraph observers, cleaning up GPU batches."""
    global _draw_handler_view, _draw_handler_pixel
    
    # 1. Unregister App Timer
    try:
        bpy.app.timers.unregister(interval_timer_callback)
    except Exception:
        pass
    
    # 2. Remove Depsgraph updates
    if depsgraph_update_handler in bpy.app.handlers.depsgraph_update_post:
        bpy.app.handlers.depsgraph_update_post.remove(depsgraph_update_handler)
        
    # 3. Remove Draw Handlers
    if _draw_handler_view is not None:
        bpy.types.SpaceView3D.draw_handler_remove(_draw_handler_view, 'WINDOW')
        _draw_handler_view = None
    if _draw_handler_pixel is not None:
        bpy.types.SpaceView3D.draw_handler_remove(_draw_handler_pixel, 'WINDOW')
        _draw_handler_pixel = None
        
    # 4. Unregister operator class
    bpy.utils.unregister_class(MESH_OT_realtime_overlay_analyze)
        
    # 5. Clean up GPU batches to prevent memory leaks
    clear_cache_data()
