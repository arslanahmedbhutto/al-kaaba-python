import tkinter as tk
import math
import random

import utils.transport
import utils.session
WIDTH, HEIGHT = 920, 800
BG_COLOR = "#04060c"


def lerp(a, b, t):
    return a + (b - a) * t


def clamp(v, lo=0.0, hi=1.0):
    return max(lo, min(hi, v))


def lerp_color(c1, c2, t):
    t = clamp(t)
    r1, g1, b1 = int(c1[1:3], 16), int(c1[3:5], 16), int(c1[5:7], 16)
    r2, g2, b2 = int(c2[1:3], 16), int(c2[3:5], 16), int(c2[5:7], 16)
    r = int(lerp(r1, r2, t))
    g = int(lerp(g1, g2, t))
    b = int(lerp(b1, b2, t))
    return f"#{r:02x}{g:02x}{b:02x}"


class KaabaVisualApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Al-Kaaba · Makkah")
        self.canvas = tk.Canvas(
            root, width=WIDTH, height=HEIGHT, bg=BG_COLOR, highlightthickness=0
        )
        self.canvas.pack()

        # Real-world approximate proportions of the Kaaba (meters)
        self.half_x = 5.8   # North-East wall (Door wall) = 11.6m
        self.half_z = 5.1   # North-West wall (Hijr Ismail wall) = 10.2m
        self.kaaba_h = 13.1

        # Camera parameters (heroic 3/4 view facing Rukn al-Iraqi)
        self.default_yaw = math.radians(-36.0)
        self.yaw = self.default_yaw
        self.pitch = math.radians(13.5)
        self.cam_dist = 38.0
        self.fov = 930.0
        self.target = (0.35, 5.4, 0.0)

        # Animation & interaction state
        self.frame = 0
        self.paused = False
        self.drag_x = None
        self.drag_y = None

        self.canvas.bind("<ButtonPress-1>", self.on_press)
        self.canvas.bind("<B1-Motion>", self.on_drag)
        self.canvas.bind("<ButtonRelease-1>", self.on_release)
        self.root.bind("<r>", self.replay)
        self.root.bind("<R>", self.replay)
        self.root.bind("<space>", self.toggle_pause)

        random.seed(101)

        # Ambient starlight in the Makkah night sky
        self.stars = [
            {
                "x": random.uniform(20, WIDTH - 20),
                "y": random.uniform(18, 370),
                "r": random.uniform(0.7, 1.9),
                "phase": random.uniform(0, math.tau),
                "speed": random.uniform(0.025, 0.065),
                "gold": random.random() < 0.32,
            }
            for _ in range(95)
        ]

        # Pilgrims performing counter-clockwise Tawaf on the Mataf
        self.pilgrims = []
        ring_specs = [
            (9.6, 20, 0.0042),
            (11.3, 26, 0.0038),
            (13.2, 32, 0.0034),
            (15.3, 38, 0.0030),
            (17.6, 44, 0.0026),
            (20.0, 46, 0.0022),
        ]
        for radius, count, speed in ring_specs:
            for i in range(count):
                base_a = (i / count) * math.tau + random.uniform(-0.08, 0.08)
                self.pilgrims.append(
                    {
                        "r": radius + random.uniform(-0.35, 0.35),
                        "angle": base_a,
                        "speed": speed * random.uniform(0.92, 1.08),
                        "ihram": random.random() < 0.84,
                        "phase": random.uniform(0, math.tau),
                    }
                )

        self.animate()

    # ------------------------------------------------------------------
    # Interaction handlers
    # ------------------------------------------------------------------
    def on_press(self, event):
        self.drag_x = event.x
        self.drag_y = event.y

    def on_drag(self, event):
        if self.drag_x is None:
            return
        dx = event.x - self.drag_x
        dy = event.y - self.drag_y
        self.drag_x = event.x
        self.drag_y = event.y
        self.yaw = clamp(
            self.yaw + dx * 0.0055,
            self.default_yaw - math.radians(32),
            self.default_yaw + math.radians(28),
        )
        self.pitch = clamp(
            self.pitch + dy * 0.0035,
            math.radians(5.0),
            math.radians(24.0),
        )

    def on_release(self, _event):
        self.drag_x = None
        self.drag_y = None

    def replay(self, _event=None):
        self.frame = 0
        self.yaw = self.default_yaw
        self.pitch = math.radians(13.5)

    def toggle_pause(self, _event=None):
        self.paused = not self.paused

    # ------------------------------------------------------------------
    # 3D Projection & Geometry Utilities
    # ------------------------------------------------------------------
    def to_camera(self, wx, wy, wz):
        cy, sy = math.cos(self.yaw), math.sin(self.yaw)
        rx = wx * cy - wz * sy
        rz = wx * sy + wz * cy
        ry = wy

        dx = rx - self.target[0]
        dy = ry - self.target[1]
        dz = rz - self.target[2]

        cp, sp = math.cos(self.pitch), math.sin(self.pitch)
        cam_x = dx
        cam_y = dy * cp + dz * sp
        cam_z = -dy * sp + dz * cp + self.cam_dist
        return cam_x, cam_y, cam_z

    def project(self, wx, wy, wz):
        cx, cy, cz = self.to_camera(wx, wy, wz)
        if cz < 1.0:
            cz = 1.0
        sx = WIDTH * 0.5 + (cx * self.fov) / cz
        sy = HEIGHT * 0.52 - (cy * self.fov) / cz
        return sx, sy, cz

    def project_pts(self, pts_3d):
        screen = []
        depths = []
        for x, y, z in pts_3d:
            sx, sy, cz = self.project(x, y, z)
            screen.extend((sx, sy))
            depths.append(cz)
        return screen, sum(depths) / len(depths)

    def draw_poly3d(self, pts_3d, fill="", outline="", width=1.0, smooth=False):
        flat, _ = self.project_pts(pts_3d)
        self.canvas.create_polygon(
            flat, fill=fill, outline=outline, width=width, smooth=smooth
        )

    def draw_line3d(self, p1, p2, fill="#ffffff", width=1.0):
        x1, y1, _ = self.project(*p1)
        x2, y2, _ = self.project(*p2)
        self.canvas.create_line(x1, y1, x2, y2, fill=fill, width=width)

    def is_behind_kaaba(self, px, pz):
        """Return True if ground point (px, 0, pz) is occluded by Kaaba footprint."""
        # Camera position in local Kaaba coordinates
        cp, sp = math.cos(self.pitch), math.sin(self.pitch)
        # In camera space camera is at (0, 0, -cam_dist) relative to rotated target
        # Back-transform camera origin (0, 0, 0) in camera space -> rotated world
        # cam_x=0, cam_y=0, cam_z=0 corresponds to dz_cam = -cam_dist
        dx_r = 0.0
        dy_r = -(-self.cam_dist) * sp  # = cam_dist * sp
        dz_r = (-self.cam_dist) * cp
        rx_cam = dx_r + self.target[0]
        rz_cam = dz_r + self.target[2]

        cy, sy = math.cos(-self.yaw), math.sin(-self.yaw)
        cx = rx_cam * cy - rz_cam * sy
        cz = rx_cam * sy + rz_cam * cy

        # 2D slab intersection from (cx, cz) to (px, pz) against [-hx, hx] x [-hz, hz]
        dx = px - cx
        dz = pz - cz
        tmin, tmax = 0.0, 1.0
        for origin, d, bmin, bmax in (
            (cx, dx, -self.half_x, self.half_x),
            (cz, dz, -self.half_z, self.half_z),
        ):
            if abs(d) < 1e-8:
                if origin < bmin or origin > bmax:
                    return False
            else:
                t1 = (bmin - origin) / d
                t2 = (bmax - origin) / d
                if t1 > t2:
                    t1, t2 = t2, t1
                tmin = max(tmin, t1)
                tmax = min(tmax, t2)
                if tmin > tmax:
                    return False
        return tmin < 0.99 and tmax > 0.0

    # ------------------------------------------------------------------
    # Sky & Atmospheric Backdrop
    # ------------------------------------------------------------------
    def draw_sky(self, sky_p, glow_p):
        bands = 16
        horizon_y = 435
        for i in range(bands):
            t0 = i / bands
            t1 = (i + 1) / bands
            y0 = t0 * horizon_y
            y1 = t1 * horizon_y
            # Subtle warm amber Haram floodlight glow rising near the horizon
            amber_mix = (t0 ** 2.4) * 0.72 * glow_p
            base = lerp_color("#03050b", "#0b1120", t0 * sky_p)
            col = lerp_color(base, "#2c1e0f", amber_mix)
            self.canvas.create_rectangle(0, y0, WIDTH, y1 + 1, fill=col, outline="")

        for s in self.stars:
            twinkle = 0.35 + 0.65 * (
                0.5 + 0.5 * math.sin(self.frame * s["speed"] + s["phase"])
            )
            fade = clamp(1.0 - (s["y"] / 390.0) * 0.65)
            target_c = "#fde68a" if s["gold"] else "#e2e8f0"
            col = lerp_color(BG_COLOR, target_c, sky_p * twinkle * fade)
            r = s["r"]
            self.canvas.create_oval(
                s["x"] - r, s["y"] - r, s["x"] + r, s["y"] + r, fill=col, outline=""
            )

    # ------------------------------------------------------------------
    # Masjid al-Haram Minarets (Authentic 3-Balcony Ottoman/Saudi Design)
    # ------------------------------------------------------------------
    def draw_minaret(self, wx, wz, scale_mul, wire_p, fill_p, depth_dim=1.0):
        if wire_p <= 0:
            return
        cx, base_y, cz = self.project(wx, 11.2, wz)
        if cz < 25.0:
            return
        scale = (46.0 / cz) * scale_mul
        grow = min(1.0, wire_p * 1.1)
        w = 15.5 * scale
        total_h = 205 * scale * grow

        wire_col = lerp_color(BG_COLOR, "#d4af37", min(1.0, wire_p) * depth_dim)
        stone_lit = lerp_color(BG_COLOR, "#ece3cf", fill_p * depth_dim)
        stone_mid = lerp_color(BG_COLOR, "#cbbda2", fill_p * depth_dim)
        stone_shd = lerp_color(BG_COLOR, "#8c7f67", fill_p * depth_dim)
        gold_col = lerp_color(BG_COLOR, "#f59e0b", fill_p * depth_dim)
        glow_col = lerp_color(BG_COLOR, "#fef08a", fill_p * depth_dim)

        # 1. Square lower pedestal
        ped_h = total_h * 0.22
        ped_y = base_y - ped_h
        if fill_p > 0:
            self.canvas.create_rectangle(
                cx - w * 1.15, ped_y, cx + w * 1.15, base_y, fill=stone_mid, outline=stone_shd
            )
            self.canvas.create_rectangle(
                cx + w * 0.25, ped_y, cx + w * 1.15, base_y, fill=stone_shd, outline=""
            )
        if fill_p < 1.0:
            self.canvas.create_rectangle(
                cx - w * 1.15, ped_y, cx + w * 1.15, base_y, outline=wire_col
            )

        # 2. Main octagonal shaft with 3-facet shading
        shaft_h = total_h * 0.50
        shaft_top = ped_y - shaft_h
        sw = w * 0.86
        if fill_p > 0:
            self.canvas.create_rectangle(
                cx - sw, shaft_top, cx - sw * 0.2, ped_y, fill=stone_lit, outline=""
            )
            self.canvas.create_rectangle(
                cx - sw * 0.2, shaft_top, cx + sw * 0.45, ped_y, fill=stone_mid, outline=""
            )
            self.canvas.create_rectangle(
                cx + sw * 0.45, shaft_top, cx + sw, ped_y, fill=stone_shd, outline=""
            )
            self.canvas.create_rectangle(
                cx - sw, shaft_top, cx + sw, ped_y, fill="", outline=stone_shd
            )
        if fill_p < 1.0:
            self.canvas.create_rectangle(
                cx - sw, shaft_top, cx + sw, ped_y, outline=wire_col
            )

        # Helper for cantilevered balcony (Shurfa) with warm floodlight glow
        def draw_balcony(by, bw_mul, bh_val):
            bw = sw * bw_mul
            if fill_p > 0:
                # Corbelled underside
                self.canvas.create_polygon(
                    cx - sw, by + bh_val * 0.9,
                    cx - bw, by,
                    cx + bw, by,
                    cx + sw, by + bh_val * 0.9,
                    fill=stone_shd, outline=gold_col,
                )
                # Balcony parapet
                self.canvas.create_rectangle(
                    cx - bw, by - bh_val, cx + bw, by, fill=stone_lit, outline=gold_col
                )
                # Warm floodlit ring beneath balcony
                self.canvas.create_line(
                    cx - bw * 0.85, by + 1, cx + bw * 0.85, by + 1, fill=glow_col, width=1.5
                )
            if fill_p < 1.0:
                self.canvas.create_rectangle(
                    cx - bw, by - bh_val, cx + bw, by, outline=wire_col
                )

        if grow > 0.45:
            draw_balcony(lerp(ped_y, shaft_top, 0.48), 1.48, 8 * scale)
        if grow > 0.72:
            draw_balcony(shaft_top, 1.42, 8 * scale)

        # 3. Upper lantern pavilion & third balcony
        if grow > 0.82:
            lan_h = 28 * scale
            lan_top = shaft_top - 8 * scale - lan_h
            lw = sw * 0.68
            if fill_p > 0:
                self.canvas.create_rectangle(
                    cx - lw, lan_top, cx + lw, shaft_top - 8 * scale,
                    fill=stone_mid, outline=stone_shd,
                )
                # Glowing arched lantern openings
                for ox in (-lw * 0.45, 0, lw * 0.45):
                    aw = lw * 0.22
                    self.canvas.create_rectangle(
                        cx + ox - aw, lan_top + 6 * scale,
                        cx + ox + aw, shaft_top - 11 * scale,
                        fill=glow_col, outline="",
                    )
            if fill_p < 1.0:
                self.canvas.create_rectangle(
                    cx - lw, lan_top, cx + lw, shaft_top - 8 * scale, outline=wire_col
                )

            draw_balcony(lan_top, 1.15, 6 * scale)

            # Ribbed dome & golden crescent finial (Hilal)
            dome_base = lan_top - 6 * scale
            dome_peak = dome_base - 30 * scale
            dw = lw * 0.92
            if fill_p > 0:
                self.canvas.create_polygon(
                    cx - dw, dome_base,
                    cx - dw * 0.72, dome_base - 14 * scale,
                    cx, dome_peak,
                    cx + dw * 0.72, dome_base - 14 * scale,
                    cx + dw, dome_base,
                    fill=stone_lit, outline=gold_col, smooth=True,
                )
                # Spire & Crescent
                fin_y = dome_peak - 14 * scale
                self.canvas.create_line(
                    cx, dome_peak, cx, fin_y, fill=gold_col, width=2
                )
                cr = 4.2 * scale
                self.canvas.create_arc(
                    cx - cr, fin_y - cr * 1.4, cx + cr, fin_y + cr * 0.6,
                    start=135, extent=270, style=tk.ARC, outline=glow_col, width=2
                )
            if fill_p < 1.0:
                self.canvas.create_polygon(
                    cx - dw, dome_base, cx, dome_peak, cx + dw, dome_base,
                    fill="", outline=wire_col,
                )

    # ------------------------------------------------------------------
    # Masjid al-Haram Sweeping Multi-Tier Arched Colonnades
    # ------------------------------------------------------------------
    def draw_colonnades(self, wire_p, fill_p):
        if wire_p <= 0:
            return

        wire_col = lerp_color(BG_COLOR, "#64748b", wire_p * 0.85)
        facade_col = lerp_color(BG_COLOR, "#c9beaa", fill_p * 0.70)
        facade_shade = lerp_color(BG_COLOR, "#8f836f", fill_p * 0.70)
        vault_glow = lerp_color(BG_COLOR, "#69481f", fill_p * 0.94)
        vault_deep = lerp_color(BG_COLOR, "#23190f", fill_p * 0.94)
        trim_gold = lerp_color(BG_COLOR, "#d97706", fill_p * 0.68)
        parapet_col = lerp_color(BG_COLOR, "#e5dcc8", fill_p * 0.68)

        # 360-degree curved colonnade ring around the Mataf, rendering far bays
        num_bays = 36
        arc_r = 32.5
        bays = []
        for i in range(num_bays):
            a1 = (i / num_bays) * math.tau
            a2 = ((i + 1) / num_bays) * math.tau
            am = (a1 + a2) * 0.5
            mx, mz = arc_r * math.cos(am), arc_r * math.sin(am)
            _, _, cz_mid = self.project(mx, 5.5, mz)
            if cz_mid < 39.0:
                continue
            bays.append((cz_mid, a1, a2))

        bays.sort(key=lambda b: -b[0])

        for cz_mid, a1, a2 in bays:
            p1 = (arc_r * math.cos(a1), 0.0, arc_r * math.sin(a1))
            p2 = (arc_r * math.cos(a2), 0.0, arc_r * math.sin(a2))

            sx1, sy1_b, _ = self.project(p1[0], 0.0, p1[2])
            sx2, sy2_b, _ = self.project(p2[0], 0.0, p2[2])
            if sx1 > sx2:
                sx1, sx2 = sx2, sx1
                p1, p2 = p2, p1
                sy1_b, sy2_b = sy2_b, sy1_b

            bay_w = sx2 - sx1
            if bay_w < 4 or sx2 < -40 or sx1 > WIDTH + 40:
                continue

            _, sy1_m, _ = self.project(p1[0], 5.3, p1[2])
            _, sy2_m, _ = self.project(p2[0], 5.3, p2[2])
            _, sy1_t, _ = self.project(p1[0], 10.4, p1[2])
            _, sy2_t, _ = self.project(p2[0], 10.4, p2[2])
            _, sy1_r, _ = self.project(p1[0], 11.5, p1[2])
            _, sy2_r, _ = self.project(p2[0], 11.5, p2[2])

            side_t = clamp((abs(((sx1 + sx2) * 0.5) - WIDTH * 0.5) / (WIDTH * 0.5)))
            wall_c = lerp_color(facade_col, facade_shade, side_t * 0.45)

            if fill_p > 0:
                self.canvas.create_polygon(
                    sx1, sy1_b, sx2, sy2_b, sx2, sy2_t, sx1, sy1_t,
                    fill=wall_c, outline=facade_shade,
                )
                self.canvas.create_polygon(
                    sx1, sy1_t, sx2, sy2_t, sx2, sy2_r, sx1, sy1_r,
                    fill=parapet_col, outline=trim_gold,
                )
                self.canvas.create_line(sx1, sy1_m, sx2, sy2_m, fill=trim_gold, width=1.0)
            if fill_p < 1.0:
                self.canvas.create_polygon(
                    sx1, sy1_b, sx2, sy2_b, sx2, sy2_r, sx1, sy1_r,
                    fill="", outline=wire_col,
                )

            pad = max(2.0, bay_w * 0.16)
            ax1, ax2 = sx1 + pad, sx2 - pad
            if ax2 - ax1 > 4:
                sy_top = (sy1_t + sy2_t) * 0.5
                sy_mid = (sy1_m + sy2_m) * 0.5
                sy_bot = (sy1_b + sy2_b) * 0.5
                for tier_top, tier_bot in ((sy_top + 3, sy_mid - 2), (sy_mid + 3, sy_bot)):
                    arch_h = max(6.0, (tier_bot - tier_top) * 0.42)
                    if fill_p > 0:
                        self.canvas.create_rectangle(
                            ax1, tier_top + arch_h * 0.5, ax2, tier_bot,
                            fill=vault_deep, outline="",
                        )
                        self.canvas.create_arc(
                            ax1, tier_top, ax2, tier_top + arch_h,
                            start=0, extent=180, fill=vault_glow, outline=trim_gold,
                        )
                        mx = (ax1 + ax2) * 0.5
                        my = tier_top + arch_h * 0.48
                        self.canvas.create_oval(
                            mx - 1.4, my - 1.4, mx + 1.4, my + 1.4,
                            fill=lerp_color(BG_COLOR, "#fde68a", fill_p), outline="",
                        )
                    if fill_p < 1.0:
                        self.canvas.create_arc(
                            ax1, tier_top, ax2, tier_top + arch_h,
                            start=0, extent=180, style=tk.ARC, outline=wire_col,
                        )
                        self.canvas.create_rectangle(
                            ax1, tier_top + arch_h * 0.5, ax2, tier_bot, outline=wire_col
                        )

    # ------------------------------------------------------------------
    # Mataf Marble Courtyard, Tawaf Rings & Black Stone Alignment Line
    # ------------------------------------------------------------------
    def draw_mataf(self, wire_p, fill_p):
        if wire_p <= 0:
            return

        # Base marble courtyard polygon covering the entire foreground floor
        floor_pts = [(-38, 0, -34), (38, 0, -34), (38, 0, 34), (-38, 0, 34)]
        floor_col = lerp_color(BG_COLOR, "#bcb7ac", fill_p * 0.92)
        if fill_p > 0:
            self.draw_poly3d(floor_pts, fill=floor_col, outline="")

        # Concentric white/cream marble rings of the Mataf
        ring_col = lerp_color(floor_col if fill_p > 0 else BG_COLOR, "#e5e0d5", max(wire_p, fill_p) * 0.75)
        seam_col = lerp_color(floor_col if fill_p > 0 else BG_COLOR, "#948e82", max(wire_p, fill_p) * 0.7)
        for idx, r in enumerate((9.2, 11.0, 13.0, 15.2, 17.6, 20.2, 23.0)):
            pts = []
            steps = 44
            for k in range(steps + 1):
                a = (k / steps) * math.tau
                pts.append(self.project(r * math.cos(a), 0.0, r * math.sin(a)))
            col = ring_col if idx % 2 == 0 else seam_col
            for k in range(steps):
                x1, y1, _ = pts[k]
                x2, y2, _ = pts[k + 1]
                if max(y1, y2) > 410:
                    self.canvas.create_line(x1, y1, x2, y2, fill=col, width=1.1)

        # Radial marble grid lines
        for k in range(16):
            a = (k / 16) * math.tau
            p1 = (8.8 * math.cos(a), 0.0, 8.8 * math.sin(a))
            p2 = (23.0 * math.cos(a), 0.0, 23.0 * math.sin(a))
            self.draw_line3d(p1, p2, fill=seam_col, width=1.0)

        # Iconic dark-green/slate Tawaf starting stripe from Hajar al-Aswad corner
        if fill_p > 0.05:
            line_col = lerp_color(floor_col, "#2f4a3d", fill_p)
            p_start = (-self.half_x, 0.01, -self.half_z)
            # Extending outward diagonally along the East corner ray
            dx_r, dz_r = -0.71, -0.71
            perp_x, perp_z = -dz_r * 0.22, dx_r * 0.22
            p_end = (-self.half_x + dx_r * 16.5, 0.01, -self.half_z + dz_r * 16.5)
            stripe = [
                (p_start[0] - perp_x, 0.01, p_start[2] - perp_z),
                (p_start[0] + perp_x, 0.01, p_start[2] + perp_z),
                (p_end[0] + perp_x, 0.01, p_end[2] + perp_z),
                (p_end[0] - perp_x, 0.01, p_end[2] - perp_z),
            ]
            self.draw_poly3d(stripe, fill=line_col, outline="")

        # Soft ambient ground shadow around Kaaba base
        if fill_p > 0.1:
            shd_col = lerp_color(floor_col, "#57524a", fill_p * 0.55)
            pad = 1.25
            shadow_pts = [
                (-self.half_x - pad, 0.01, -self.half_z - pad),
                (self.half_x + pad, 0.01, -self.half_z - pad),
                (self.half_x + pad, 0.01, self.half_z + pad),
                (-self.half_x - pad, 0.01, self.half_z + pad),
            ]
            self.draw_poly3d(shadow_pts, fill=shd_col, outline="")

    # ------------------------------------------------------------------
    # Hijr Ismail (Al-Hatim) Semicircular Marble Wall
    # ------------------------------------------------------------------
    def _hatim_points(self):
        """Return list of segment dicts for Hijr Ismail on the North-West (+X) side."""
        cx = self.half_x + 1.45
        cz = 0.0
        r_in = 3.55
        r_out = 4.60
        h = 1.32
        steps = 14
        a_start = math.radians(-76.0)
        a_end = math.radians(76.0)
        segs = []
        for i in range(steps):
            a0 = lerp(a_start, a_end, i / steps)
            a1 = lerp(a_start, a_end, (i + 1) / steps)
            am = (a0 + a1) * 0.5
            mx = cx + ((r_in + r_out) * 0.5) * math.cos(am)
            mz = cz + ((r_in + r_out) * 0.5) * math.sin(am)
            _, _, cz_mid = self.project(mx, h * 0.5, mz)
            segs.append(
                {
                    "a0": a0,
                    "a1": a1,
                    "r_in": r_in,
                    "r_out": r_out,
                    "cx": cx,
                    "cz": cz,
                    "h": h,
                    "mx": mx,
                    "mz": mz,
                    "depth": cz_mid,
                    "has_lamp": i in (1, 7, 12),
                }
            )
        return segs

    def draw_hijr_ismail_floor(self, fill_p):
        if fill_p <= 0:
            return
        cx = self.half_x + 1.45
        r_in = 3.58
        pts = [(self.half_x, 0.02, -4.45)]
        for i in range(17):
            a = math.radians(lerp(-76.0, 76.0, i / 16))
            pts.append((cx + r_in * math.cos(a), 0.02, r_in * math.sin(a)))
        pts.append((self.half_x, 0.02, 4.45))
        floor_c = lerp_color(BG_COLOR, "#ded8cc", fill_p)
        self.draw_poly3d(pts, fill=floor_c, outline="")

    def draw_hatim_segment(self, seg, wire_p, fill_p):
        if wire_p <= 0:
            return
        a0, a1 = seg["a0"], seg["a1"]
        r_in, r_out = seg["r_in"], seg["r_out"]
        cx, cz, h = seg["cx"], seg["cz"], seg["h"] * min(1.0, wire_p * 1.15)

        p_in0_b = (cx + r_in * math.cos(a0), 0.0, cz + r_in * math.sin(a0))
        p_in1_b = (cx + r_in * math.cos(a1), 0.0, cz + r_in * math.sin(a1))
        p_out0_b = (cx + r_out * math.cos(a0), 0.0, cz + r_out * math.sin(a0))
        p_out1_b = (cx + r_out * math.cos(a1), 0.0, cz + r_out * math.sin(a1))

        p_in0_t = (p_in0_b[0], h, p_in0_b[2])
        p_in1_t = (p_in1_b[0], h, p_in1_b[2])
        p_out0_t = (p_out0_b[0], h, p_out0_b[2])
        p_out1_t = (p_out1_b[0], h, p_out1_b[2])

        wire_col = lerp_color(BG_COLOR, "#cbd5e1", wire_p)
        marble_top = lerp_color(BG_COLOR, "#f1ece1", fill_p)
        marble_out = lerp_color(BG_COLOR, "#d8d0c1", fill_p)
        marble_in = lerp_color(BG_COLOR, "#bfb6a5", fill_p)
        marble_edge = lerp_color(BG_COLOR, "#9d9483", fill_p)

        if fill_p > 0:
            self.draw_poly3d(
                [p_in0_b, p_in1_b, p_in1_t, p_in0_t],
                fill=marble_in, outline=marble_edge,
            )
            self.draw_poly3d(
                [p_out0_b, p_out1_b, p_out1_t, p_out0_t],
                fill=marble_out, outline=marble_edge,
            )
            self.draw_poly3d(
                [p_in0_t, p_out0_t, p_out1_t, p_in1_t],
                fill=marble_top, outline=marble_edge,
            )
        if fill_p < 1.0:
            for a, b in (
                (p_out0_b, p_out1_b),
                (p_out0_t, p_out1_t),
                (p_in0_t, p_in1_t),
                (p_out0_b, p_out0_t),
            ):
                self.draw_line3d(a, b, fill=wire_col, width=1.0)

        # Decorative brass/gold lantern atop Hatim wall
        if seg["has_lamp"] and fill_p > 0.2:
            am = (a0 + a1) * 0.5
            rm = (r_in + r_out) * 0.5
            lx, lz = cx + rm * math.cos(am), cz + rm * math.sin(am)
            sx, sy, _ = self.project(lx, h + 0.38, lz)
            bx, by, _ = self.project(lx, h, lz)
            gold_c = lerp_color(BG_COLOR, "#d97706", fill_p)
            pulse = 0.78 + 0.22 * math.sin(self.frame * 0.07 + am * 3.0)
            glow_c = lerp_color(BG_COLOR, "#fef08a", fill_p * pulse)
            self.canvas.create_line(bx, by, sx, sy, fill=gold_c, width=2)
            self.canvas.create_oval(sx - 4, sy - 4, sx + 4, sy + 4, fill=glow_c, outline=gold_c)

    # ------------------------------------------------------------------
    # Maqam Ibrahim (Golden Shrine in front of Door Wall)
    # ------------------------------------------------------------------
    def draw_maqam_ibrahim(self, wire_p, fill_p):
        if wire_p <= 0:
            return
        mx, mz = -1.65, -self.half_z - 7.8
        grow = min(1.0, wire_p * 1.15)
        wire_col = lerp_color(BG_COLOR, "#f59e0b", wire_p)
        base_col = lerp_color(BG_COLOR, "#e6dfd1", fill_p)
        gold_col = lerp_color(BG_COLOR, "#d97706", fill_p)
        gold_hi = lerp_color(BG_COLOR, "#fde68a", fill_p)
        glass_col = lerp_color(BG_COLOR, "#92400e", fill_p)

        # Octagonal marble plinth
        base_pts = []
        top_pts = []
        for k in range(8):
            a = (k / 8) * math.tau
            base_pts.append((mx + 0.95 * math.cos(a), 0.0, mz + 0.95 * math.sin(a)))
            top_pts.append((mx + 0.85 * math.cos(a), 0.38 * grow, mz + 0.85 * math.sin(a)))

        if fill_p > 0:
            self.draw_poly3d(base_pts, fill=base_col, outline="#a89f8d")
            self.draw_poly3d(top_pts, fill=base_col, outline="#a89f8d")

        # Glass & brass shrine body + golden dome
        sx_b, sy_b, _ = self.project(mx, 0.38 * grow, mz)
        sx_t, sy_t, _ = self.project(mx, 2.35 * grow, mz)
        sx_d, sy_d, _ = self.project(mx, 3.10 * grow, mz)
        w = max(5.5, abs(sy_b - sy_t) * 0.28)

        if fill_p > 0:
            self.canvas.create_rectangle(
                sx_b - w, sy_t, sx_b + w, sy_b, fill=glass_col, outline=gold_hi, width=1.4
            )
            # Inner glowing golden relic aura
            self.canvas.create_oval(
                sx_b - w * 0.55, sy_t + (sy_b - sy_t) * 0.35,
                sx_b + w * 0.55, sy_b - 2,
                fill=gold_hi, outline="",
            )
            # Ribbed dome + finial
            self.canvas.create_polygon(
                sx_t - w * 1.08, sy_t,
                sx_t - w * 0.7, (sy_t + sy_d) * 0.5,
                sx_d, sy_d,
                sx_t + w * 0.7, (sy_t + sy_d) * 0.5,
                sx_t + w * 1.08, sy_t,
                fill=gold_col, outline=gold_hi, smooth=True,
            )
            self.canvas.create_line(sx_d, sy_d, sx_d, sy_d - 7, fill=gold_hi, width=1.6)
        if fill_p < 1.0:
            self.canvas.create_rectangle(sx_b - w, sy_t, sx_b + w, sy_b, outline=wire_col)
            self.canvas.create_polygon(
                sx_t - w, sy_t, sx_d, sy_d, sx_t + w, sy_t, fill="", outline=wire_col
            )

    # ------------------------------------------------------------------
    # The Kaaba (Shadharwan, Kiswah Silk, Hizam, Medallions, Sitara,
    # Black Stone, and Mizab al-Rahmah)
    # ------------------------------------------------------------------
    def draw_kaaba(self, wire_p, fill_p):
        if wire_p <= 0:
            return

        grow = min(1.0, wire_p * 1.12)
        hx, hz = self.half_x, self.half_z
        h = self.kaaba_h * grow

        # 8 corners of the Kaaba cube
        c000 = (-hx, 0.0, -hz)  # East corner: Hajar al-Aswad
        c100 = (hx, 0.0, -hz)   # North corner: Rukn al-Iraqi
        c101 = (hx, 0.0, hz)    # West corner: Rukn al-Shami
        c001 = (-hx, 0.0, hz)   # South corner: Rukn al-Yamani

        c010 = (-hx, h, -hz)
        c110 = (hx, h, -hz)
        c111 = (hx, h, hz)
        c011 = (-hx, h, hz)

        # Determine face visibility via 2D screen winding / camera position
        # Faces: Left(NE Door wall: z=-hz), Right(NW Hijr wall: x=+hx),
        #        BackLeft(SE wall: x=-hx), BackRight(SW wall: z=+hz)
        def face_visible(p_a, p_b, p_c):
            xa, ya, _ = self.project(*p_a)
            xb, yb, _ = self.project(*p_b)
            xc, yc, _ = self.project(*p_c)
            return (xb - xa) * (yc - ya) - (yb - ya) * (xc - xa) < 0

        vis_ne = face_visible(c000, c100, c110)   # z = -hz (Door wall)
        vis_nw = face_visible(c100, c101, c111)   # x = +hx (Hijr Ismail wall)
        vis_sw = face_visible(c101, c001, c011)   # z = +hz
        vis_se = face_visible(c001, c000, c010)   # x = -hx
        vis_top = True

        # Shaded Kiswah silk walls & roof
        if fill_p > 0:
            kiswah_lit = lerp_color(BG_COLOR, "#13161e", fill_p)
            kiswah_shd = lerp_color(BG_COLOR, "#0c0e14", fill_p)
            kiswah_seam = lerp_color(BG_COLOR, "#1e222d", fill_p)
            roof_col = lerp_color(BG_COLOR, "#171a21", fill_p)
            parapet_col = lerp_color(BG_COLOR, "#262932", fill_p)
            edge_col = lerp_color(BG_COLOR, "#8a6620", fill_p * 0.75)

            faces = [
                (vis_se, (c001, c000, c010, c011), kiswah_shd),
                (vis_sw, (c101, c001, c011, c111), kiswah_shd),
                (vis_ne, (c000, c100, c110, c010), kiswah_lit),
                (vis_nw, (c100, c101, c111, c110), kiswah_shd),
            ]
            for is_vis, quad, col in faces:
                if is_vis:
                    self.draw_poly3d(quad, fill=col, outline=edge_col, width=1.2)

            if vis_top and grow > 0.25:
                self.draw_poly3d((c010, c110, c111, c011), fill=parapet_col, outline=edge_col)
                inset = 0.45
                self.draw_poly3d(
                    (
                        (-hx + inset, h, -hz + inset),
                        (hx - inset, h, -hz + inset),
                        (hx - inset, h, hz - inset),
                        (-hx + inset, h, hz - inset),
                    ),
                    fill=roof_col, outline="",
                )

            # Subtle vertical silk drapery panels & woven jacquard chevron lines
            for is_vis, p_l_bot, p_r_bot, p_l_top, p_r_top, strips in (
                (vis_ne, c000, c100, c010, c110, 10),
                (vis_nw, c100, c101, c110, c111, 9),
                (vis_se, c001, c000, c011, c010, 9),
                (vis_sw, c101, c001, c111, c011, 10),
            ):
                if not is_vis:
                    continue
                for s in range(1, strips):
                    u = s / strips
                    pb = (lerp(p_l_bot[0], p_r_bot[0], u), 0.55, lerp(p_l_bot[2], p_r_bot[2], u))
                    pt = (lerp(p_l_top[0], p_r_top[0], u), h - 0.15, lerp(p_l_top[2], p_r_top[2], u))
                    self.draw_line3d(pb, pt, fill=kiswah_seam, width=1.0)

        # Geometric wireframe blueprint overlay (fades out cleanly as shading enters)
        if fill_p < 1.0:
            w_col = lerp_color(BG_COLOR, "#f59e0b", min(1.0, wire_p))
            sub_col = lerp_color(BG_COLOR, "#475569", min(1.0, wire_p))
            for is_vis, a_b, b_b, a_t, b_t in (
                (vis_ne, c000, c100, c010, c110),
                (vis_nw, c100, c101, c110, c111),
                (vis_se, c001, c000, c011, c010),
                (vis_sw, c101, c001, c111, c011),
            ):
                if not is_vis:
                    continue
                for k in range(1, 8):
                    t = k / 8.0
                    p1 = (lerp(a_b[0], a_t[0], t), lerp(0, h, t), lerp(a_b[2], a_t[2], t))
                    p2 = (lerp(b_b[0], b_t[0], t), lerp(0, h, t), lerp(b_b[2], b_t[2], t))
                    self.draw_line3d(p1, p2, fill=sub_col, width=1.0)
                    v1 = (lerp(a_b[0], b_b[0], t), 0, lerp(a_b[2], b_b[2], t))
                    v2 = (lerp(a_t[0], b_t[0], t), h, lerp(a_t[2], b_t[2], t))
                    self.draw_line3d(v1, v2, fill=sub_col, width=1.0)

            for p1, p2 in (
                (c010, c110), (c110, c111), (c111, c011), (c011, c010),
                (c000, c010), (c100, c110), (c101, c111), (c001, c011),
                (c000, c100), (c100, c101),
            ):
                self.draw_line3d(p1, p2, fill=w_col, width=1.5)

        # Shadharwan (Sloped cream-white marble skirting around the base)
        if fill_p > 0.05:
            sh_h = min(0.58, h * 0.08)
            sh_out = 0.42
            sh_lit = lerp_color(BG_COLOR, "#e7e1d5", fill_p)
            sh_shd = lerp_color(BG_COLOR, "#bfb6a5", fill_p)
            sh_edge = lerp_color(BG_COLOR, "#8c8374", fill_p)
            ring_c = lerp_color(BG_COLOR, "#d97706", fill_p)

            shad_specs = [
                (vis_ne, (-hx, 0, -hz), (hx, 0, -hz), (-hx - sh_out, 0, -hz - sh_out), (hx + sh_out, 0, -hz - sh_out), sh_lit, 8),
                (vis_nw, (hx, 0, -hz), (hx, 0, hz), (hx + sh_out, 0, -hz - sh_out), (hx + sh_out, 0, hz + sh_out), sh_shd, 7),
                (vis_se, (-hx, 0, hz), (-hx, 0, -hz), (-hx - sh_out, 0, hz + sh_out), (-hx - sh_out, 0, -hz - sh_out), sh_shd, 7),
                (vis_sw, (hx, 0, hz), (-hx, 0, hz), (hx + sh_out, 0, hz + sh_out), (-hx - sh_out, 0, hz + sh_out), sh_shd, 8),
            ]
            for is_vis, t0, t1, b0, b1, col, rings in shad_specs:
                if not is_vis:
                    continue
                top_l = (t0[0], sh_h, t0[2])
                top_r = (t1[0], sh_h, t1[2])
                self.draw_poly3d([b0, b1, top_r, top_l], fill=col, outline=sh_edge)
                for r in range(1, rings):
                    u = r / rings
                    rx = lerp(lerp(b0[0], b1[0], u), lerp(top_l[0], top_r[0], u), 0.55)
                    rz = lerp(lerp(b0[2], b1[2], u), lerp(top_l[2], top_r[2], u), 0.55)
                    sx, sy, _ = self.project(rx, sh_h * 0.55, rz)
                    self.canvas.create_oval(sx - 2, sy - 2, sx + 2, sy + 2, fill=ring_c, outline="")

        # Al-Hizam (Iconic Golden Calligraphy Band) & Under-Hizam Medallions
        if h > 9.95:
            shimmer = 0.88 + 0.12 * math.sin(self.frame * 0.05)
            gold_band = lerp_color("#5c3208", "#d97706", max(0.35, fill_p) * shimmer)
            gold_bright = lerp_color("#854d0e", "#fde68a", max(0.35, fill_p) * shimmer)
            gold_dark = lerp_color("#2e1804", "#78350f", max(0.35, fill_p))

            y_bot, y_top = 8.85, 9.85
            y_trim_b, y_trim_t = 10.22, 10.48

            def draw_wall_hizam(p_l, p_r, panels=4, skip_door_medallions=False):
                # Main Hizam backing band
                quad = [
                    (p_l[0], y_bot, p_l[2]),
                    (p_r[0], y_bot, p_r[2]),
                    (p_r[0], y_top, p_r[2]),
                    (p_l[0], y_top, p_l[2]),
                ]
                # Thin upper border inscription band
                trim_quad = [
                    (p_l[0], y_trim_b, p_l[2]),
                    (p_r[0], y_trim_b, p_r[2]),
                    (p_r[0], y_trim_t, p_r[2]),
                    (p_l[0], y_trim_t, p_l[2]),
                ]
                if fill_p > 0.12:
                    self.draw_poly3d(quad, fill=gold_dark, outline=gold_bright, width=1.1)
                    self.draw_poly3d(trim_quad, fill=gold_dark, outline=gold_band, width=1.0)

                    # Ornate framed calligraphy cartouches + calligraphic stroke motifs
                    for p_idx in range(panels):
                        u0 = (p_idx + 0.06) / panels
                        u1 = (p_idx + 0.94) / panels
                        c_quad = [
                            (lerp(p_l[0], p_r[0], u0), y_bot + 0.12, lerp(p_l[2], p_r[2], u0)),
                            (lerp(p_l[0], p_r[0], u1), y_bot + 0.12, lerp(p_l[2], p_r[2], u1)),
                            (lerp(p_l[0], p_r[0], u1), y_top - 0.12, lerp(p_l[2], p_r[2], u1)),
                            (lerp(p_l[0], p_r[0], u0), y_top - 0.12, lerp(p_l[2], p_r[2], u0)),
                        ]
                        self.draw_poly3d(c_quad, fill=gold_dark, outline=gold_bright, width=1.0)
                        # Stylized gold calligraphy strokes inside cartouche
                        for s_idx in range(7):
                            su = lerp(u0 + 0.02, u1 - 0.02, s_idx / 6.0)
                            sx_p = lerp(p_l[0], p_r[0], su)
                            sz_p = lerp(p_l[2], p_r[2], su)
                            y_stroke_t = y_top - (0.22 if s_idx % 2 == 0 else 0.36)
                            self.draw_line3d(
                                (sx_p, y_bot + 0.26, sz_p),
                                (sx_p, y_stroke_t, sz_p),
                                fill=gold_bright, width=1.3,
                            )
                        # Horizontal calligraphy baseline
                        self.draw_line3d(
                            (lerp(p_l[0], p_r[0], u0 + 0.02), y_bot + 0.34, lerp(p_l[2], p_r[2], u0 + 0.02)),
                            (lerp(p_l[0], p_r[0], u1 - 0.02), y_bot + 0.34, lerp(p_l[2], p_r[2], u1 - 0.02)),
                            fill=gold_band, width=1.3,
                        )
                        # Divider roundel between cartouches
                        if p_idx > 0:
                            ud = p_idx / panels
                            dx, dy, _ = self.project(
                                lerp(p_l[0], p_r[0], ud), (y_bot + y_top) * 0.5, lerp(p_l[2], p_r[2], ud)
                            )
                            self.canvas.create_oval(
                                dx - 4, dy - 6, dx + 4, dy + 6,
                                fill=gold_band, outline=gold_bright,
                            )

                    # Samadiyah circular medallions & Qanadil (lamp plaques) below Hizam
                    med_count = 7
                    for m_idx in range(1, med_count):
                        um = m_idx / med_count
                        if skip_door_medallions and 0.22 < um < 0.44:
                            continue
                        mx = lerp(p_l[0], p_r[0], um)
                        mz = lerp(p_l[2], p_r[2], um)
                        sx, sy, cz = self.project(mx, 7.85, mz)
                        r_scale = 32.0 / max(18.0, cz)
                        if m_idx % 2 == 1:
                            # Circular calligraphy roundel
                            rw, rh = 5.5 * r_scale, 7.0 * r_scale
                            self.canvas.create_oval(
                                sx - rw, sy - rh, sx + rw, sy + rh,
                                fill=gold_dark, outline=gold_bright, width=1.2,
                            )
                            self.canvas.create_oval(
                                sx - rw * 0.55, sy - rh * 0.55, sx + rw * 0.55, sy + rh * 0.55,
                                fill="", outline=gold_band, width=1.0,
                            )
                        else:
                            # Teardrop Qindil lamp plaque
                            rw, rh = 4.2 * r_scale, 7.8 * r_scale
                            self.canvas.create_polygon(
                                sx, sy - rh,
                                sx + rw, sy,
                                sx, sy + rh,
                                sx - rw, sy,
                                fill=gold_band, outline=gold_bright, smooth=True,
                            )
                else:
                    self.draw_line3d(quad[0], quad[1], fill=gold_bright, width=1.4)
                    self.draw_line3d(quad[3], quad[2], fill=gold_bright, width=1.4)

            if vis_ne:
                draw_wall_hizam(c000, c100, panels=4, skip_door_medallions=True)
            if vis_nw:
                draw_wall_hizam(c100, c101, panels=4, skip_door_medallions=False)
            if vis_se:
                draw_wall_hizam(c001, c000, panels=4, skip_door_medallions=False)
            if vis_sw:
                draw_wall_hizam(c101, c001, panels=4, skip_door_medallions=False)

        # Bab al-Kaaba & Ornate Sitara (Burqu') on North-East Wall (z = -hz)
        if vis_ne and h > 8.4:
            # Door sits closer to Hajar al-Aswad (-hx) around x = -2.15
            d_x1, d_x2 = -3.12, -1.18
            d_yb, d_yt = 2.05, 8.35
            sitara_quad = [
                (d_x1, d_yb, -hz),
                (d_x2, d_yb, -hz),
                (d_x2, d_yt, -hz),
                (d_x1, d_yt, -hz),
            ]
            gold_main = lerp_color("#5c3208", "#e89c14", max(0.3, fill_p))
            gold_hi = lerp_color("#854d0e", "#fef08a", max(0.3, fill_p))
            gold_deep = lerp_color("#2e1804", "#6b3809", max(0.3, fill_p))
            cloth_bg = lerp_color(BG_COLOR, "#0d0f15", fill_p)

            if fill_p > 0.1:
                # Sitara base curtain & gold borders
                self.draw_poly3d(sitara_quad, fill=cloth_bg, outline=gold_hi, width=1.6)
                # Top golden calligraphy panels on Sitara
                for py1, py2 in ((6.95, 8.15), (5.85, 6.65)):
                    self.draw_poly3d(
                        [
                            (d_x1 + 0.14, py1, -hz),
                            (d_x2 - 0.14, py1, -hz),
                            (d_x2 - 0.14, py2, -hz),
                            (d_x1 + 0.14, py2, -hz),
                        ],
                        fill=gold_deep, outline=gold_hi, width=1.1,
                    )
                    self.draw_line3d(
                        (d_x1 + 0.25, (py1 + py2) * 0.5, -hz),
                        (d_x2 - 0.25, (py1 + py2) * 0.5, -hz),
                        fill=gold_hi, width=1.4,
                    )

                # Central Golden Mihrab / Doorway Motif
                dx_mid = (d_x1 + d_x2) * 0.5
                door_arch = [
                    (d_x1 + 0.22, 2.25, -hz),
                    (d_x2 - 0.22, 2.25, -hz),
                    (d_x2 - 0.22, 4.85, -hz),
                    (dx_mid, 5.60, -hz),
                    (d_x1 + 0.22, 4.85, -hz),
                ]
                self.draw_poly3d(door_arch, fill=gold_main, outline=gold_hi, width=1.4)
                # Double-door center seam & circular golden bosses
                self.draw_line3d((dx_mid, 2.25, -hz), (dx_mid, 5.55, -hz), fill=gold_deep, width=1.5)
                for by in (3.0, 4.1):
                    for bx in (dx_mid - 0.35, dx_mid + 0.35):
                        sx, sy, _ = self.project(bx, by, -hz)
                        self.canvas.create_oval(
                            sx - 3.5, sy - 4.5, sx + 3.5, sy + 4.5,
                            fill=gold_deep, outline=gold_hi,
                        )
                # Bottom gold fringe
                for k in range(9):
                    fx = lerp(d_x1 + 0.08, d_x2 - 0.08, k / 8.0)
                    self.draw_line3d((fx, d_yb, -hz), (fx, d_yb - 0.25, -hz), fill=gold_hi, width=1.2)
            else:
                self.draw_poly3d(sitara_quad, fill="", outline=gold_hi, width=1.4)

        # Hajar al-Aswad (The Black Stone in its Silver Bezel at East Corner)
        if (vis_ne or vis_se) and h > 2.2:
            sx, sy, cz = self.project(-hx, 1.55, -hz)
            scale_s = 34.0 / max(20.0, cz)
            silver_rim = lerp_color(BG_COLOR, "#e2e8f0", max(0.35, fill_p))
            silver_shd = lerp_color(BG_COLOR, "#94a3b8", max(0.35, fill_p))
            stone_col = lerp_color(BG_COLOR, "#14100f", fill_p)
            glint_col = lerp_color(BG_COLOR, "#ffffff", fill_p)

            rw, rh = 5.6 * scale_s, 7.6 * scale_s
            self.canvas.create_oval(
                sx - rw, sy - rh, sx + rw, sy + rh,
                fill=silver_rim, outline=silver_shd, width=1.4,
            )
            self.canvas.create_oval(
                sx - rw * 0.55, sy - rh * 0.58, sx + rw * 0.55, sy + rh * 0.58,
                fill=stone_col, outline=silver_shd, width=1.0,
            )
            if fill_p > 0.4:
                self.canvas.create_oval(
                    sx - rw * 0.65, sy - rh * 0.72, sx - rw * 0.25, sy - rh * 0.38,
                    fill=glint_col, outline="",
                )

        # Mizab al-Rahmah (Golden Spout of Mercy above Hijr Ismail on NW face)
        if vis_nw and h > 12.6:
            my = h - 0.45
            mz1, mz2 = -0.38, 0.38
            spout_len = 1.95
            gold_m = lerp_color("#5c3208", "#f59e0b", max(0.35, fill_p))
            gold_t = lerp_color("#854d0e", "#fef08a", max(0.35, fill_p))
            gold_s = lerp_color("#2e1804", "#b45309", max(0.35, fill_p))

            # Side trough face
            side_q = [
                (hx, my - 0.32, mz1),
                (hx + spout_len, my - 0.42, mz1),
                (hx + spout_len, my + 0.08, mz1),
                (hx, my + 0.12, mz1),
            ]
            # Top trough face
            top_q = [
                (hx, my + 0.12, mz1),
                (hx + spout_len, my + 0.08, mz1),
                (hx + spout_len, my + 0.08, mz2),
                (hx, my + 0.12, mz2),
            ]
            # Curved lip at tip
            tip_q = [
                (hx + spout_len, my - 0.42, mz1),
                (hx + spout_len, my - 0.42, mz2),
                (hx + spout_len, my + 0.08, mz2),
                (hx + spout_len, my + 0.08, mz1),
            ]
            if fill_p > 0.1:
                self.draw_poly3d(side_q, fill=gold_s, outline=gold_t)
                self.draw_poly3d(top_q, fill=gold_t, outline=gold_m)
                self.draw_poly3d(tip_q, fill=gold_m, outline=gold_t)
            else:
                self.draw_poly3d(side_q, fill="", outline=gold_t)
                self.draw_poly3d(top_q, fill="", outline=gold_t)

    # ------------------------------------------------------------------
    # Animated Tawaf Pilgrims
    # ------------------------------------------------------------------
    def pilgrim_pos(self, p):
        ang = p["angle"] + self.frame * p["speed"]  # Counter-clockwise around Kaaba
        # Smoothly bulge outward around Hijr Ismail (+X side, ang ~ 0)
        detour = 3.25 * math.exp(-((math.sin(ang) * 1.45) ** 2)) if math.cos(ang) > 0 else 0.0
        r_eff = max(p["r"], 9.4 + detour)
        return r_eff * math.cos(ang), r_eff * math.sin(ang)

    def draw_pilgrim(self, p, floor_fill_p):
        if floor_fill_p <= 0.05:
            return
        px, pz = self.pilgrim_pos(p)
        sx, sy, cz = self.project(px, 0.25, pz)
        if sy < 410 or sy > HEIGHT + 10:
            return
        scale = 26.0 / max(18.0, cz)
        rw = 2.0 * scale
        rh = 2.8 * scale
        shimmer = 0.85 + 0.15 * math.sin(self.frame * 0.08 + p["phase"])
        base_c = "#f8fafc" if p["ihram"] else "#cbd5e1"
        col = lerp_color("#bcb7ac", base_c, floor_fill_p * shimmer)
        shd = lerp_color("#bcb7ac", "#64748b", floor_fill_p * 0.6)
        self.canvas.create_oval(sx - rw * 0.9, sy + rh * 0.3, sx + rw * 0.9, sy + rh * 1.1, fill=shd, outline="")
        self.canvas.create_oval(sx - rw, sy - rh, sx + rw, sy + rh, fill=col, outline="")

    # ------------------------------------------------------------------
    # Main Render Loop
    # ------------------------------------------------------------------
    def animate(self):
        self.canvas.delete("all")
        t = self.frame

        sky_p = clamp(t / 45.0)
        bg_wire = clamp((t - 20) / 75.0)
        kaaba_wire = clamp((t - 60) / 85.0)
        fill_p = clamp((t - 135) / 90.0)

        # 1. Sky & ambient stars
        self.draw_sky(sky_p, fill_p)

        # 2. Background Minarets & Masjid al-Haram Colonnades
        self.draw_colonnades(bg_wire, fill_p)
        # 4 iconic minarets anchored symmetrically on the colonnade perimeter
        minaret_angles = [
            (170.0, 0.84, 0.78),
            (152.0, 1.02, 0.96),
            (100.0, 1.02, 0.96),
            (82.0, 0.84, 0.78),
        ]
        minaret_spots = [
            (32.5 * math.cos(math.radians(a)), 32.5 * math.sin(math.radians(a)), ms, md)
            for a, ms, md in minaret_angles
        ]
        minarets_sorted = sorted(
            minaret_spots,
            key=lambda m: -self.project(m[0], 11.2, m[1])[2],
        )
        for mx, mz, ms, md in minarets_sorted:
            self.draw_minaret(mx, mz, ms, bg_wire, fill_p, depth_dim=md)

        # 3. Mataf courtyard marble floor & Hijr Ismail inner floor
        self.draw_mataf(kaaba_wire, fill_p)
        self.draw_hijr_ismail_floor(fill_p)

        # 4. Sort foreground/background elements relative to Kaaba
        hatim_segs = self._hatim_points()
        back_hatim = [s for s in hatim_segs if self.is_behind_kaaba(s["mx"], s["mz"])]
        front_hatim = [s for s in hatim_segs if not self.is_behind_kaaba(s["mx"], s["mz"])]
        back_hatim.sort(key=lambda s: -s["depth"])
        front_hatim.sort(key=lambda s: -s["depth"])

        back_pilgrims = []
        front_pilgrims = []
        for p in self.pilgrims:
            px, pz = self.pilgrim_pos(p)
            _, _, cz = self.project(px, 0.25, pz)
            item = (cz, p)
            if self.is_behind_kaaba(px, pz):
                back_pilgrims.append(item)
            else:
                front_pilgrims.append(item)
        back_pilgrims.sort(key=lambda it: -it[0])
        front_pilgrims.sort(key=lambda it: -it[0])

        _, _, maqam_cz = self.project(-1.65, 1.0, -self.half_z - 7.8)
        maqam_behind = self.is_behind_kaaba(-1.65, -self.half_z - 7.8)

        # Draw occluded (back) objects
        for _, p in back_pilgrims:
            self.draw_pilgrim(p, fill_p)
        for seg in back_hatim:
            self.draw_hatim_segment(seg, kaaba_wire, fill_p)
        if maqam_behind:
            self.draw_maqam_ibrahim(kaaba_wire, fill_p)

        # 5. Draw The Kaaba
        self.draw_kaaba(kaaba_wire, fill_p)

        # 6. Draw front objects (sorted back-to-front)
        for seg in front_hatim:
            self.draw_hatim_segment(seg, kaaba_wire, fill_p)

        if not maqam_behind:
            # Interleave Maqam Ibrahim at its proper depth among front pilgrims
            maqam_drawn = False
            for cz, p in front_pilgrims:
                if not maqam_drawn and cz < maqam_cz:
                    self.draw_maqam_ibrahim(kaaba_wire, fill_p)
                    maqam_drawn = True
                self.draw_pilgrim(p, fill_p)
            if not maqam_drawn:
                self.draw_maqam_ibrahim(kaaba_wire, fill_p)
        else:
            for _, p in front_pilgrims:
                self.draw_pilgrim(p, fill_p)

        # 7. Title & subtle controls hint
        title_col = lerp_color(BG_COLOR, "#e5c158", clamp(t / 45.0))
        sub_col = lerp_color(BG_COLOR, "#64748b", clamp((t - 180) / 60.0))
        self.canvas.create_text(
            32, 32,
            text="AL-KAABA AL-MUSHARRAFAH  ·  MAKKAH",
            anchor="w", fill=title_col, font=("Helvetica", 11, "bold"),
        )
        if t > 180:
            self.canvas.create_text(
                WIDTH - 28, 32,
                text="Drag to orbit  ·  R replay  ·  Space pause",
                anchor="e", fill=sub_col, font=("Helvetica", 9),
            )

        if not self.paused:
            self.frame += 1
        self.root.after(20, self.animate)


if __name__ == "__main__":
    root = tk.Tk()
    app = KaabaVisualApp(root)
    root.mainloop()
