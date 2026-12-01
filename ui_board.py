"""Resolution-independent Canvas vector piece renderer for Gambit Chess."""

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


def draw_board_piece(
    canvas,
    piece,
    x,
    y,
    square_size,
    piece_style="Vector Staunton",
    blindfold=False,
):
    """Draw a chess piece using Vector Staunton, Modern Minimal, or Classic Unicode."""
    if blindfold or not piece or piece in (".", " "):
        return

    if piece_style == "Classic Unicode":
        _draw_unicode_piece(canvas, piece, x, y, square_size)
        return
    if piece_style == "Modern Minimal":
        _draw_minimal_piece(canvas, piece, x, y, square_size)
        return
    _draw_vector_staunton_piece(canvas, piece, x, y, square_size)


def _draw_unicode_piece(canvas, piece, x, y, square_size):
    symbol = SOLID_UNICODE_PIECES.get(piece, "")
    if not symbol:
        return
    font_size = max(20, int(square_size * 0.70))
    is_white = piece.isupper()
    fill_color = "#FFFFFF" if is_white else "#18181B"
    outline_color = "#1E293B" if is_white else "#D1D5DB"
    offset = max(1, int(square_size * 0.02))
    if is_white:
        for dx, dy in ((-offset, 0), (offset, 0), (0, -offset), (0, offset)):
            canvas.create_text(
                x + dx, y + dy, text=symbol, font=("Segoe UI Symbol", font_size), fill=outline_color
            )
    else:
        canvas.create_text(
            x + 1, y + 1, text=symbol, font=("Segoe UI Symbol", font_size), fill=outline_color
        )
    canvas.create_text(
        x, y, text=symbol, font=("Segoe UI Symbol", font_size), fill=fill_color
    )


def _draw_minimal_piece(canvas, piece, x, y, square_size):
    is_white = piece.isupper()
    fill = "#F8FAFC" if is_white else "#1E293B"
    outline = "#0F172A" if is_white else "#E2E8F0"
    accent = "#1E293B" if is_white else "#F8FAFC"
    r = square_size * 0.36
    w = max(2, int(square_size * 0.035))

    # Drop shadow
    canvas.create_oval(
        x - r + 1.5, y - r + 2.5, x + r + 1.5, y + r + 2.5,
        fill="#090D16", outline=""
    )
    # Token disc
    canvas.create_oval(
        x - r, y - r, x + r, y + r,
        fill=fill, outline=outline, width=w
    )
    inner_r = r * 0.72
    canvas.create_oval(
        x - inner_r, y - inner_r, x + inner_r, y + inner_r,
        fill="", outline=accent, width=max(1, int(square_size * 0.018))
    )
    font_sz = max(11, int(square_size * 0.30))
    canvas.create_text(
        x, y, text=piece.upper(), font=("Segoe UI", font_sz, "bold"), fill=accent
    )


def _draw_vector_staunton_piece(canvas, piece, x, y, square_size):
    is_white = piece.isupper()
    fill = "#F8FAFC" if is_white else "#1F242D"
    outline = "#111827" if is_white else "#0B0E14"
    detail = "#334155" if is_white else "#CBD5E1"
    s = square_size * 0.44
    stroke = max(1.5, square_size * 0.028)
    kind = piece.lower()

    def poly(pts, fill_c=fill, out_c=outline, lw=stroke, dx=0.0, dy=0.0):
        canvas.create_polygon(
            _scale_poly(x + dx, y + dy, s, pts),
            fill=fill_c,
            outline=out_c,
            width=lw,
            smooth=False,
        )

    def circle(cx_rel, cy_rel, rr, fill_c=fill, out_c=outline, lw=stroke):
        rx = rr * s
        canvas.create_oval(
            x + cx_rel * s - rx,
            y + cy_rel * s - rx,
            x + cx_rel * s + rx,
            y + cy_rel * s + rx,
            fill=fill_c,
            outline=out_c,
            width=lw,
        )

    # Subtle base shadow
    canvas.create_oval(
        x - s * 0.66, y + s * 0.56, x + s * 0.66, y + s * 0.84,
        fill="#0A0D12", outline=""
    )

    if kind == "p":
        base = [(-0.56, 0.72), (0.56, 0.72), (0.48, 0.52), (-0.48, 0.52)]
        body = [(-0.34, 0.52), (0.34, 0.52), (0.16, -0.08), (-0.16, -0.08)]
        collar = [(-0.24, -0.08), (0.24, -0.08), (0.20, -0.18), (-0.20, -0.18)]
        poly(body)
        poly(base)
        poly(collar)
        circle(0.0, -0.38, 0.25)

    elif kind == "r":
        base = [(-0.62, 0.72), (0.62, 0.72), (0.50, 0.50), (-0.50, 0.50)]
        tower = [(-0.40, 0.50), (0.40, 0.50), (0.34, -0.34), (-0.34, -0.34)]
        crown = [
            (-0.48, -0.34), (0.48, -0.34), (0.48, -0.68),
            (0.28, -0.68), (0.28, -0.50), (0.10, -0.50), (0.10, -0.68),
            (-0.10, -0.68), (-0.10, -0.50), (-0.28, -0.50), (-0.28, -0.68),
            (-0.48, -0.68),
        ]
        poly(tower)
        poly(crown)
        poly(base)
        canvas.create_line(
            x - s * 0.34, y - s * 0.34, x + s * 0.34, y - s * 0.34,
            fill=detail, width=max(1, int(stroke * 0.7))
        )

    elif kind == "b":
        base = [(-0.62, 0.72), (0.62, 0.72), (0.50, 0.50), (-0.50, 0.50)]
        mitre = [
            (-0.38, 0.50), (0.38, 0.50), (0.28, 0.08),
            (0.32, -0.24), (0.0, -0.60), (-0.32, -0.24), (-0.28, 0.08),
        ]
        poly(mitre)
        poly(base)
        circle(0.0, -0.69, 0.11)
        # Diagonal mitre cut & collar band
        canvas.create_line(
            x - s * 0.14, y - s * 0.10, x + s * 0.16, y - s * 0.36,
            fill=detail, width=max(1.5, stroke * 0.9)
        )
        canvas.create_line(
            x - s * 0.28, y + s * 0.22, x + s * 0.28, y + s * 0.22,
            fill=detail, width=max(1, stroke * 0.7)
        )

    elif kind == "n":
        base = [(-0.62, 0.72), (0.62, 0.72), (0.50, 0.50), (-0.50, 0.50)]
        horse = [
            (-0.36, 0.50), (0.46, 0.50), (0.46, 0.10),
            (0.38, -0.34), (0.16, -0.66), (0.02, -0.52),
            (-0.18, -0.64), (-0.22, -0.44), (-0.56, -0.18),
            (-0.48, 0.00), (-0.16, -0.08), (0.00, 0.04),
            (-0.28, 0.24),
        ]
        poly(horse)
        poly(base)
        circle(-0.18, -0.33, 0.055, fill_c=detail, out_c=detail, lw=1)

    elif kind == "q":
        base = [(-0.64, 0.72), (0.64, 0.72), (0.52, 0.50), (-0.52, 0.50)]
        coronet = [
            (-0.46, 0.50), (0.46, 0.50), (0.66, -0.34),
            (0.30, 0.02), (0.34, -0.50), (0.10, -0.02),
            (0.0, -0.56), (-0.10, -0.02), (-0.34, -0.50),
            (-0.30, 0.02), (-0.66, -0.34),
        ]
        poly(coronet)
        poly(base)
        for px, py in ((-0.66, -0.38), (-0.34, -0.54), (0.0, -0.60), (0.34, -0.54), (0.66, -0.38)):
            circle(px, py, 0.085)
        canvas.create_line(
            x - s * 0.42, y + s * 0.34, x + s * 0.42, y + s * 0.34,
            fill=detail, width=max(1, stroke * 0.75)
        )

    elif kind == "k":
        base = [(-0.64, 0.72), (0.64, 0.72), (0.52, 0.50), (-0.52, 0.50)]
        crown = [
            (-0.44, 0.50), (0.44, 0.50), (0.60, -0.18),
            (0.34, -0.38), (0.08, -0.18), (0.08, -0.32),
            (-0.08, -0.32), (-0.08, -0.18), (-0.34, -0.38),
            (-0.60, -0.18),
        ]
        # Cross finial
        cross_v = [(-0.07, -0.26), (0.07, -0.26), (0.07, -0.74), (-0.07, -0.74)]
        cross_h = [(-0.22, -0.48), (0.22, -0.48), (0.22, -0.60), (-0.22, -0.60)]
        poly(cross_v)
        poly(cross_h)
        poly(crown)
        poly(base)
        canvas.create_line(
            x - s * 0.40, y + s * 0.32, x + s * 0.40, y + s * 0.32,
            fill=detail, width=max(1, stroke * 0.75)
        )
