"""
widget.py — Floating Voice Reactor Overlay (PyQt5)

A futuristic cyberpunk voice reactor that floats on the edge of the screen.
Features:
  • Triple-ring rotating reactor with segmented arcs
  • Pulsing energy waves radiating outward
  • Particle trails with velocity-based stretching
  • Scanning sweep line effect
  • Data HUD readout (state label)
  • State-based color shifts (idle=cyan, listening=green, speaking=purple)
  • Voice-reactive pulsing, particles, and bloom
  • Receives state via UDP from main.py
"""

import sys
import os
import json
import socket
import math
import random
import time
from PyQt5.QtWidgets import QApplication, QWidget, QDesktopWidget
from PyQt5.QtCore import Qt, QTimer, QThread, pyqtSignal, QRectF, QPointF
from PyQt5.QtGui import (
    QPainter, QColor, QPen, QRadialGradient, QConicalGradient,
    QPainterPath, QFont, QLinearGradient
)

def get_config_path(filename):
    if sys.platform == "win32":
        appdata = os.getenv('APPDATA')
        if appdata:
            user_dir = os.path.join(appdata, "luna-desktop")
        else:
            user_dir = os.path.expanduser("~/.luna-desktop")
    else:
        user_dir = os.path.expanduser("~/.luna-desktop")
    os.makedirs(user_dir, exist_ok=True)
    return os.path.join(user_dir, filename)

WIDGET_CONFIG_FILE = get_config_path("widget_config.json")

# ── State-based colors ──────────────────────────────────
STATE_COLORS = {
    "idle":      {"core": "#00f0ff", "ring": "#00c8ff", "ring2": "#0088cc",
                  "glow": "#005588", "particle": "#80e5ff"},
    "listening": {"core": "#39ff14", "ring": "#22ff0e", "ring2": "#16cc08",
                  "glow": "#0a5506", "particle": "#70ff50"},
    "speaking":  {"core": "#d060ff", "ring": "#b347d9", "ring2": "#8830b0",
                  "glow": "#4a1560", "particle": "#e590ff"},
    "thinking":  {"core": "#ffcc00", "ring": "#ffaa00", "ring2": "#cc7700",
                  "glow": "#553300", "particle": "#ffdd66"},
}


class UdpServerThread(QThread):
    state_received = pyqtSignal(str, float)

    def run(self):
        sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        try:
            sock.bind(("127.0.0.1", 5555))
        except OSError:
            import time as t
            t.sleep(1)
            try:
                sock.bind(("127.0.0.1", 5555))
            except OSError:
                return
        sock.settimeout(1.0)

        while True:
            try:
                data, _ = sock.recvfrom(1024)
                message = data.decode("utf-8").strip()
                parts = message.split(":")
                if len(parts) >= 1:
                    state = parts[0]
                    if state == "quit":
                        import os
                        os._exit(0)
                    rms = 0.0
                    if len(parts) >= 2:
                        try:
                            rms = float(parts[1])
                        except Exception:
                            rms = 0.0
                    self.state_received.emit(state, rms)
            except socket.timeout:
                continue
            except Exception:
                continue


# ── Particle with trail ─────────────────────────────────
class Particle:
    __slots__ = ['angle', 'radius', 'speed', 'size', 'alpha', 'life',
                 'decay', 'drift', 'trail']

    def __init__(self, angle, radius, speed, size, alpha):
        self.angle = angle
        self.radius = radius
        self.speed = speed
        self.size = size
        self.alpha = alpha
        self.life = random.uniform(0.6, 1.0)
        self.decay = random.uniform(0.006, 0.018)
        self.drift = random.uniform(-0.001, 0.001)  # radius drift
        self.trail = []  # recent positions for trail rendering

    def update(self):
        self.trail.append((self.angle, self.radius, self.alpha))
        if len(self.trail) > 5:
            self.trail.pop(0)
        self.angle += self.speed
        self.radius += self.drift
        self.life -= self.decay
        self.alpha = max(0, int(self.alpha * self.life))

    @property
    def alive(self):
        return self.life > 0 and self.alpha > 3


# ── Energy wave (expanding ring) ────────────────────────
class EnergyWave:
    __slots__ = ['radius', 'max_radius', 'alpha', 'width']

    def __init__(self, max_r):
        self.radius = 0.15
        self.max_radius = max_r
        self.alpha = 120
        self.width = 2.0

    def update(self):
        self.radius += 0.008
        self.alpha = max(0, int(120 * (1 - self.radius / self.max_radius)))
        self.width = max(0.5, 2.0 * (1 - self.radius / self.max_radius))

    @property
    def alive(self):
        return self.radius < self.max_radius and self.alpha > 2


# ═════════════════════════════════════════════════════════
class CyberpunkReactorWidget(QWidget):
    """Floating cyberpunk voice reactor overlay."""

    def __init__(self):
        super().__init__()

        self.state = "idle"
        self.rms = 0.0
        self._target_rms = 0.0

        # Animation phase counters
        self._phase = 0.0
        self._ring1_rot = 0.0
        self._ring2_rot = 0.0
        self._ring3_rot = 0.0
        self._scan_angle = 0.0
        self._core_pulse = 0.0
        self._glow = 0.3
        self._target_glow = 0.3
        self._boot_time = time.time()

        # Particles & waves
        self._particles: list = []
        self._waves: list = []
        self._wave_cooldown = 0

        # Smooth colors
        self._current_core = QColor("#00e5ff")
        self._target_core = QColor("#00e5ff")
        self._current_ring = QColor("#0088aa")
        self._target_ring = QColor("#0088aa")
        self._current_ring2 = QColor("#005566")
        self._target_ring2 = QColor("#005566")
        self._current_particle = QColor("#00c8ff")
        self._target_particle = QColor("#00c8ff")

        self.initUI()

        # UDP listener
        self.udp_thread = UdpServerThread()
        self.udp_thread.state_received.connect(self.update_state)
        self.udp_thread.start()

        # 60 fps
        self.timer = QTimer()
        self.timer.timeout.connect(self.animate)
        self.timer.start(16)

    def _save_position(self):
        try:
            cfg = {"x": self.x(), "y": self.y()}
            with open(WIDGET_CONFIG_FILE, "w") as f:
                json.dump(cfg, f)
        except Exception:
            pass

    def _load_position(self):
        try:
            if os.path.exists(WIDGET_CONFIG_FILE):
                with open(WIDGET_CONFIG_FILE, "r") as f:
                    cfg = json.load(f)
                    if "x" in cfg and "y" in cfg:
                        return cfg["x"], cfg["y"]
        except Exception:
            pass
        return None

    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton:
            self._drag_pos = event.globalPos() - self.frameGeometry().topLeft()
            event.accept()

    def mouseMoveEvent(self, event):
        if event.buttons() == Qt.LeftButton and hasattr(self, '_drag_pos'):
            self.move(event.globalPos() - self._drag_pos)
            event.accept()

    def mouseReleaseEvent(self, event):
        if event.button() == Qt.LeftButton:
            self._save_position()
            event.accept()

    def initUI(self):
        self.setWindowFlags(
            Qt.WindowStaysOnTopHint |
            Qt.FramelessWindowHint |
            Qt.Tool
        )
        self.setAttribute(Qt.WA_TranslucentBackground, True)

        screen = QDesktopWidget().screenGeometry()
        size = 180
        pos = self._load_position()
        if pos:
            x, y = pos
        else:
            x = screen.width() - size - 15
            y = screen.height() // 2 - size // 2
        self.setGeometry(x, y, size, size)

    def update_state(self, state, rms):
        if state.startswith("pos:"):
            target = state.split(":", 1)[1].strip().lower()
            screen = QDesktopWidget().screenGeometry()
            sw, sh = screen.width(), screen.height()
            w, h = self.width(), self.height()
            if target in ("top-left", "topleft"):
                self.move(20, 40)
            elif target in ("top-right", "topright"):
                self.move(sw - w - 20, 40)
            elif target in ("bottom-left", "bottomleft"):
                self.move(20, sh - h - 60)
            elif target in ("bottom-right", "bottomright"):
                self.move(sw - w - 20, sh - h - 60)
            elif target in ("center", "middle"):
                self.move(sw // 2 - w // 2, sh // 2 - h // 2)
            elif "," in target:
                try:
                    px, py = map(int, target.split(","))
                    self.move(px, py)
                except Exception:
                    pass
            self._save_position()
            return

        self.state = state
        self._target_rms = min(rms / 3000.0, 1.0)

        colors = STATE_COLORS.get(state, STATE_COLORS["idle"])
        self._target_core = QColor(colors["core"])
        self._target_ring = QColor(colors["ring"])
        self._target_ring2 = QColor(colors["ring2"])
        self._target_particle = QColor(colors["particle"])

        if state == "speaking":
            self._target_glow = 1.0
        elif state == "listening":
            self._target_glow = 0.9
        elif state == "thinking":
            self._target_glow = 0.85
        else:
            self._target_glow = 0.75

    def _lerp_color(self, c, t, factor):
        return QColor(
            int(c.red() + (t.red() - c.red()) * factor),
            int(c.green() + (t.green() - c.green()) * factor),
            int(c.blue() + (t.blue() - c.blue()) * factor),
        )

    # ── ANIMATION TICK ──────────────────────────────────
    def animate(self):
        # Smooth interpolations
        self.rms += (self._target_rms - self.rms) * 0.18
        self._glow += (self._target_glow - self._glow) * 0.08
        self._current_core = self._lerp_color(self._current_core, self._target_core, 0.06)
        self._current_ring = self._lerp_color(self._current_ring, self._target_ring, 0.06)
        self._current_ring2 = self._lerp_color(self._current_ring2, self._target_ring2, 0.06)
        self._current_particle = self._lerp_color(self._current_particle, self._target_particle, 0.06)

        # Phase
        self._phase += 0.035

        # Ring rotations (different speeds per state)
        sp = 2.5 if self.state == "speaking" else (1.8 if self.state == "listening" else 0.6)
        self._ring1_rot += 0.5 * sp
        self._ring2_rot -= 0.35 * sp
        self._ring3_rot += 0.2 * sp

        # Scan sweep
        self._scan_angle += 1.8 * sp

        # Core pulse
        if self.state == "speaking":
            self._core_pulse = 0.12 * math.sin(self._phase * 3.5) + self.rms * 0.18
        elif self.state == "listening":
            self._core_pulse = self.rms * 0.25
        elif self.state == "thinking":
            self._core_pulse = 0.08 * math.sin(self._phase * 2)
        else:
            self._core_pulse = 0.04 * math.sin(self._phase)

        # Spawn particles
        if self.state in ("speaking", "listening") and random.random() < 0.3 + self.rms * 0.5:
            a = random.uniform(0, 360)
            r = random.uniform(0.3, 0.55)
            s = random.uniform(0.4, 1.2) * (1 if random.random() > 0.5 else -1)
            sz = random.uniform(1.0, 2.5)
            al = random.randint(80, 180)
            self._particles.append(Particle(a, r, s, sz, al))
        # Ambient particles (idle)
        elif random.random() < 0.05:
            a = random.uniform(0, 360)
            r = random.uniform(0.4, 0.6)
            s = random.uniform(0.1, 0.4) * (1 if random.random() > 0.5 else -1)
            self._particles.append(Particle(a, r, s, 1.0, 50))

        for p in self._particles:
            p.update()
        self._particles = [p for p in self._particles if p.alive][:70]

        # Energy waves
        self._wave_cooldown -= 1
        if self.state == "speaking" and self._wave_cooldown <= 0 and self.rms > 0.15:
            self._waves.append(EnergyWave(0.95))
            self._wave_cooldown = 12
        elif self.state == "listening" and self._wave_cooldown <= 0 and self.rms > 0.3:
            self._waves.append(EnergyWave(0.85))
            self._wave_cooldown = 20

        for w in self._waves:
            w.update()
        self._waves = [w for w in self._waves if w.alive][:6]

        self.update()

    # ── PAINT ───────────────────────────────────────────
    def paintEvent(self, event):
        try:
            p = QPainter(self)
            p.setRenderHint(QPainter.Antialiasing)

            w, h = self.width(), self.height()
            cx, cy = w / 2, h / 2
            base_r = min(w, h) / 2 * 0.58

            # ── 1. Background glow (two-layer bloom) ──
            for mult, alpha_mult in [(1.6, 0.4), (1.1, 0.7)]:
                glow_grad = QRadialGradient(cx, cy, base_r * mult)
                gc = QColor(self._current_core)
                gc.setAlpha(int(25 * self._glow * alpha_mult))
                glow_grad.setColorAt(0, gc)
                gc.setAlpha(0)
                glow_grad.setColorAt(1, gc)
                p.setBrush(glow_grad)
                p.setPen(Qt.NoPen)
                r = base_r * mult
                p.drawEllipse(QRectF(cx - r, cy - r, r * 2, r * 2))

            # ── 2. Energy waves (expanding rings) ──
            for wave in self._waves:
                wr = base_r * wave.radius
                wc = QColor(self._current_core)
                wc.setAlpha(wave.alpha)
                pen = QPen(wc, wave.width)
                p.setPen(pen)
                p.setBrush(Qt.NoBrush)
                p.drawEllipse(QRectF(cx - wr, cy - wr, wr * 2, wr * 2))

            # ── 3. Outer ring (28 segments, thick) ──
            self._draw_ring(p, cx, cy, base_r * 0.92, self._ring1_rot,
                            28, 2.5, self._current_ring, 0.9)

            # ── 4. Middle ring (20 segments, dashed look) ──
            self._draw_ring(p, cx, cy, base_r * 0.68, self._ring2_rot,
                            20, 1.8, self._current_ring2, 0.75)

            # ── 5. Inner ring (12 segments, thin) ──
            self._draw_ring(p, cx, cy, base_r * 0.45, self._ring3_rot,
                            12, 1.2, self._current_ring, 0.5)

            # ── 7. Particles with trails ──
            for particle in self._particles:
                # Trail
                for ta, tr, talpha in particle.trail:
                    tx = cx + math.cos(math.radians(ta)) * base_r * tr
                    ty = cy + math.sin(math.radians(ta)) * base_r * tr
                    tc = QColor(self._current_particle)
                    tc.setAlpha(max(0, talpha // 3))
                    p.setBrush(tc)
                    p.setPen(Qt.NoPen)
                    p.drawEllipse(QPointF(tx, ty), particle.size * 0.6, particle.size * 0.6)

                # Main dot
                px = cx + math.cos(math.radians(particle.angle)) * base_r * particle.radius
                py = cy + math.sin(math.radians(particle.angle)) * base_r * particle.radius
                pc = QColor(self._current_particle)
                pc.setAlpha(particle.alpha)
                p.setBrush(pc)
                p.setPen(Qt.NoPen)
                p.drawEllipse(QPointF(px, py), particle.size, particle.size)

            # ── 8. Core orb (multi-layer) ──
            core_r = base_r * (0.2 + self._core_pulse)

            # Outer haze
            haze_r = core_r * 2.0
            haze = QRadialGradient(cx, cy, haze_r)
            hc = QColor(self._current_core)
            hc.setAlpha(int(35 * self._glow))
            haze.setColorAt(0, hc)
            hc.setAlpha(0)
            haze.setColorAt(1, hc)
            p.setBrush(haze)
            p.setPen(Qt.NoPen)
            p.drawEllipse(QRectF(cx - haze_r, cy - haze_r, haze_r * 2, haze_r * 2))

            # Main core gradient
            core_grad = QRadialGradient(cx, cy, core_r)
            cc = QColor(self._current_core)
            cc.setAlpha(240)
            core_grad.setColorAt(0, cc)
            cc.setAlpha(100)
            core_grad.setColorAt(0.6, cc)
            cc.setAlpha(0)
            core_grad.setColorAt(1, cc)
            p.setBrush(core_grad)
            p.drawEllipse(QRectF(cx - core_r, cy - core_r, core_r * 2, core_r * 2))

            # Inner bright center
            ir = core_r * 0.4
            ig = QRadialGradient(cx, cy, ir)
            ig.setColorAt(0, QColor(255, 255, 255, 200))
            bright = QColor(self._current_core)
            bright.setAlpha(180)
            ig.setColorAt(0.5, bright)
            bright.setAlpha(0)
            ig.setColorAt(1, bright)
            p.setBrush(ig)
            p.drawEllipse(QRectF(cx - ir, cy - ir, ir * 2, ir * 2))

            # Specular highlight (tiny white dot offset)
            spec_r = ir * 0.25
            spec_x = cx - core_r * 0.15
            spec_y = cy - core_r * 0.15
            sg = QRadialGradient(spec_x, spec_y, spec_r)
            sg.setColorAt(0, QColor(255, 255, 255, 160))
            sg.setColorAt(1, QColor(255, 255, 255, 0))
            p.setBrush(sg)
            p.drawEllipse(QRectF(spec_x - spec_r, spec_y - spec_r, spec_r * 2, spec_r * 2))

            # ── 9. HUD state label ──
            font = QFont("Consolas", 7)
            font.setBold(True)
            p.setFont(font)
            label_color = QColor(self._current_core)
            label_color.setAlpha(int(140 * self._glow))
            p.setPen(label_color)
            label = self.state.upper()
            p.drawText(QRectF(0, h * 0.82, w, 14), Qt.AlignCenter, label)

            p.end()
        except Exception:
            pass

    def _draw_ring(self, painter, cx, cy, radius, rotation,
                   segments, width, color, glow_mult):
        """Draw a segmented ring with per-segment brightness variation."""
        gap = 5
        seg_angle = (360 / segments) - gap
        reactive_w = width + self.rms * 2.0

        for i in range(segments):
            angle = rotation + i * (360 / segments)
            rad = math.radians(angle)
            # Per-segment shimmer
            brightness = 0.3 + 0.7 * abs(math.sin(rad + self._phase * 2.5))
            c = QColor(color)
            c.setAlpha(int(200 * brightness * self._glow * glow_mult))
            pen = QPen(c, reactive_w)
            pen.setCapStyle(Qt.RoundCap)
            painter.setPen(pen)
            painter.setBrush(Qt.NoBrush)
            rect = QRectF(cx - radius, cy - radius, radius * 2, radius * 2)
            painter.drawArc(rect, int(angle * 16), int(seg_angle * 16))


if __name__ == '__main__':
    app = QApplication(sys.argv)
    ex = CyberpunkReactorWidget()
    ex.show()
    sys.exit(app.exec())
