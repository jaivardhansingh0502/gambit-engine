"""Lustrous sculpted Canvas vector chess piece renderer for Gambit Chess."""

SOLID_UNICODE_PIECES = {
    "K": "♚", "Q": "♛", "R": "♜", "B": "♝", "N": "♞", "P": "♟",
    "k": "♚", "q": "♛", "r": "♜", "b": "♝", "n": "♞", "p": "♟",
}


def _scale_poly(cx, cy, s, pts):
    coords = []
    for dx, dy in pts:
        coords.append(cx + dx * s)
        coords.append(cy + dy * s)
    return coords


def _piece_palette(is_white):
    if is_white:
        return {
            "fill": "#FFF8E7",
            "shade": "#DEC597",
            "highlight": "#FFFFFF",
            "outline": "#2A1F16",
            "detail": "#6A5033",
            "eye": "#2A1F16",
            "gem": "#D97706",
            "shadow": "#10141C",
        }
    return {
        "fill": "#272A34",
        "shade": "#171920",
        "highlight": "#5B657C",
        "outline": "#0D0F14",
        "detail": "#CBD5E1",
        "eye": "#E2E8F0",
        "gem": "#F59E0B",
        "shadow": "#090B10",
    }


def draw_board_piece(
    canvas,
    piece,
    x,
    y,
    square_size,
    piece_style="Vector Staunton",
    blindfold=False,
):
    """Draw a chess piece using Vector Staunton, 3D Sculpted, Modern Minimal, or Classic Unicode."""
    if blindfold or not piece or piece in (".", " "):
        return

    if piece_style == "Classic Unicode":
        _draw_unicode_piece(canvas, piece, x, y, square_size)
        return
    if piece_style == "Modern Minimal":
        _draw_minimal_piece(canvas, piece, x, y, square_size)
        return
    if piece_style == "3D Sculpted":
        _draw_3d_sculpted_piece(canvas, piece, x, y, square_size)
        return
    _draw_vector_staunton_piece(canvas, piece, x, y, square_size)


def _draw_3d_sculpted_piece(canvas, piece, x, y, square_size):
    """Render an upright 3D-extruded Staunton piece with deep cast shadow and cylindrical base."""
    is_white = piece.isupper()
    pal = _piece_palette(is_white)
    s = square_size * 0.45
    # Directional 3D ground shadow
    canvas.create_oval(
        x - s * 0.56,
        y + s * 0.46,
        x + s * 0.86,
        y + s * 0.90,
        fill=pal["shadow"],
        outline="",
    )
    # Extruded thick cylinder pedestal base on board surface
    rim_col = "#B89A6C" if is_white else "#0F1117"
    canvas.create_oval(
        x - s * 0.64,
        y + s * 0.44,
        x + s * 0.64,
        y + s * 0.82,
        fill=rim_col,
        outline=pal["outline"],
        width=max(1.4, square_size * 0.026),
    )
    # Stand the sculpted piece upright above the pedestal
    _draw_vector_staunton_piece(
        canvas,
        piece,
        x,
        y - square_size * 0.11,
        square_size * 1.04,
        with_shadow=False,
    )


def _draw_unicode_piece(canvas, piece, x, y, square_size):
    symbol = SOLID_UNICODE_PIECES.get(piece, "")
    if not symbol:
        return
    font_size = max(20, int(square_size * 0.72))
    is_white = piece.isupper()
    fill_color = "#FFF8E7" if is_white else "#1B1E26"
    outline_color = "#2A1F16" if is_white else "#CBD5E1"
    offset = max(1, int(square_size * 0.022))
    if is_white:
        for dx, dy in ((-offset, 0), (offset, 0), (0, -offset), (0, offset)):
            canvas.create_text(
                x + dx, y + dy, text=symbol, font=("Segoe UI Symbol", font_size), fill=outline_color
            )
    else:
        canvas.create_text(
            x + 1, y + 1.5, text=symbol, font=("Segoe UI Symbol", font_size), fill=outline_color
        )
    canvas.create_text(
        x, y, text=symbol, font=("Segoe UI Symbol", font_size), fill=fill_color
    )


def _draw_minimal_piece(canvas, piece, x, y, square_size):
    is_white = piece.isupper()
    pal = _piece_palette(is_white)
    r = square_size * 0.37
    w = max(2, int(square_size * 0.036))

    # Drop shadow
    canvas.create_oval(
        x - r + 1.5, y - r + 3.0, x + r + 1.5, y + r + 3.0,
        fill=pal["shadow"], outline=""
    )
    # Main medallion disc
    canvas.create_oval(
        x - r, y - r, x + r, y + r,
        fill=pal["fill"], outline=pal["outline"], width=w
    )
    # Subtle lower rim shading
    canvas.create_arc(
        x - r * 0.88, y - r * 0.88, x + r * 0.88, y + r * 0.88,
        start=205, extent=130, style= "arc",
        outline=pal["shade"] if is_white else pal["highlight"],
        width=max(2, int(square_size * 0.04))
    )
    inner_r = r * 0.74
    canvas.create_oval(
        x - inner_r, y - inner_r, x + inner_r, y + inner_r,
        fill="", outline=pal["detail"], width=max(1, int(square_size * 0.02))
    )
    # Draw crisp mini piece emblem inside medallion
    _draw_vector_staunton_piece(canvas, piece, x, y + square_size * 0.015, square_size * 0.56, with_shadow=False)


def _draw_vector_staunton_piece(canvas, piece, x, y, square_size, with_shadow=True):
    is_white = piece.isupper()
    pal = _piece_palette(is_white)
    fill = pal["fill"]
    shade = pal["shade"]
    hi = pal["highlight"]
    outline = pal["outline"]
    detail = pal["detail"]
    eye_col = pal["eye"]
    gem = pal["gem"]

    s = square_size * 0.45
    stroke = max(1.6, square_size * 0.030)
    fine = max(1.1, stroke * 0.65)
    kind = piece.lower()

    def poly(pts, fill_c=fill, out_c=outline, lw=stroke, smooth=False, steps=16):
        kw = {"fill": fill_c, "outline": out_c, "width": lw}
        if smooth:
            kw["smooth"] = True
            kw["splinesteps"] = steps
        canvas.create_polygon(_scale_poly(x, y, s, pts), **kw)

    def circle(cx_rel, cy_rel, rx_rel, ry_rel=None, fill_c=fill, out_c=outline, lw=stroke):
        ry = rx_rel if ry_rel is None else ry_rel
        canvas.create_oval(
            x + (cx_rel - rx_rel) * s,
            y + (cy_rel - ry) * s,
            x + (cx_rel + rx_rel) * s,
            y + (cy_rel + ry) * s,
            fill=fill_c,
            outline=out_c,
            width=lw,
        )

    def line(pts, col=detail, lw=fine, smooth=False):
        kw = {"fill": col, "width": lw, "capstyle": "round"}
        if smooth:
            kw["smooth"] = True
            kw["splinesteps"] = 14
        canvas.create_line(*_scale_poly(x, y, s, pts), **kw)

    def draw_plinth(half_w=0.62, neck_w=0.48):
        if with_shadow:
            canvas.create_oval(
                x - s * (half_w + 0.06),
                y + s * 0.62,
                x + s * (half_w + 0.08),
                y + s * 0.87,
                fill=pal["shadow"],
                outline="",
            )
        # Stepped pedestal base
        poly(
            [
                (-half_w, 0.74),
                (half_w, 0.74),
                (half_w - 0.05, 0.56),
                (-half_w + 0.05, 0.56),
            ],
            fill_c=fill,
        )
        # Right-half base shading
        poly(
            [
                (0.05, 0.72),
                (half_w - 0.03, 0.72),
                (half_w - 0.07, 0.58),
                (0.08, 0.58),
            ],
            fill_c=shade if is_white else pal["shade"],
            out_c="",
        )
        # Highlight rim
        line([(-half_w + 0.09, 0.60), (0.04, 0.60)], col=hi, lw=fine)
        # Re-stroke base contour cleanly
        poly(
            [
                (-half_w, 0.74),
                (half_w, 0.74),
                (half_w - 0.05, 0.56),
                (-half_w + 0.05, 0.56),
            ],
            fill_c="",
            out_c=outline,
        )
        # Upper torus molding above base
        poly(
            [
                (-neck_w - 0.04, 0.56),
                (neck_w + 0.04, 0.56),
                (neck_w, 0.44),
                (-neck_w, 0.44),
            ],
            fill_c=shade if is_white else fill,
        )
        line([(-neck_w + 0.04, 0.49), (neck_w - 0.04, 0.49)], col=detail if not is_white else hi, lw=fine)

    if kind == "p":
        draw_plinth(half_w=0.54, neck_w=0.42)
        # Curved Staunton hourglass stem
        poly(
            [
                (-0.34, 0.45), (0.34, 0.45),
                (0.22, 0.25), (0.14, 0.06), (0.16, -0.10),
                (-0.16, -0.10), (-0.14, 0.06), (-0.22, 0.25),
            ],
            fill_c=fill, smooth=True,
        )
        # Stem shading crescent
        poly(
            [
                (0.05, 0.43), (0.30, 0.43),
                (0.18, 0.22), (0.12, -0.07), (0.02, -0.07),
            ],
            fill_c=shade, out_c="", smooth=True,
        )
        poly(
            [
                (-0.34, 0.45), (0.34, 0.45),
                (0.22, 0.25), (0.14, 0.06), (0.16, -0.10),
                (-0.16, -0.10), (-0.14, 0.06), (-0.22, 0.25),
            ],
            fill_c="", out_c=outline, smooth=True,
        )
        # Rounded collar & lustrous head orb
        circle(0.0, -0.13, 0.24, 0.07, fill_c=shade if is_white else fill)
        circle(0.0, -0.40, 0.265, 0.265, fill_c=fill)
        # Specular shine dot on pawn head
        circle(-0.09, -0.49, 0.075, 0.055, fill_c=hi, out_c="")

    elif kind == "r":
        draw_plinth(half_w=0.60, neck_w=0.46)
        # Tapered tower body
        poly(
            [(-0.39, 0.45), (0.39, 0.45), (0.33, -0.26), (-0.33, -0.26)],
            fill_c=fill,
        )
        # Right flank vertical shading
        poly(
            [(0.12, 0.43), (0.36, 0.43), (0.31, -0.24), (0.12, -0.24)],
            fill_c=shade, out_c="",
        )
        poly(
            [(-0.39, 0.45), (0.39, 0.45), (0.33, -0.26), (-0.33, -0.26)],
            fill_c="", out_c=outline,
        )
        # Specular left rib & masonry band
        line([(-0.24, 0.38), (-0.20, -0.20)], col=hi, lw=fine)
        line([(-0.33, -0.06), (0.33, -0.06)], col=detail, lw=fine)
        # Parapet collar & crenelated battlements
        crown = [
            (-0.46, -0.26), (0.46, -0.26),
            (0.46, -0.68), (0.28, -0.68), (0.28, -0.49),
            (0.11, -0.49), (0.11, -0.68), (-0.11, -0.68),
            (-0.11, -0.49), (-0.28, -0.49), (-0.28, -0.68),
            (-0.46, -0.68),
        ]
        poly(crown, fill_c=fill)
        line([(-0.38, -0.31), (0.38, -0.31)], col=detail, lw=fine)

    elif kind == "b":
        draw_plinth(half_w=0.60, neck_w=0.46)
        # Sculpted bishop mitre body
        mitre = [
            (-0.35, 0.45), (0.35, 0.45),
            (0.24, 0.16), (0.33, -0.14), (0.22, -0.42), (0.0, -0.60),
            (-0.22, -0.42), (-0.33, -0.14), (-0.24, 0.16),
        ]
        poly(mitre, fill_c=fill, smooth=True)
        # Subtle right-side robe shade
        poly(
            [(0.06, 0.42), (0.31, 0.42), (0.29, -0.12), (0.14, -0.44), (0.02, -0.54), (0.04, 0.0)],
            fill_c=shade, out_c="", smooth=True,
        )
        poly(mitre, fill_c="", out_c=outline, smooth=True)
        # Collar band & mitre cleft
        circle(0.0, 0.16, 0.25, 0.065, fill_c=shade if is_white else fill)
        line([(-0.14, -0.10), (0.16, -0.38)], col=detail, lw=max(2.0, stroke * 0.95))
        line([(-0.08, -0.28), (0.08, -0.28)], col=detail, lw=fine)
        # Top finial orb + highlight
        circle(0.0, -0.68, 0.115, 0.115, fill_c=fill)
        circle(-0.035, -0.72, 0.035, 0.03, fill_c=hi, out_c="")

    elif kind == "n":
        draw_plinth(half_w=0.62, neck_w=0.48)
        # Sculpted Staunton horse silhouette (curved crest, ear, tapered muzzle, chin)
        horse = [
            (-0.34, 0.45), (0.44, 0.45),
            (0.45, 0.10), (0.38, -0.28), (0.24, -0.56),
            (0.14, -0.74), (0.02, -0.56),
            (-0.12, -0.70), (-0.16, -0.50),
            (-0.42, -0.32), (-0.58, -0.14), (-0.50, -0.02),
            (-0.28, -0.06), (-0.16, -0.10), (-0.02, 0.02),
            (-0.26, 0.22),
        ]
        poly(horse, fill_c=fill, smooth=True)
        # Layered mane ridge shading along back neck
        poly(
            [
                (0.20, 0.42), (0.41, 0.42), (0.42, 0.08),
                (0.35, -0.26), (0.22, -0.52), (0.12, -0.44), (0.22, -0.10),
            ],
            fill_c=shade, out_c="", smooth=True,
        )
        poly(horse, fill_c="", out_c=outline, smooth=True)
        # Expressive eye, nostril gleam & curved bridle highlight
        circle(-0.22, -0.33, 0.065, 0.055, fill_c=eye_col, out_c="")
        circle(-0.23, -0.34, 0.02, 0.02, fill_c=hi, out_c="")
        circle(-0.47, -0.12, 0.032, 0.032, fill_c=detail, out_c="")
        line([(0.08, -0.48), (0.26, -0.18), (0.28, 0.24)], col=hi, lw=fine, smooth=True)

    elif kind == "q":
        draw_plinth(half_w=0.64, neck_w=0.50)
        # Regal gown & 5-spire coronet
        coronet = [
            (-0.42, 0.45), (0.42, 0.45),
            (0.65, -0.34), (0.31, -0.02),
            (0.35, -0.50), (0.11, -0.04),
            (0.0, -0.57), (-0.11, -0.04),
            (-0.35, -0.50), (-0.31, -0.02),
            (-0.65, -0.34),
        ]
        poly(coronet, fill_c=fill)
        # Inner gown fold shading
        poly(
            [(0.06, 0.42), (0.39, 0.42), (0.58, -0.26), (0.28, 0.02), (0.04, 0.08)],
            fill_c=shade, out_c="",
        )
        poly(coronet, fill_c="", out_c=outline)
        # Diadem jewel collar + pearl orbs perched on crown spires
        line([(-0.40, 0.30), (0.40, 0.30)], col=detail, lw=fine)
        circle(0.0, 0.22, 0.065, 0.055, fill_c=gem, out_c=outline, lw=fine * 0.8)
        for px, py in ((-0.65, -0.38), (-0.35, -0.54), (0.0, -0.61), (0.35, -0.54), (0.65, -0.38)):
            circle(px, py, 0.088, 0.088, fill_c=fill)
            circle(px - 0.025, py - 0.025, 0.028, 0.025, fill_c=hi, out_c="")

    elif kind == "k":
        draw_plinth(half_w=0.64, neck_w=0.50)
        # Royal Maltese/Latin cross finial behind crown lobes
        poly([(-0.075, -0.24), (0.075, -0.24), (0.075, -0.76), (-0.075, -0.76)], fill_c=fill)
        poly([(-0.24, -0.47), (0.24, -0.47), (0.24, -0.60), (-0.24, -0.60)], fill_c=fill)
        circle(0.0, -0.535, 0.04, 0.04, fill_c=gem, out_c="")

        # Twin sculpted royal lobes
        crown = [
            (-0.41, 0.45), (0.41, 0.45),
            (0.61, -0.14), (0.38, -0.38), (0.10, -0.18),
            (0.0, -0.30), (-0.10, -0.18), (-0.38, -0.38), (-0.61, -0.14),
        ]
        poly(crown, fill_c=fill, smooth=True)
        # Shading fold on right crown lobe
        poly(
            [(0.06, 0.42), (0.38, 0.42), (0.56, -0.14), (0.35, -0.32), (0.08, -0.14)],
            fill_c=shade, out_c="", smooth=True,
        )
        poly(crown, fill_c="", out_c=outline, smooth=True)
        # Center crown rib & jewel belt
        line([(0.0, 0.40), (0.0, -0.26)], col=detail, lw=fine)
        line([(-0.39, 0.30), (0.39, 0.30)], col=detail, lw=fine)
        circle(-0.28, -0.12, 0.055, 0.04, fill_c=hi, out_c="")
