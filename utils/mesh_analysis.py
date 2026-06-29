import bpy
import bmesh
import mathutils
import math
from mathutils.geometry import tessellate_polygon

def analyze_mesh(obj, settings):
    """
    Analyzes a mesh object for topological and geometric issues.
    
    Args:
        obj (bpy.types.Object): The mesh object to analyze.
        settings (bpy.types.PropertyGroup): Settings control block containing options & limits.
        
    Returns:
        dict: A dictionary containing details of issues found.
    """
    if not obj or obj.type != 'MESH':
        return None
        
    mesh = obj.data
    vertex_count = len(mesh.vertices)
    
    # Check vertex limit safety guard
    if vertex_count > settings.max_vertices:
        return {
            "limit_exceeded": True,
            "vertex_count": vertex_count,
            "counts": {},
            "coords": {}
        }
        
    # Check if we are in Edit Mode
    is_edit_mode = (obj.mode == 'EDIT')
    
    if is_edit_mode:
        bm = bmesh.from_edit_mesh(mesh)
    else:
        bm = bmesh.new()
        bm.from_mesh(mesh)
        
    bm.normal_update()
    
    bm.verts.ensure_lookup_table()
    bm.edges.ensure_lookup_table()
    bm.faces.ensure_lookup_table()
    
    matrix_world = obj.matrix_world
    
    # Drawing coordinate lists (world-space)
    wire_edges = []
    boundary_edges = []
    multishared_edges = []
    non_manifold_verts = []
    flipped_faces = []
    non_contiguous_faces = []
    ngon_faces = []
    ngon_verts = []
    tri_faces = []
    degenerate_edges = []
    degenerate_faces = []
    poles_3 = []
    poles_5 = []
    poles_6 = []
    interior_faces = []
    overhang_faces = []
    
    # Initialize count dictionary
    counts = {
        "wire_edges": 0,
        "boundary_edges": 0,
        "multishared_edges": 0,
        "non_contiguous_edges": 0,
        "non_manifold_verts": 0,
        "flipped_faces": 0,
        "ngon_faces": 0,
        "tri_faces": 0,
        "degenerate_edges": 0,
        "degenerate_faces": 0,
        "poles_3": 0,
        "poles_5": 0,
        "poles_6": 0,
        "interior_faces": 0,
        "overhang_faces": 0
    }
    
    check_flipped = settings.check_flipped_normals
    check_non_contiguous = settings.check_non_contiguous_edges
    
    flipped_face_set = set()
    non_contiguous_face_set = set()
    
    # A. Pre-compute Local Flipped Normals (Winding propagation component analysis)
    if check_non_contiguous and len(bm.faces) > 0:
        visited = set()
        for face in bm.faces:
            if face in visited:
                continue
                
            component_faces = []
            queue = [face]
            visited.add(face)
            
            face_winding_sign = {face: 1}
            
            while queue:
                f = queue.pop(0)
                component_faces.append(f)
                f_sign = face_winding_sign[f]
                
                for edge in f.edges:
                    if len(edge.link_faces) == 2:
                        f1, f2 = edge.link_faces
                        neighbor = f2 if f1 == f else f1
                        
                        if neighbor not in visited:
                            visited.add(neighbor)
                            
                            # Check relative winding direction
                            loop1 = None
                            loop2 = None
                            for loop in edge.link_loops:
                                if loop.face == f:
                                    loop1 = loop
                                elif loop.face == neighbor:
                                    loop2 = loop
                                    
                            is_consistent = (loop1 and loop2 and loop1.vert != loop2.vert)
                            if is_consistent:
                                face_winding_sign[neighbor] = f_sign
                            else:
                                face_winding_sign[neighbor] = -f_sign
                            queue.append(neighbor)
                            
            sign_1_faces = [f for f in component_faces if face_winding_sign[f] == 1]
            sign_minus_1_faces = [f for f in component_faces if face_winding_sign[f] == -1]
            
            if len(sign_minus_1_faces) <= len(sign_1_faces):
                non_contiguous_face_set.update(sign_minus_1_faces)
            else:
                non_contiguous_face_set.update(sign_1_faces)
                
        counts["non_contiguous_edges"] = len(non_contiguous_face_set)

    # B. Pre-compute Global Inside-Out Shells
    if check_flipped and len(bm.faces) > 0:
        # Partition faces into connected shells to check volume direction of closed shells
        visited = set()
        for face in bm.faces:
            if face in visited:
                continue
            
            shell = []
            queue = [face]
            visited.add(face)
            is_shell_closed = True
            
            while queue:
                f = queue.pop(0)
                shell.append(f)
                for edge in f.edges:
                    l_count = len(edge.link_faces)
                    if l_count != 2:
                        is_shell_closed = False
                    for n_face in edge.link_faces:
                        if n_face not in visited:
                            visited.add(n_face)
                            queue.append(n_face)
            
            # Analyze closed shells for flipped normal volumes
            if is_shell_closed and len(shell) > 0:
                volume = 0.0
                for f in shell:
                    f_coords = [v.co for v in f.verts]
                    try:
                        tris = tessellate_polygon((f_coords,))
                        for tri in tris:
                            v1, v2, v3 = f_coords[tri[0]], f_coords[tri[1]], f_coords[tri[2]]
                            volume += (v1.dot(v2.cross(v3))) / 6.0
                    except Exception:
                        pass
                
                world_det = matrix_world.determinant()
                if volume * world_det < 0.0:
                    for f in shell:
                        flipped_face_set.add(f)
                        counts["flipped_faces"] += 1

    # C. Pre-compute Vertex-Based Offsets for Point highlights
    # This guarantees that point highlights match edge endpoints and never clip into faces
    vertex_offsets = {}
    for v in bm.verts:
        if len(v.link_faces) == 0:
            vertex_offsets[v] = matrix_world @ v.co
            continue
            
        avg_normal = mathutils.Vector((0.0, 0.0, 0.0))
        for face in v.link_faces:
            is_f_flipped = (face in flipped_face_set) or (face in non_contiguous_face_set)
            f_norm = -face.normal if is_f_flipped else face.normal
            avg_normal += f_norm
            
        if avg_normal.length > 0.0001:
            v_normal_aligned = avg_normal.normalized()
        elif v.normal.length > 0.0001:
            v_normal_aligned = v.normal.normalized()
        else:
            v_normal_aligned = mathutils.Vector((0.0, 0.0, 0.0))
            
        if v_normal_aligned.length > 0.0001:
            w_normal = (matrix_world.to_3x3() @ v_normal_aligned).normalized()
        else:
            w_normal = mathutils.Vector((0.0, 0.0, 0.0))
            
        min_dot = 1.0
        if w_normal.length > 0.0001:
            dots = []
            for face in v.link_faces:
                is_f_flipped = (face in flipped_face_set) or (face in non_contiguous_face_set)
                f_norm = -face.normal if is_f_flipped else face.normal
                if f_norm.length > 0.0001:
                    dots.append(v_normal_aligned.dot(f_norm.normalized()))
            if dots:
                min_dot = max(0.1, min(dots))
                
        offset_dir = w_normal * (0.0025 / min_dot)
        vertex_offsets[v] = (matrix_world @ v.co) + offset_dir

    def get_edge_coords(edge, offset_amount=0.0025):
        if len(edge.link_faces) == 0:
            # Wire edge: fallback to vertex offsets to match connected vertices
            return vertex_offsets[edge.verts[0]], vertex_offsets[edge.verts[1]]
            
        avg_normal = mathutils.Vector((0.0, 0.0, 0.0))
        for face in edge.link_faces:
            is_f_flipped = (face in flipped_face_set) or (face in non_contiguous_face_set)
            f_norm = -face.normal if is_f_flipped else face.normal
            avg_normal += f_norm
            
        if avg_normal.length > 0.0001:
            edge_normal_aligned = avg_normal.normalized()
        else:
            # Fallback to vertex normal of first vertex
            return vertex_offsets[edge.verts[0]], vertex_offsets[edge.verts[1]]
            
        w_normal = (matrix_world.to_3x3() @ edge_normal_aligned).normalized()
        
        min_dot = 1.0
        dots = []
        for face in edge.link_faces:
            is_f_flipped = (face in flipped_face_set) or (face in non_contiguous_face_set)
            f_norm = -face.normal if is_f_flipped else face.normal
            if f_norm.length > 0.0001:
                dots.append(edge_normal_aligned.dot(f_norm.normalized()))
        if dots:
            min_dot = max(0.1, min(dots))
            
        offset_dir = w_normal * (offset_amount / min_dot)
        
        co1 = (matrix_world @ edge.verts[0].co) + offset_dir
        co2 = (matrix_world @ edge.verts[1].co) + offset_dir
        return co1, co2

    # 1. Vertex Checks (Non-manifold vertices & Poles)
    check_poles = settings.check_poles
    if settings.check_non_manifold_verts or check_poles:
        for v in bm.verts:
            if settings.check_non_manifold_verts and not v.is_manifold:
                # Use our pre-computed vertex offsets for point highlights to match edge endpoints perfectly
                non_manifold_verts.append(vertex_offsets[v])
            if check_poles:
                valence = len(v.link_edges)
                if valence == 3:
                    poles_3.append(vertex_offsets[v])
                elif valence == 5:
                    poles_5.append(vertex_offsets[v])
                elif valence >= 6:
                    poles_6.append(vertex_offsets[v])
        counts["non_manifold_verts"] = len(non_manifold_verts)
        counts["poles_3"] = len(poles_3)
        counts["poles_5"] = len(poles_5)
        counts["poles_6"] = len(poles_6)

    # 2. Edge Checks
    check_boundary = settings.check_boundary_edges
    check_wire = settings.check_wire_edges
    check_multishared = settings.check_multishared_edges
    check_degenerate = settings.check_degenerate
    
    for edge in bm.edges:
        link_faces_count = len(edge.link_faces)
        
        # Check degenerate (near-zero length)
        if check_degenerate and edge.calc_length() < 0.0001:
            co1, co2 = get_edge_coords(edge)
            degenerate_edges.extend([co1, co2])
            counts["degenerate_edges"] += 1
            
        if link_faces_count == 0:
            if check_wire:
                co1, co2 = get_edge_coords(edge)
                wire_edges.extend([co1, co2])
                counts["wire_edges"] += 1
        elif link_faces_count == 1:
            if check_boundary:
                co1, co2 = get_edge_coords(edge)
                boundary_edges.extend([co1, co2])
                counts["boundary_edges"] += 1
        elif link_faces_count > 2:
            if check_multishared:
                co1, co2 = get_edge_coords(edge)
                multishared_edges.extend([co1, co2])
                counts["multishared_edges"] += 1

    # 3. Face Checks
    check_ngons = settings.check_ngons
    check_tris = settings.check_tris
    check_interior = settings.check_interior_faces
    check_overhangs = settings.check_overhangs
    
    for face in bm.faces:
        is_flipped = (face in flipped_face_set)
        is_non_contiguous = (face in non_contiguous_face_set)
        vert_count = len(face.verts)
        is_ngon = (vert_count > 4)
        is_tri = (vert_count == 3)
        
        is_degenerate_face = False
        if check_degenerate and face.calc_area() < 0.0001:
            is_degenerate_face = True
            counts["degenerate_faces"] += 1
            
        is_interior_face = False
        if check_interior and vert_count > 0:
            is_interior_face = all(len(edge.link_faces) >= 3 for edge in face.edges)
            if is_interior_face:
                counts["interior_faces"] += 1
                
        is_overhang_face = False
        if check_overhangs:
            face_normal = face.normal
            if face_normal.length > 0.0001:
                world_normal = (matrix_world.to_3x3() @ face_normal).normalized()
                # Overhangs only occur on downward-facing surfaces
                if world_normal.z < -0.0001:
                    down_vec = mathutils.Vector((0.0, 0.0, -1.0))
                    try:
                        angle_rad = world_normal.angle(down_vec)
                        # Overhang angle is 90 - angle(normal, down_vector).
                        # Face is an overhang if: 90 - angle_deg >= settings.overhang_angle
                        # which is: angle_rad <= radians(90.0 - settings.overhang_angle)
                        threshold_rad = math.radians(90.0 - settings.overhang_angle)
                        if angle_rad <= threshold_rad:
                            is_overhang_face = True
                            counts["overhang_faces"] += 1
                    except Exception:
                        pass
            
        draw_flipped = check_flipped and is_flipped
        draw_non_contiguous = check_non_contiguous and is_non_contiguous
        draw_ngon = check_ngons and is_ngon
        draw_tri = check_tris and is_tri
        draw_degenerate = check_degenerate and is_degenerate_face
        draw_interior = check_interior and is_interior_face
        draw_overhang = check_overhangs and is_overhang_face
        
        if (draw_flipped or draw_non_contiguous or draw_ngon or draw_tri or 
            draw_degenerate or draw_interior or draw_overhang):
            
            face_normal = face.normal
            if face_normal.length > 0.0001:
                world_normal = (matrix_world.to_3x3() @ face_normal).normalized()
            else:
                world_normal = mathutils.Vector((0.0, 0.0, 0.0))
                
            # If the face normal itself is pointing inward (flipped), reverse offset direction to push overlay outwards
            is_flipped_face = is_flipped or is_non_contiguous
            offset_dir = -world_normal if is_flipped_face else world_normal
            
            local_coords = [v.co for v in face.verts]
            try:
                tris = tessellate_polygon((local_coords,))
                for tri in tris:
                    # Offset slightly along world normal to prevent z-fighting (1.5mm offset)
                    pt1 = (matrix_world @ local_coords[tri[0]]) + offset_dir * 0.0015
                    pt2 = (matrix_world @ local_coords[tri[1]]) + offset_dir * 0.0015
                    pt3 = (matrix_world @ local_coords[tri[2]]) + offset_dir * 0.0015
                    
                    if draw_flipped:
                        flipped_faces.extend([pt1, pt2, pt3])
                    if draw_non_contiguous:
                        non_contiguous_faces.extend([pt1, pt2, pt3])
                    if draw_ngon:
                        ngon_faces.extend([pt1, pt2, pt3])
                    if draw_tri:
                        tri_faces.extend([pt1, pt2, pt3])
                    if draw_degenerate:
                        degenerate_faces.extend([pt1, pt2, pt3])
                    if draw_interior:
                        interior_faces.extend([pt1, pt2, pt3])
                    if draw_overhang:
                        overhang_faces.extend([pt1, pt2, pt3])
                
                # Highlight N-gon vertices slightly above the face overlay (2.5mm offset)
                if draw_ngon:
                    for vert in face.verts:
                        v_co = vertex_offsets[vert]
                        ngon_verts.append(v_co)
            except Exception:
                pass
                
        if is_ngon:
            counts["ngon_faces"] += 1
        if is_tri:
            counts["tri_faces"] += 1
            
    if not is_edit_mode:
        bm.free()
        
    return {
        "limit_exceeded": False,
        "vertex_count": vertex_count,
        "counts": counts,
        "coords": {
            "wire_edges": wire_edges,
            "boundary_edges": boundary_edges,
            "multishared_edges": multishared_edges,
            "non_manifold_verts": non_manifold_verts,
            "flipped_faces": flipped_faces,
            "non_contiguous_faces": non_contiguous_faces,
            "ngon_faces": ngon_faces,
            "ngon_verts": ngon_verts,
            "tri_faces": tri_faces,
            "degenerate_edges": degenerate_edges,
            "degenerate_faces": degenerate_faces,
            "poles_3": poles_3,
            "poles_5": poles_5,
            "poles_6": poles_6,
            "interior_faces": interior_faces,
            "overhang_faces": overhang_faces
        }
    }
