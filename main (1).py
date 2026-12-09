import math
import random
import sys

from PyQt6.QtWidgets import (
    QApplication,
    QMainWindow,
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QFormLayout,
    QGroupBox,
    QLineEdit,
    QComboBox,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QHeaderView,
    QMessageBox,
    QAbstractItemView,
    QLabel,
    QFrame,
    QProgressBar,
)
from PyQt6.QtCore import Qt, QTimer, QElapsedTimer, QRectF, QPointF
from PyQt6.QtGui import (
    QColor,
    QFont,
    QGuiApplication,
    QLinearGradient,
    QPainter,
    QPainterPath,
    QPen,
    QRadialGradient,
)

from models import LaundryOrder, ServiceFactory
from database import DatabaseManager


# ======================================================================
# Theme palette
# ======================================================================
ICE_BLUE = "#F0F7FF"
CARD_WHITE = "#FFFFFF"
CARD_BORDER = "#CBE3FA"
NAVY = "#1B365D"
AQUA = "#00A8E8"
TEAL = "#2EC4B6"
CORAL = "#FF6B6B"
SLATE = "#64748B"


# ======================================================================
# Animated washing machine splash screen
# ======================================================================
class WashingMachineSplash(QWidget):
    """Frameless, centered splash card with a QPainter-drawn washing machine.

    The animation runs on a ~60 FPS timer. The splash itself does not open the
    main window; ``main()`` schedules that with ``QTimer.singleShot(3000, ...)``.
    """

    DURATION_MS = 3000
    FRAME_MS = 16  # ~60 FPS

    # Door geometry (pixels, relative to the door centre)
    R_OUT = 106    # outer chrome ring
    R_RING = 90    # inner bevel ring
    R_GLASS = 80   # glass / drum opening

    # kind, colour, size, phase offset, orbit radius
    CLOTHES = [
        ("shirt", "#FF6B6B", 34, 0.0, 38),
        ("towel", "#FFC24B", 30, 1.3, 26),
        ("shirt", "#8E7CFF", 30, 2.5, 42),
        ("sock", "#2EC4B6", 28, 3.8, 30),
        ("towel", "#FF8FB1", 28, 5.0, 40),
    ]

    STATUS_STEPS = [
        (0.35, "Loading fresh orders"),
        (0.70, "Sorting the laundry"),
        (1.01, "Almost spotless"),
    ]

    def __init__(self) -> None:
        super().__init__()
        self.setWindowFlags(
            Qt.WindowType.FramelessWindowHint
            | Qt.WindowType.WindowStaysOnTopHint
            | Qt.WindowType.SplashScreen
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setFixedSize(540, 600)

        self._rng = random.Random(11)
        self._t = 0.0
        self._last_t = 0.0
        self._bubbles = [
            {
                "x0": self._rng.uniform(-60, 60),
                "y": self._rng.uniform(-60, 70),
                "r": self._rng.uniform(3, 8),
                "vy": self._rng.uniform(14, 34),
                "ph": self._rng.uniform(0, math.tau),
            }
            for _ in range(14)
        ]

        self._build_labels()

        self._clock = QElapsedTimer()
        self._timer = QTimer(self)
        self._timer.setTimerType(Qt.TimerType.PreciseTimer)
        self._timer.setInterval(self.FRAME_MS)
        self._timer.timeout.connect(self._tick)

    # ------------------------------------------------------------------
    # Setup
    # ------------------------------------------------------------------
    def _build_labels(self) -> None:
        layout = QVBoxLayout(self)
        layout.setContentsMargins(46, 0, 46, 44)
        layout.setSpacing(8)
        layout.addSpacing(408)  # room for the painted machine

        self.title_label = QLabel("Laundry Service Management System")
        self.title_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.title_label.setWordWrap(True)
        self.title_label.setStyleSheet(
            f"background: transparent; color: {NAVY}; font-size: 20px; font-weight: bold;"
        )

        self.status_label = QLabel("Loading fresh orders")
        self.status_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.status_label.setStyleSheet(
            f"background: transparent; color: {AQUA}; font-size: 14px; font-weight: 600;"
        )

        self.progress = QProgressBar()
        self.progress.setRange(0, 100)
        self.progress.setTextVisible(False)
        self.progress.setFixedHeight(8)
        self.progress.setStyleSheet(
            f"""
            QProgressBar {{ background: #DCEBFA; border: none; border-radius: 4px; }}
            QProgressBar::chunk {{
                border-radius: 4px;
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
                                            stop:0 {AQUA}, stop:1 {TEAL});
            }}
            """
        )

        layout.addWidget(self.title_label)
        layout.addWidget(self.status_label)
        layout.addSpacing(6)
        layout.addWidget(self.progress)
        layout.addStretch()

    # ------------------------------------------------------------------
    # Lifecycle
    # ------------------------------------------------------------------
    def start(self) -> None:
        screen = QGuiApplication.primaryScreen()
        if screen is not None:
            geo = self.frameGeometry()
            geo.moveCenter(screen.availableGeometry().center())
            self.move(geo.topLeft())
        self.show()
        self._clock.start()
        self._timer.start()

    def finish(self) -> None:
        self._timer.stop()
        self.close()

    def _tick(self) -> None:
        elapsed_ms = self._clock.elapsed()
        self._t = elapsed_ms / 1000.0
        dt = max(0.0, self._t - self._last_t)
        self._last_t = self._t

        # Bubbles rise and re-spawn at the bottom of the drum
        for b in self._bubbles:
            b["y"] -= b["vy"] * dt
            if b["y"] < -self.R_GLASS + 8:
                b["y"] = self.R_GLASS - 10
                b["x0"] = self._rng.uniform(-60, 60)

        progress = min(1.0, elapsed_ms / self.DURATION_MS)
        self.progress.setValue(int(progress * 100))

        message = self.STATUS_STEPS[-1][1]
        for limit, text in self.STATUS_STEPS:
            if progress < limit:
                message = text
                break
        dots = int(self._t * 3) % 4
        # Non-breaking spaces keep the centered text from jittering as dots change
        self.status_label.setText(message + "." * dots + "\u00A0" * (3 - dots))

        self.update()

    # ------------------------------------------------------------------
    # Painting
    # ------------------------------------------------------------------
    def paintEvent(self, event) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.setRenderHint(QPainter.RenderHint.TextAntialiasing)

        card = QRectF(self.rect()).adjusted(18, 18, -18, -18)
        self._draw_card(p, card)
        self._draw_machine(p, card)
        p.end()

    def _draw_card(self, p: QPainter, card: QRectF) -> None:
        # Soft layered drop shadow
        p.setPen(Qt.PenStyle.NoPen)
        for i in range(1, 11):
            p.setBrush(QColor(27, 54, 93, 6))
            p.drawRoundedRect(card.adjusted(-i, -i + 4, i, i + 4), 28 + i, 28 + i)

        grad = QLinearGradient(card.topLeft(), card.bottomLeft())
        grad.setColorAt(0.0, QColor("#E3F1FF"))
        grad.setColorAt(0.65, QColor(CARD_WHITE))
        grad.setColorAt(1.0, QColor(CARD_WHITE))
        p.setBrush(grad)
        p.setPen(QPen(QColor(CARD_BORDER), 2))
        p.drawRoundedRect(card, 28, 28)

    def _draw_machine(self, p: QPainter, card: QRectF) -> None:
        t = self._t
        cx = card.center().x()
        body = QRectF(cx - 150, card.top() + 28, 300, 330)

        p.save()
        # Subtle vibration while the drum spins
        p.translate(0.9 * math.sin(t * 38), 0.6 * math.cos(t * 45))

        # Feet
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor("#9FB8D0"))
        p.drawRoundedRect(QRectF(body.left() + 30, body.bottom() - 4, 46, 14), 5, 5)
        p.drawRoundedRect(QRectF(body.right() - 76, body.bottom() - 4, 46, 14), 5, 5)

        # Body
        body_grad = QLinearGradient(body.topLeft(), body.bottomRight())
        body_grad.setColorAt(0.0, QColor("#FFFFFF"))
        body_grad.setColorAt(1.0, QColor("#DCEBFA"))
        p.setBrush(body_grad)
        p.setPen(QPen(QColor("#B2D1EE"), 2))
        p.drawRoundedRect(body, 26, 26)

        # Control panel divider
        p.setPen(QPen(QColor(CARD_BORDER), 2))
        p.drawLine(
            QPointF(body.left() + 6, body.top() + 62),
            QPointF(body.right() - 6, body.top() + 62),
        )

        self._draw_control_panel(p, body, t)
        door_center = QPointF(body.center().x(), body.top() + 62 + (body.height() - 62) / 2 - 8)
        self._draw_door(p, door_center, t)
        p.restore()

    def _draw_control_panel(self, p: QPainter, body: QRectF, t: float) -> None:
        y = body.top() + 31

        # Detergent drawer
        drawer = QRectF(body.left() + 24, y - 14, 84, 28)
        p.setBrush(QColor("#DCEBFA"))
        p.setPen(QPen(QColor("#B2D1EE"), 1.5))
        p.drawRoundedRect(drawer, 8, 8)
        p.setBrush(QColor("#B3CBE3"))
        p.setPen(Qt.PenStyle.NoPen)
        p.drawRoundedRect(QRectF(drawer.center().x() - 18, drawer.center().y() - 3, 36, 6), 3, 3)

        # LEDs (gentle pulse)
        pulse = 0.5 + 0.5 * math.sin(t * 5)
        for i, col in enumerate(("#00A8E8", "#2EC4B6")):
            led = QColor(col)
            led.setAlpha(int(120 + 135 * (pulse if i == 0 else 1 - pulse)))
            p.setBrush(led)
            p.drawEllipse(QPointF(body.right() - 100 + i * 18, y), 5, 5)

        # Dial knob with a slowly turning indicator
        knob_c = QPointF(body.right() - 46, y)
        knob_grad = QRadialGradient(knob_c.x() - 4, knob_c.y() - 4, 22)
        knob_grad.setColorAt(0.0, QColor("#4A6FA5"))
        knob_grad.setColorAt(1.0, QColor(NAVY))
        p.setBrush(knob_grad)
        p.setPen(QPen(QColor("#12274A"), 1.5))
        p.drawEllipse(knob_c, 17, 17)
        ang = t * 1.2
        p.setPen(QPen(QColor("#FFFFFF"), 2.5, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
        p.drawLine(
            knob_c,
            QPointF(knob_c.x() + 11 * math.cos(ang), knob_c.y() + 11 * math.sin(ang)),
        )

    def _draw_door(self, p: QPainter, center: QPointF, t: float) -> None:
        r_out, r_ring, r_glass = self.R_OUT, self.R_RING, self.R_GLASS

        p.save()
        p.translate(center)

        # Outer chrome ring
        g = QLinearGradient(-r_out, -r_out, r_out, r_out)
        g.setColorAt(0.0, QColor("#F6FAFE"))
        g.setColorAt(1.0, QColor("#A9BFD5"))
        p.setBrush(g)
        p.setPen(QPen(QColor("#8FA9C2"), 2))
        p.drawEllipse(QPointF(0, 0), r_out, r_out)

        # Inner bevel
        g2 = QLinearGradient(-r_ring, -r_ring, r_ring, r_ring)
        g2.setColorAt(0.0, QColor("#9FB6CC"))
        g2.setColorAt(1.0, QColor("#EAF1F8"))
        p.setBrush(g2)
        p.setPen(QPen(QColor("#8FA9C2"), 1.5))
        p.drawEllipse(QPointF(0, 0), r_ring, r_ring)

        # ---- Glass interior (clipped) ----
        clip = QPainterPath()
        clip.addEllipse(QPointF(0, 0), r_glass, r_glass)
        p.save()
        p.setClipPath(clip)

        bg = QRadialGradient(0, -10, r_glass)
        bg.setColorAt(0.0, QColor("#EAF7FF"))
        bg.setColorAt(1.0, QColor("#A6D6F6"))
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(bg)
        p.drawEllipse(QPointF(0, 0), r_glass, r_glass)

        drum_angle = t * 2.6  # radians, drum rotation

        # Drum perforations + paddles rotate with the drum
        p.save()
        p.rotate(math.degrees(drum_angle))
        p.setBrush(QColor(255, 255, 255, 150))
        for i in range(18):
            a = i * math.tau / 18
            p.drawEllipse(QPointF(68 * math.cos(a), 68 * math.sin(a)), 2.6, 2.6)
        p.setBrush(QColor(255, 255, 255, 175))
        p.setPen(QPen(QColor(120, 170, 215, 200), 1.5))
        for k in range(3):
            p.save()
            p.rotate(k * 120)
            p.drawRoundedRect(QRectF(-7, -r_glass + 2, 14, 30), 5, 5)
            p.restore()
        p.restore()

        # Tumbling clothes
        for kind, color, size, phase, orbit in self.CLOTHES:
            theta = phase + drum_angle * 0.55
            r = orbit + 6 * math.sin(t * 1.7 + phase)
            x = r * math.cos(theta)
            y = r * math.sin(theta) * 0.92 + 10
            p.save()
            p.translate(x, y)
            p.rotate(math.degrees(theta) + 14 * math.sin(t * 3 + phase))
            p.setBrush(QColor(color))
            p.setPen(QPen(QColor(255, 255, 255, 210), 1.5))
            self._draw_cloth(p, kind, size)
            p.restore()

        # Water (two translucent wave layers) and foam
        level = 20 + 3 * math.sin(t * 2.2)
        self._draw_wave(p, t, level, 5.0, 3.0, QColor(58, 184, 240, 120))
        self._draw_wave(p, t, level + 5, 4.0, -2.4, QColor(0, 168, 232, 110))

        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor(255, 255, 255, 210))
        k = math.tau / 90
        for x in range(-r_glass, r_glass, 13):
            y = level + 5.0 * math.sin(k * x + t * 3.0) - 2
            fr = 4 + 2 * math.sin(x * 0.3 + t * 4)
            p.drawEllipse(QPointF(x, y), fr, fr)

        # Soap bubbles
        for b in self._bubbles:
            bx = b["x0"] + 4 * math.sin(t * 2 + b["ph"])
            by = b["y"]
            br = b["r"]
            p.setPen(QPen(QColor(255, 255, 255, 220), 1.2))
            p.setBrush(QColor(255, 255, 255, 70))
            p.drawEllipse(QPointF(bx, by), br, br)
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(QColor(255, 255, 255, 230))
            p.drawEllipse(QPointF(bx - br * 0.35, by - br * 0.35), br * 0.22, br * 0.22)

        p.restore()  # end clip

        # Glass rim + highlights
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.setPen(QPen(QColor("#6F93B5"), 3))
        p.drawEllipse(QPointF(0, 0), r_glass, r_glass)
        p.setPen(QPen(QColor(255, 255, 255, 175), 7, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
        p.drawArc(QRectF(-62, -62, 124, 124), 110 * 16, 50 * 16)
        p.setPen(QPen(QColor(255, 255, 255, 140), 4, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
        p.drawArc(QRectF(-62, -62, 124, 124), 168 * 16, 12 * 16)

        # Door handle
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor("#7F9DB8"))
        p.drawRoundedRect(QRectF(r_out - 8, -16, 12, 32), 5, 5)

        p.restore()

    def _draw_wave(self, p: QPainter, t: float, level: float, amp: float, speed: float, color: QColor) -> None:
        r = self.R_GLASS
        k = math.tau / 90
        path = QPainterPath()
        path.moveTo(-r, level + amp * math.sin(k * -r + t * speed))
        for x in range(-r, r + 1, 4):
            path.lineTo(x, level + amp * math.sin(k * x + t * speed))
        path.lineTo(r, r)
        path.lineTo(-r, r)
        path.closeSubpath()
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(color)
        p.drawPath(path)

    def _draw_cloth(self, p: QPainter, kind: str, s: float) -> None:
        if kind == "shirt":
            pts = [
                (-0.30, -0.50), (-0.12, -0.50), (0.0, -0.38), (0.12, -0.50), (0.30, -0.50),
                (0.62, -0.22), (0.46, -0.02), (0.30, -0.14), (0.30, 0.50), (-0.30, 0.50),
                (-0.30, -0.14), (-0.46, -0.02), (-0.62, -0.22),
            ]
        elif kind == "sock":
            pts = [
                (-0.20, -0.50), (0.20, -0.50), (0.20, 0.08), (0.50, 0.08),
                (0.50, 0.50), (-0.20, 0.50),
            ]
        else:  # towel
            p.drawRoundedRect(QRectF(-0.5 * s, -0.35 * s, s, 0.7 * s), 4, 4)
            p.setPen(QPen(QColor(255, 255, 255, 190), 2))
            p.drawLine(QPointF(-0.5 * s, -0.12 * s), QPointF(0.5 * s, -0.12 * s))
            p.drawLine(QPointF(-0.5 * s, 0.12 * s), QPointF(0.5 * s, 0.12 * s))
            return

        path = QPainterPath(QPointF(pts[0][0] * s, pts[0][1] * s))
        for x, y in pts[1:]:
            path.lineTo(x * s, y * s)
        path.closeSubpath()
        p.drawPath(path)


# ======================================================================
# Small painted logo used in the main window header
# ======================================================================
class LogoBadge(QWidget):
    """Mini washing-machine door icon drawn with QPainter."""

    def __init__(self, size: int = 52) -> None:
        super().__init__()
        self.setFixedSize(size, size)

    def paintEvent(self, event) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        rect = QRectF(self.rect()).adjusted(1, 1, -1, -1)

        grad = QLinearGradient(rect.topLeft(), rect.bottomRight())
        grad.setColorAt(0.0, QColor(AQUA))
        grad.setColorAt(1.0, QColor(TEAL))
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(grad)
        p.drawRoundedRect(rect, 14, 14)

        c = rect.center()
        p.setBrush(QColor(255, 255, 255, 235))
        p.drawEllipse(c, 17, 17)
        p.setBrush(QColor("#9ED3F7"))
        p.drawEllipse(c, 12.5, 12.5)

        wave = QPainterPath()
        wave.moveTo(c.x() - 12.5, c.y() + 2)
        for i in range(0, 26):
            x = c.x() - 12.5 + i
            wave.lineTo(x, c.y() + 2 + 2.2 * math.sin(i * 0.5))
        wave.lineTo(c.x() + 12.5, c.y() + 8)
        wave.lineTo(c.x() - 12.5, c.y() + 8)
        wave.closeSubpath()
        clip = QPainterPath()
        clip.addEllipse(c, 12.5, 12.5)
        p.setClipPath(clip)
        p.setBrush(QColor(255, 255, 255, 230))
        p.drawPath(wave)
        p.end()


# ======================================================================
# Application stylesheet
# ======================================================================
APP_STYLESHEET = f"""
QMainWindow {{
    background-color: {ICE_BLUE};
}}
QWidget#centralWidget {{
    background-color: {ICE_BLUE};
}}

/* ---------- Header banner ---------- */
QFrame#headerBanner {{
    background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
                                stop:0 {NAVY}, stop:1 #25598C);
    border-radius: 16px;
}}
QLabel#headerTitle {{
    background: transparent;
    color: #FFFFFF;
    font-size: 22px;
    font-weight: bold;
}}
QLabel#headerSubtitle {{
    background: transparent;
    color: #BFDFFB;
    font-size: 13px;
    font-weight: normal;
}}
QLabel#countBadge {{
    background-color: rgba(255, 255, 255, 38);
    color: #FFFFFF;
    border: 1px solid rgba(255, 255, 255, 70);
    border-radius: 14px;
    padding: 6px 16px;
    font-size: 13px;
    font-weight: bold;
}}

/* ---------- Cards ---------- */
QGroupBox {{
    background-color: {CARD_WHITE};
    border: 1px solid {CARD_BORDER};
    border-radius: 14px;
    margin-top: 0px;
    padding-top: 40px;
    padding-left: 12px;
    padding-right: 12px;
    padding-bottom: 12px;
    color: {NAVY};
    font-size: 15px;
    font-weight: bold;
}}
QGroupBox::title {{
    subcontrol-origin: padding;
    subcontrol-position: top left;
    padding: 12px 16px;
    color: {NAVY};
}}

/* ---------- Form controls ---------- */
QLabel {{
    background: transparent;
    color: {NAVY};
    font-size: 13px;
    font-weight: normal;
}}
QLabel#orderIdLabel {{
    color: {AQUA};
    font-weight: bold;
}}
QLabel#priceLabel {{
    color: #0A7EA8;
    font-size: 18px;
    font-weight: bold;
}}
QLineEdit, QComboBox {{
    background-color: {CARD_WHITE};
    color: {NAVY};
    border: 1px solid {CARD_BORDER};
    border-radius: 8px;
    padding: 7px 10px;
    font-size: 13px;
    font-weight: normal;
    selection-background-color: {AQUA};
    selection-color: #FFFFFF;
}}
QLineEdit:hover, QComboBox:hover {{
    border: 1px solid #8CC8F2;
}}
QLineEdit:focus, QComboBox:focus {{
    border: 2px solid {AQUA};
    padding: 6px 9px;
}}
QComboBox QAbstractItemView {{
    background-color: {CARD_WHITE};
    color: {NAVY};
    border: 1px solid {CARD_BORDER};
    selection-background-color: {AQUA};
    selection-color: #FFFFFF;
    outline: 0;
}}

/* ---------- Buttons ---------- */
QPushButton {{
    background-color: {AQUA};
    color: #FFFFFF;
    border: none;
    border-radius: 10px;
    padding: 10px 16px;
    min-width: 70px;
    font-size: 13px;
    font-weight: 600;
}}
QPushButton:hover {{ background-color: #0095CF; }}
QPushButton:pressed {{ background-color: #007FB3; }}
QPushButton:disabled {{
    background-color: #DCE9F5;
    color: #93A9BF;
}}

QPushButton#createBtn {{ background-color: {AQUA}; }}
QPushButton#createBtn:hover {{ background-color: #0095CF; }}
QPushButton#createBtn:pressed {{ background-color: #007FB3; }}

QPushButton#updateBtn {{ background-color: {TEAL}; }}
QPushButton#updateBtn:hover {{ background-color: #25A99D; }}
QPushButton#updateBtn:pressed {{ background-color: #1D8F85; }}

QPushButton#deleteBtn {{ background-color: {CORAL}; }}
QPushButton#deleteBtn:hover {{ background-color: #F25555; }}
QPushButton#deleteBtn:pressed {{ background-color: #D94545; }}

QPushButton#clearBtn {{ background-color: {SLATE}; }}
QPushButton#clearBtn:hover {{ background-color: #526072; }}
QPushButton#clearBtn:pressed {{ background-color: #435061; }}

QPushButton#createBtn:disabled,
QPushButton#updateBtn:disabled,
QPushButton#deleteBtn:disabled,
QPushButton#clearBtn:disabled {{
    background-color: #DCE9F5;
    color: #93A9BF;
}}

/* ---------- Table ---------- */
QTableWidget {{
    background-color: {CARD_WHITE};
    alternate-background-color: #EAF4FF;
    color: {NAVY};
    border: 1px solid {CARD_BORDER};
    border-radius: 10px;
    gridline-color: transparent;
    font-size: 13px;
    font-weight: normal;
    selection-background-color: {AQUA};
    selection-color: #FFFFFF;
}}
QTableWidget::item {{
    padding: 6px 8px;
    border: none;
}}
QTableWidget::item:hover {{
    background-color: #D6EBFF;
}}
QTableWidget::item:selected {{
    background-color: {AQUA};
    color: #FFFFFF;
}}
QHeaderView {{
    background-color: {NAVY};
    border: none;
}}
QHeaderView::section {{
    background-color: {NAVY};
    color: #FFFFFF;
    padding: 10px 8px;
    border: none;
    font-size: 13px;
    font-weight: bold;
}}
QHeaderView::section:first {{
    border-top-left-radius: 9px;
}}
QHeaderView::section:last {{
    border-top-right-radius: 9px;
}}

/* ---------- Message boxes ---------- */
QMessageBox {{
    background-color: {CARD_WHITE};
}}
QMessageBox QLabel {{
    color: {NAVY};
    font-size: 13px;
}}
"""


# ======================================================================
# Main window
# ======================================================================
class LaundryAppWindow(QMainWindow):
    """Main PyQt6 GUI window integrating OOP models and SQLite persistence."""

    def __init__(self):
        super().__init__()
        self.db = DatabaseManager("laundry_service.db")
        self.selected_order_id: int | None = None

        self.setWindowTitle("Laundry Service Management System")
        self.resize(980, 620)
        self.setStyleSheet(APP_STYLESHEET)

        self._setup_ui()
        self._connect_signals()
        self.load_orders_table()

    def _build_header(self) -> QFrame:
        """Themed banner with logo, title, subtitle and an order counter."""
        banner = QFrame()
        banner.setObjectName("headerBanner")

        layout = QHBoxLayout(banner)
        layout.setContentsMargins(22, 16, 22, 16)
        layout.setSpacing(16)

        text_col = QVBoxLayout()
        text_col.setSpacing(2)
        title = QLabel("Laundry Service Management")
        title.setObjectName("headerTitle")
        subtitle = QLabel("Create, track and update customer laundry orders in one place")
        subtitle.setObjectName("headerSubtitle")
        text_col.addWidget(title)
        text_col.addWidget(subtitle)

        self.count_badge = QLabel("0 orders")
        self.count_badge.setObjectName("countBadge")

        layout.addWidget(LogoBadge())
        layout.addLayout(text_col)
        layout.addStretch()
        layout.addWidget(self.count_badge)
        return banner

    def _setup_ui(self) -> None:
        """Initialize layouts, input controls, buttons, and data table."""
        central_widget = QWidget()
        central_widget.setObjectName("centralWidget")
        self.setCentralWidget(central_widget)

        root_layout = QVBoxLayout(central_widget)
        root_layout.setContentsMargins(18, 18, 18, 18)
        root_layout.setSpacing(14)
        root_layout.addWidget(self._build_header())

        main_layout = QHBoxLayout()
        main_layout.setSpacing(14)
        root_layout.addLayout(main_layout, 1)

        # --- Left Panel: Order Entry & Edit Form ---
        form_group = QGroupBox("Order Details")
        form_group.setFixedWidth(320)
        form_layout = QVBoxLayout(form_group)

        fields_layout = QFormLayout()
        fields_layout.setVerticalSpacing(12)
        fields_layout.setHorizontalSpacing(12)

        self.order_id_label = QLabel("New Order")
        self.order_id_label.setObjectName("orderIdLabel")

        self.customer_input = QLineEdit()
        self.customer_input.setPlaceholderText("e.g., Juan Dela Cruz")

        self.service_combo = QComboBox()
        self.service_combo.addItems(ServiceFactory.available_services())

        self.weight_input = QLineEdit()
        self.weight_input.setPlaceholderText("e.g., 3.5")

        self.status_combo = QComboBox()
        self.status_combo.addItems(LaundryOrder.VALID_STATUSES)

        self.price_preview_label = QLabel("₱0.00")
        self.price_preview_label.setObjectName("priceLabel")

        fields_layout.addRow("Order ID:", self.order_id_label)
        fields_layout.addRow("Customer Name:", self.customer_input)
        fields_layout.addRow("Service Type:", self.service_combo)
        fields_layout.addRow("Weight (kg):", self.weight_input)
        fields_layout.addRow("Order Status:", self.status_combo)
        fields_layout.addRow("Estimated Total:", self.price_preview_label)

        form_layout.addLayout(fields_layout)
        form_layout.addStretch()

        # Action Buttons
        self.add_btn = QPushButton("Create Order")
        self.update_btn = QPushButton("Update Selected")
        self.delete_btn = QPushButton("Delete Selected")
        self.clear_btn = QPushButton("Clear Form")

        self.add_btn.setObjectName("createBtn")
        self.update_btn.setObjectName("updateBtn")
        self.delete_btn.setObjectName("deleteBtn")
        self.clear_btn.setObjectName("clearBtn")

        for btn in (self.add_btn, self.update_btn, self.delete_btn, self.clear_btn):
            btn.setCursor(Qt.CursorShape.PointingHandCursor)

        self.update_btn.setEnabled(False)
        self.delete_btn.setEnabled(False)

        form_layout.addWidget(self.add_btn)
        form_layout.addWidget(self.update_btn)
        form_layout.addWidget(self.delete_btn)
        form_layout.addWidget(self.clear_btn)

        # --- Right Panel: Orders Table ---
        table_group = QGroupBox("Active Laundry Orders")
        table_layout = QVBoxLayout(table_group)

        self.orders_table = QTableWidget()
        self.orders_table.setColumnCount(6)
        self.orders_table.setHorizontalHeaderLabels(
            ["ID", "Customer Name", "Service Type", "Weight (kg)", "Status", "Total Price"]
        )
        self.orders_table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.orders_table.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.orders_table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.orders_table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.orders_table.verticalHeader().setVisible(False)
        self.orders_table.verticalHeader().setDefaultSectionSize(38)
        self.orders_table.setAlternatingRowColors(True)
        self.orders_table.setShowGrid(False)
        self.orders_table.setFrameShape(QFrame.Shape.NoFrame)

        table_layout.addWidget(self.orders_table)

        main_layout.addWidget(form_group)
        main_layout.addWidget(table_group, 1)

    def _connect_signals(self) -> None:
        """Connect PyQt widget signals to slot handler methods."""
        self.add_btn.clicked.connect(self.handle_create_order)
        self.update_btn.clicked.connect(self.handle_update_order)
        self.delete_btn.clicked.connect(self.handle_delete_order)
        self.clear_btn.clicked.connect(self.reset_form)

        # Live price calculation preview when weight or service changes
        self.weight_input.textChanged.connect(self.update_price_preview)
        self.service_combo.currentTextChanged.connect(self.update_price_preview)

        # Populate form when a table row is clicked
        self.orders_table.itemSelectionChanged.connect(self.handle_row_selected)

    def update_price_preview(self) -> None:
        """Calculate and display estimated price dynamically using polymorphic service classes."""
        try:
            weight = float(self.weight_input.text().strip())
            if weight <= 0:
                self.price_preview_label.setText("₱0.00")
                return
            service = ServiceFactory.get_service(self.service_combo.currentText())
            total = service.calculate_price(weight)
            self.price_preview_label.setText(f"₱{total:,.2f}")
        except ValueError:
            self.price_preview_label.setText("₱0.00")

    def _parse_and_validate_weight(self) -> float:
        """Validate numeric weight input from QLineEdit."""
        raw_weight = self.weight_input.text().strip()
        if not raw_weight:
            raise ValueError("Weight field cannot be empty.")
        try:
            weight = float(raw_weight)
        except ValueError:
            raise ValueError("Weight must be a valid numeric value (e.g., 3.5).")
        if weight <= 0:
            raise ValueError("Weight must be greater than 0 kg.")
        return weight

    def handle_create_order(self) -> None:
        """Slot: Validate inputs, instantiate LaundryOrder, and insert into SQLite."""
        try:
            weight = self._parse_and_validate_weight()
            order = LaundryOrder(
                customer_name=self.customer_input.text(),
                service_type=self.service_combo.currentText(),
                weight_kg=weight,
                status=self.status_combo.currentText(),
            )
            new_id = self.db.create_order(order)
            self.load_orders_table()
            self.reset_form()
            QMessageBox.information(
                self,
                "Order Created",
                f"Order #{new_id} for {order.customer_name} saved successfully!\nTotal: ₱{order.total_price:,.2f}",
            )
        except (ValueError, RuntimeError) as err:
            QMessageBox.warning(self, "Validation / Input Error", str(err))

    def handle_update_order(self) -> None:
        """Slot: Update the selected LaundryOrder and persist changes to SQLite."""
        if self.selected_order_id is None:
            return

        try:
            weight = self._parse_and_validate_weight()
            updated_order = LaundryOrder(
                order_id=self.selected_order_id,
                customer_name=self.customer_input.text(),
                service_type=self.service_combo.currentText(),
                weight_kg=weight,
                status=self.status_combo.currentText(),
            )
            if self.db.update_order(updated_order):
                self.load_orders_table()
                self.reset_form()
                QMessageBox.information(
                    self,
                    "Order Updated",
                    f"Order #{updated_order.order_id} updated successfully!",
                )
        except (ValueError, RuntimeError) as err:
            QMessageBox.warning(self, "Update Error", str(err))

    def handle_delete_order(self) -> None:
        """Slot: Confirm deletion and remove the selected order from SQLite."""
        if self.selected_order_id is None:
            return

        reply = QMessageBox.question(
            self,
            "Confirm Delete",
            f"Are you sure you want to permanently delete Order #{self.selected_order_id}?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
        )

        if reply == QMessageBox.StandardButton.Yes:
            try:
                if self.db.delete_order(self.selected_order_id):
                    deleted_id = self.selected_order_id
                    self.load_orders_table()
                    self.reset_form()
                    QMessageBox.information(
                        self, "Order Deleted", f"Order #{deleted_id} has been deleted."
                    )
            except RuntimeError as err:
                QMessageBox.critical(self, "Database Error", str(err))

    def handle_row_selected(self) -> None:
        """Slot: Load clicked QTableWidget row data into the form controls."""
        selected_rows = self.orders_table.selectionModel().selectedRows()
        if not selected_rows:
            return

        row = selected_rows[0].row()
        self.selected_order_id = int(self.orders_table.item(row, 0).text())
        self.order_id_label.setText(f"#{self.selected_order_id}")
        self.customer_input.setText(self.orders_table.item(row, 1).text())
        self.service_combo.setCurrentText(self.orders_table.item(row, 2).text())
        self.weight_input.setText(self.orders_table.item(row, 3).text())
        self.status_combo.setCurrentText(self.orders_table.item(row, 4).text())

        self.add_btn.setEnabled(False)
        self.update_btn.setEnabled(True)
        self.delete_btn.setEnabled(True)

    def load_orders_table(self) -> None:
        """Retrieve all records from SQLite and populate the QTableWidget."""
        try:
            orders = self.db.get_all_orders()
            self.orders_table.setRowCount(len(orders))
            self.count_badge.setText(f"{len(orders)} order{'s' if len(orders) != 1 else ''}")

            for row_idx, order in enumerate(orders):
                id_item = QTableWidgetItem(str(order.order_id))
                id_item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)

                weight_item = QTableWidgetItem(f"{order.weight_kg:.2f}")
                weight_item.setTextAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)

                price_item = QTableWidgetItem(f"₱{order.total_price:,.2f}")
                price_item.setTextAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)

                self.orders_table.setItem(row_idx, 0, id_item)
                self.orders_table.setItem(row_idx, 1, QTableWidgetItem(order.customer_name))
                self.orders_table.setItem(row_idx, 2, QTableWidgetItem(order.service_type))
                self.orders_table.setItem(row_idx, 3, weight_item)
                self.orders_table.setItem(row_idx, 4, QTableWidgetItem(order.status))
                self.orders_table.setItem(row_idx, 5, price_item)
        except RuntimeError as err:
            QMessageBox.critical(self, "Load Error", str(err))

    def reset_form(self) -> None:
        """Clear form inputs and return to New Order mode."""
        self.selected_order_id = None
        self.order_id_label.setText("New Order")
        self.customer_input.clear()
        self.service_combo.setCurrentIndex(0)
        self.weight_input.clear()
        self.status_combo.setCurrentIndex(0)
        self.price_preview_label.setText("₱0.00")
        self.orders_table.clearSelection()

        self.add_btn.setEnabled(True)
        self.update_btn.setEnabled(False)
        self.delete_btn.setEnabled(False)


# ======================================================================
# Entry point: 3-second animated splash, then the main window
# ======================================================================
def main() -> None:
    app = QApplication(sys.argv)
    app.setStyle("Fusion")  # consistent QSS rendering across platforms

    splash = WashingMachineSplash()
    splash.start()

    state: dict[str, LaundryAppWindow] = {}

    def launch_main_window() -> None:
        window = LaundryAppWindow()
        state["window"] = window  # keep a reference so it is not garbage collected
        window.show()
        splash.finish()

    QTimer.singleShot(WashingMachineSplash.DURATION_MS, launch_main_window)
    sys.exit(app.exec())


if __name__ == "__main__":
    main()