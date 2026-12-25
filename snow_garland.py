import sys
import json
import os
import math
from PyQt5.QtWidgets import (
    QApplication, QWidget, QVBoxLayout, QHBoxLayout, QPushButton,
    QLabel, QListWidget, QListWidgetItem, QComboBox, QSpinBox,
    QSlider, QGroupBox, QFrame, QSystemTrayIcon, QMenu, QAction,
    QStyle
)
from PyQt5.QtCore import Qt, QTimer, QPoint
from PyQt5.QtGui import QPainter, QColor, QPen, QBrush, QFont, QTransform

BASE_DIR = os.path.dirname(os.path.abspath(sys.executable if getattr(sys, "frozen", False) else __file__))
SAVE_FILE = os.path.join(BASE_DIR, "decorations.json")

DECOR_TYPES = {
    "garland": "Гирлянда",
    "tree": "Ёлка 🎄",
    "gift": "Подарок 🎁",
    "ball": "Ёлочный шар 🪩",
    "snowflake": "Снежинка ❄️",
    "star": "Звезда ⭐",
    "sock": "Носок 🧦",
    "snowman": "Снеговик ⛄",
    "santa": "Дед Мороз 🎅",
    "bell": "Колокольчик 🔔",
    "candy": "Леденец 🍬",
    "deer": "Олень 🦌"
}

GARLAND_PALETTES = {
    "Тёплый белый": ["#FFF3B0", "#FFE66D", "#FFD166"],
    "Классика": ["#FF4D4D", "#4DFF88", "#4DA6FF", "#FFD166"],
    "Ледяной": ["#A0E7E5", "#B4F8C8", "#FFFFFF", "#74B9FF"],
    "Фиолетовый": ["#C084FC", "#E879F9", "#FFFFFF", "#A855F7"]
}

BLINK_MODES = ["Волна", "Стробоскоп", "Пульс", "Статика"]


class DecorationWidget(QWidget):
    def __init__(self, decor_id, decor_type, x, y, locked=False,
                 garland_length=340, garland_palette="Тёплый белый",
                 garland_angle=0, blink_mode="Волна",
                 scale=1.0, opacity=1.0, on_change=None, on_placed=None):
        super().__init__()
        self.decor_id = decor_id
        self.decor_type = decor_type
        self.locked = locked
        self.garland_length = garland_length
        self.garland_palette = garland_palette
        self.garland_angle = garland_angle
        self.blink_mode = blink_mode
        self.scale = scale
        self.opacity = opacity
        self.on_change = on_change
        self.on_placed = on_placed

        self._dragging = False
        self._drag_offset = QPoint()
        self._placing_with_cursor = False
        self._blink_phase = 0
        self._highlight_ticks = 0

        self.setWindowFlags(
            Qt.FramelessWindowHint |
            Qt.WindowStaysOnTopHint |
            Qt.Tool
        )
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.update_geometry()
        self.move(x, y)

        self.timer = QTimer(self)
        self.timer.timeout.connect(self.tick)
        self.timer.start(180 if self.decor_type == "garland" else 120)

        self.update_cursor()

    def update_geometry(self):
        if self.decor_type == "garland":
            rad = math.radians(abs(self.garland_angle))
            base_w = int(self.garland_length * self.scale) + 60
            base_h = 90
            w = int(abs(base_w * math.cos(rad)) + abs(base_h * math.sin(rad))) + 40
            h = int(abs(base_w * math.sin(rad)) + abs(base_h * math.cos(rad))) + 40
            self.setFixedSize(max(120, w), max(100, h))
        else:
            size = int(96 * self.scale)
            self.setFixedSize(size, size)

    def update_cursor(self):
        if self._placing_with_cursor:
            self.setCursor(Qt.CrossCursor)
        elif self.locked:
            self.setCursor(Qt.ArrowCursor)
        else:
            self.setCursor(Qt.OpenHandCursor)

    def start_cursor_placement(self):
        self.locked = False
        self._placing_with_cursor = True
        self.update_cursor()
        self.show()
        self.raise_()
        self.follow_cursor()

    def follow_cursor(self):
        if not self._placing_with_cursor:
            return
        pos = QApplication.desktop().cursor().pos() if hasattr(QApplication, "desktop") else None
        from PyQt5.QtGui import QCursor
        pos = QCursor.pos()
        self.move(pos.x() - self.width() // 2, pos.y() - self.height() // 2)

    def highlight(self):
        self._highlight_ticks = 8
        self.raise_()
        self.update()

    def tick(self):
        changed = False
        if self._placing_with_cursor:
            self.follow_cursor()
            changed = True
        if self.decor_type == "garland":
            self._blink_phase = (self._blink_phase + 1) % 24
            changed = True
        if self._highlight_ticks > 0:
            self._highlight_ticks -= 1
            changed = True
        if changed:
            self.update()

    def mousePressEvent(self, event):
        if self._placing_with_cursor:
            self._placing_with_cursor = False
            if event.button() == Qt.LeftButton:
                self.locked = True
            elif event.button() == Qt.RightButton:
                self.locked = False
            self.update_cursor()
            if self.on_placed:
                self.on_placed(self)
            if self.on_change:
                self.on_change()
            event.accept()
            return

        if event.button() == Qt.LeftButton and not self.locked:
            self._dragging = True
            self._drag_offset = event.globalPos() - self.frameGeometry().topLeft()
            self.setCursor(Qt.ClosedHandCursor)
            event.accept()

    def mouseMoveEvent(self, event):
        if self._dragging and not self.locked:
            self.move(event.globalPos() - self._drag_offset)
            event.accept()

    def mouseReleaseEvent(self, event):
        if event.button() == Qt.LeftButton and self._dragging:
            self._dragging = False
            self.update_cursor()
            if self.on_change:
                self.on_change()
            event.accept()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        painter.setOpacity(self.opacity)

        if self.decor_type == "garland":
            self.draw_garland(painter)
        else:
            self.draw_emoji_decor(painter)

        painter.setOpacity(1.0)
        if self._placing_with_cursor:
            pen = QPen(QColor(168, 85, 247, 220), 2, Qt.DashLine)
            painter.setPen(pen)
            painter.setBrush(Qt.NoBrush)
            painter.drawRoundedRect(3, 3, self.width() - 6, self.height() - 6, 10, 10)
        elif self._highlight_ticks > 0 and (self._highlight_ticks % 2 == 0):
            pen = QPen(QColor(56, 189, 248, 240), 3)
            painter.setPen(pen)
            painter.setBrush(Qt.NoBrush)
            painter.drawRoundedRect(3, 3, self.width() - 6, self.height() - 6, 10, 10)
        elif not self.locked:
            painter.setPen(QPen(QColor(255, 255, 255, 35), 1, Qt.DashLine))
            painter.setBrush(Qt.NoBrush)
            painter.drawRoundedRect(2, 2, self.width() - 4, self.height() - 4, 8, 8)

    def draw_garland(self, painter):
        painter.save()
        painter.translate(self.width() / 2, self.height() / 2)
        painter.rotate(self.garland_angle)

        length = int(self.garland_length * self.scale)
        half_w = length / 2
        bulbs_count = max(4, length // 34)
        colors = GARLAND_PALETTES.get(self.garland_palette, GARLAND_PALETTES["Тёплый белый"])

        points = []
        for i in range(bulbs_count + 1):
            t = i / bulbs_count
            px = -half_w + t * length
            py = -18 + math.sin(t * math.pi) * 28
            points.append(QPoint(int(px), int(py)))

        pen = QPen(QColor(35, 40, 35, 235), 3)
        painter.setPen(pen)
        for i in range(1, len(points)):
            painter.drawLine(points[i - 1], points[i])

        for i, pt in enumerate(points):
            hex_col = colors[i % len(colors)]
            c = QColor(hex_col)

            if self.blink_mode == "Статика":
                alpha_mult = 1.0
            elif self.blink_mode == "Стробоскоп":
                alpha_mult = 1.0 if ((self._blink_phase // 2) % 2 == i % 2) else 0.15
            elif self.blink_mode == "Пульс":
                alpha_mult = 0.35 + 0.65 * (0.5 + 0.5 * math.sin(self._blink_phase * 0.35))
            else:  # Волна
                wave = 0.5 + 0.5 * math.sin(self._blink_phase * 0.4 - i * 0.8)
                alpha_mult = 0.25 + 0.75 * wave

            glow_alpha = int(110 * alpha_mult)
            bulb_alpha = int(255 * alpha_mult)

            glow = QColor(c.red(), c.green(), c.blue(), max(15, glow_alpha))
            painter.setBrush(QBrush(glow))
            painter.setPen(Qt.NoPen)
            painter.drawEllipse(pt.x() - 13, pt.y() + 1, 26, 26)

            bulb_c = QColor(c.red(), c.green(), c.blue(), max(40, bulb_alpha))
            painter.setBrush(QBrush(bulb_c))
            painter.drawEllipse(pt.x() - 6, pt.y() + 7, 12, 12)

            painter.setBrush(QBrush(QColor(40, 40, 45)))
            painter.drawRect(pt.x() - 3, pt.y() + 3, 6, 5)

        painter.restore()

    def draw_emoji_decor(self, painter):
        emoji_map = {
            "tree": "🎄",
            "gift": "🎁",
            "ball": "🪩",
            "snowflake": "❄️",
            "star": "⭐",
            "sock": "🧦",
            "snowman": "⛄",
            "santa": "🎅",
            "bell": "🔔",
            "candy": "🍬",
            "deer": "🦌"
        }
        symbol = emoji_map.get(self.decor_type, "✨")
        font_size = max(16, int(50 * self.scale))
        font = QFont("Segoe UI Emoji", font_size)
        painter.setFont(font)
        painter.drawText(self.rect(), Qt.AlignCenter, symbol)

    def to_dict(self):
        return {
            "id": self.decor_id,
            "type": self.decor_type,
            "x": self.x(),
            "y": self.y(),
            "locked": self.locked,
            "garland_length": self.garland_length,
            "garland_palette": self.garland_palette,
            "garland_angle": self.garland_angle,
            "blink_mode": self.blink_mode,
            "scale": self.scale,
            "opacity": self.opacity
        }


class ManagerWindow(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Укрась свой стол")
        self.setFixedSize(490, 720)
        self.decorations = []
        self.next_id = 1
        self.decor_visible = True

        self.apply_dark_theme()
        self.build_ui()
        self.setup_tray()
        self.load_decorations()

    def apply_dark_theme(self):
        self.setStyleSheet("""
            QWidget {
                background-color: #141418;
                color: #f0f0f5;
                font-family: "Segoe UI", sans-serif;
                font-size: 13px;
            }
            QGroupBox {
                border: 1px solid #2c2c38;
                border-radius: 8px;
                margin-top: 10px;
                padding: 10px;
                font-weight: bold;
                color: #c4b5fd;
            }
            QGroupBox::title {
                subcontrol-origin: margin;
                left: 10px;
                padding: 0 5px;
            }
            QPushButton {
                background-color: #23232d;
                border: 1px solid #383848;
                border-radius: 6px;
                padding: 7px 10px;
                color: #f0f0f5;
                font-weight: 600;
            }
            QPushButton:hover {
                background-color: #2e2e3d;
                border-color: #7c3aed;
            }
            QPushButton#primary {
                background-color: #7c3aed;
                border: none;
                color: #ffffff;
            }
            QPushButton#primary:hover {
                background-color: #6d28d9;
            }
            QPushButton#danger {
                background-color: #381b20;
                border: 1px solid #7f1d1d;
                color: #fca5a5;
            }
            QPushButton#danger:hover {
                background-color: #52222b;
            }
            QComboBox, QSpinBox, QListWidget {
                background-color: #1c1c24;
                border: 1px solid #323240;
                border-radius: 6px;
                padding: 5px;
                color: #ffffff;
            }
            QListWidget::item {
                padding: 7px;
                border-radius: 5px;
                margin-bottom: 2px;
            }
            QListWidget::item:selected {
                background-color: #2b2344;
                color: #e9d5ff;
            }
        """)

    def build_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(14, 14, 14, 14)
        layout.setSpacing(10)

        title = QLabel("Укрась свой стол")
        title.setStyleSheet("font-size: 20px; font-weight: bold; color: #ffffff;")
        subtitle = QLabel("ЛКМ при переносе курсором — повесить и зафиксировать. ПКМ — без фиксации.")
        subtitle.setStyleSheet("font-size: 11px; color: #9ca3af;")
        layout.addWidget(title)
        layout.addWidget(subtitle)

        add_group = QGroupBox("Добавить украшение")
        add_layout = QVBoxLayout(add_group)

        row_type = QHBoxLayout()
        row_type.addWidget(QLabel("Тип:"))
        self.type_combo = QComboBox()
        for key, name in DECOR_TYPES.items():
            self.type_combo.addItem(name, key)
        self.type_combo.currentIndexChanged.connect(self.on_type_changed)
        row_type.addWidget(self.type_combo, 1)
        add_layout.addLayout(row_type)

        # Размер и прозрачность
        row_scale = QHBoxLayout()
        row_scale.addWidget(QLabel("Размер:"))
        self.scale_slider = QSlider(Qt.Horizontal)
        self.scale_slider.setRange(50, 220)
        self.scale_slider.setValue(100)
        self.scale_lbl = QLabel("100%")
        self.scale_slider.valueChanged.connect(lambda v: self.scale_lbl.setText(f"{v}%"))
        row_scale.addWidget(self.scale_slider, 1)
        row_scale.addWidget(self.scale_lbl)
        add_layout.addLayout(row_scale)

        row_op = QHBoxLayout()
        row_op.addWidget(QLabel("Прозрачность:"))
        self.opacity_slider = QSlider(Qt.Horizontal)
        self.opacity_slider.setRange(25, 100)
        self.opacity_slider.setValue(100)
        self.opacity_lbl = QLabel("100%")
        self.opacity_slider.valueChanged.connect(lambda v: self.opacity_lbl.setText(f"{v}%"))
        row_op.addWidget(self.opacity_slider, 1)
        row_op.addWidget(self.opacity_lbl)
        add_layout.addLayout(row_op)

        # Настройки гирлянды
        self.garland_frame = QFrame()
        g_layout = QVBoxLayout(self.garland_frame)
        g_layout.setContentsMargins(0, 2, 0, 0)

        row_len = QHBoxLayout()
        row_len.addWidget(QLabel("Длина (px):"))
        self.length_spin = QSpinBox()
        self.length_spin.setRange(140, 1400)
        self.length_spin.setSingleStep(40)
        self.length_spin.setValue(360)
        row_len.addWidget(self.length_spin)

        row_angle = QHBoxLayout()
        row_angle.addWidget(QLabel("Наклон:"))
        self.angle_spin = QSpinBox()
        self.angle_spin.setRange(-45, 45)
        self.angle_spin.setSingleStep(5)
        self.angle_spin.setValue(0)
        row_angle.addWidget(self.angle_spin)
        row_len.addLayout(row_angle)
        g_layout.addLayout(row_len)

        row_pal = QHBoxLayout()
        row_pal.addWidget(QLabel("Цвета:"))
        self.palette_combo = QComboBox()
        for pal_name in GARLAND_PALETTES.keys():
            self.palette_combo.addItem(pal_name)
        row_pal.addWidget(self.palette_combo, 1)

        row_pal.addWidget(QLabel("Режим:"))
        self.mode_combo = QComboBox()
        for m in BLINK_MODES:
            self.mode_combo.addItem(m)
        row_pal.addWidget(self.mode_combo, 1)
        g_layout.addLayout(row_pal)

        add_layout.addWidget(self.garland_frame)

        add_btns = QHBoxLayout()
        btn_cursor = QPushButton("Взять курсором и повесить")
        btn_cursor.setObjectName("primary")
        btn_cursor.clicked.connect(lambda: self.spawn_decoration(use_cursor=True))
        btn_center_add = QPushButton("Поставить в центр")
        btn_center_add.clicked.connect(lambda: self.spawn_decoration(use_cursor=False))
        add_btns.addWidget(btn_cursor, 2)
        add_btns.addWidget(btn_center_add, 1)
        add_layout.addLayout(add_btns)

        layout.addWidget(add_group)

        # Список поставленных украшений
        list_group = QGroupBox("Поставленные украшения")
        list_layout = QVBoxLayout(list_group)

        self.list_widget = QListWidget()
        list_layout.addWidget(self.list_widget)

        r1 = QHBoxLayout()
        btn_rehang = QPushButton("Перевесить курсором")
        btn_rehang.clicked.connect(self.rehang_selected)
        btn_lock = QPushButton("Фикс / Снять")
        btn_lock.clicked.connect(self.toggle_lock_selected)
        btn_find = QPushButton("Подсветить")
        btn_find.clicked.connect(self.highlight_selected)
        r1.addWidget(btn_rehang)
        r1.addWidget(btn_lock)
        r1.addWidget(btn_find)
        list_layout.addLayout(r1)

        r2 = QHBoxLayout()
        btn_center = QPushButton("В центр")
        btn_center.clicked.connect(self.center_selected)
        btn_del = QPushButton("Убрать")
        btn_del.setObjectName("danger")
        btn_del.clicked.connect(self.delete_selected)
        btn_clear = QPushButton("Убрать всё")
        btn_clear.setObjectName("danger")
        btn_clear.clicked.connect(self.clear_all)
        r2.addWidget(btn_center)
        r2.addWidget(btn_del)
        r2.addWidget(btn_clear)
        list_layout.addLayout(r2)

        layout.addWidget(list_group, 1)

        # Общие действия
        bottom1 = QHBoxLayout()
        btn_lock_all = QPushButton("Зафиксировать все")
        btn_lock_all.clicked.connect(lambda: self.set_all_locked(True))
        btn_unlock_all = QPushButton("Разблокировать все")
        btn_unlock_all.clicked.connect(lambda: self.set_all_locked(False))
        bottom1.addWidget(btn_lock_all)
        bottom1.addWidget(btn_unlock_all)
        layout.addLayout(bottom1)

        bottom2 = QHBoxLayout()
        self.btn_toggle_vis = QPushButton("Скрыть украшения")
        self.btn_toggle_vis.clicked.connect(self.toggle_visibility)
        btn_tray = QPushButton("Свернуть в трей")
        btn_tray.clicked.connect(self.hide)
        bottom2.addWidget(self.btn_toggle_vis)
        bottom2.addWidget(btn_tray)
        layout.addLayout(bottom2)

        self.on_type_changed()

    def setup_tray(self):
        self.tray = QSystemTrayIcon(self)
        icon = self.style().standardIcon(QStyle.SP_DesktopIcon)
        self.tray.setIcon(icon)
        self.tray.setToolTip("Укрась свой стол")

        menu = QMenu()
        act_show = QAction("Открыть меню", self)
        act_show.triggered.connect(self.showNormal)
        act_vis = QAction("Скрыть / Показать украшения", self)
        act_vis.triggered.connect(self.toggle_visibility)
        act_quit = QAction("Выход", self)
        act_quit.triggered.connect(QApplication.quit)

        menu.addAction(act_show)
        menu.addAction(act_vis)
        menu.addSeparator()
        menu.addAction(act_quit)
        self.tray.setContextMenu(menu)
        self.tray.activated.connect(self.on_tray_activated)
        self.tray.show()

    def on_tray_activated(self, reason):
        if reason == QSystemTrayIcon.DoubleClick:
            self.showNormal()

    def on_type_changed(self):
        self.garland_frame.setVisible(self.type_combo.currentData() == "garland")

    def spawn_decoration(self, use_cursor=False):
        decor_type = self.type_combo.currentData()
        screen_geo = QApplication.primaryScreen().availableGeometry()
        decor = DecorationWidget(
            decor_id=self.next_id,
            decor_type=decor_type,
            x=screen_geo.center().x() - 120,
            y=screen_geo.center().y() - 50,
            locked=False,
            garland_length=self.length_spin.value(),
            garland_palette=self.palette_combo.currentText(),
            garland_angle=self.angle_spin.value(),
            blink_mode=self.mode_combo.currentText(),
            scale=self.scale_slider.value() / 100.0,
            opacity=self.opacity_slider.value() / 100.0,
            on_change=self.save_and_refresh,
            on_placed=lambda d: self.showNormal() if not self.isVisible() else None
        )
        self.next_id += 1
        self.decorations.append(decor)
        if use_cursor:
            self.showMinimized()
            decor.start_cursor_placement()
        else:
            decor.show()
        self.save_and_refresh()

    def get_selected_decor(self):
        row = self.list_widget.currentRow()
        if 0 <= row < len(self.decorations):
            return self.decorations[row]
        return None

    def rehang_selected(self):
        decor = self.get_selected_decor()
        if not decor:
            return
        decor.start_cursor_placement()
        self.save_and_refresh()

    def toggle_lock_selected(self):
        decor = self.get_selected_decor()
        if not decor:
            return
        decor.locked = not decor.locked
        decor.update_cursor()
        decor.update()
        self.save_and_refresh()

    def highlight_selected(self):
        decor = self.get_selected_decor()
        if decor:
            decor.show()
            decor.highlight()

    def center_selected(self):
        decor = self.get_selected_decor()
        if not decor:
            return
        geo = QApplication.primaryScreen().availableGeometry()
        decor.move(geo.center().x() - decor.width() // 2, geo.center().y() - decor.height() // 2)
        self.save_and_refresh()

    def delete_selected(self):
        row = self.list_widget.currentRow()
        if 0 <= row < len(self.decorations):
            decor = self.decorations.pop(row)
            decor.close()
            self.save_and_refresh()

    def clear_all(self):
        for d in self.decorations:
            d.close()
        self.decorations.clear()
        self.save_and_refresh()

    def set_all_locked(self, state):
        for d in self.decorations:
            d.locked = state
            d.update_cursor()
            d.update()
        self.save_and_refresh()

    def toggle_visibility(self):
        self.decor_visible = not self.decor_visible
        for d in self.decorations:
            d.setVisible(self.decor_visible)
        self.btn_toggle_vis.setText("Показать украшения" if not self.decor_visible else "Скрыть украшения")

    def refresh_list(self):
        current_row = self.list_widget.currentRow()
        self.list_widget.clear()
        for d in self.decorations:
            name = DECOR_TYPES.get(d.decor_type, d.decor_type)
            status = "🔒" if d.locked else "✋"
            extra = f" [{d.garland_angle}° {d.blink_mode}]" if d.decor_type == "garland" else ""
            self.list_widget.addItem(QListWidgetItem(
                f"#{d.decor_id} {name}{extra} — ({d.x()}, {d.y()}) {status}"
            ))
        if 0 <= current_row < self.list_widget.count():
            self.list_widget.setCurrentRow(current_row)

    def save_and_refresh(self):
        self.refresh_list()
        try:
            with open(SAVE_FILE, "w", encoding="utf-8") as f:
                json.dump([d.to_dict() for d in self.decorations], f, ensure_ascii=False, indent=2)
        except Exception as e:
            print("Ошибка сохранения:", e)

    def load_decorations(self):
        if not os.path.exists(SAVE_FILE):
            return
        try:
            with open(SAVE_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
            max_id = 0
            for item in data:
                d_id = item.get("id", 1)
                max_id = max(max_id, d_id)
                decor = DecorationWidget(
                    decor_id=d_id,
                    decor_type=item.get("type", "tree"),
                    x=item.get("x", 200),
                    y=item.get("y", 200),
                    locked=item.get("locked", False),
                    garland_length=item.get("garland_length", 360),
                    garland_palette=item.get("garland_palette", "Тёплый белый"),
                    garland_angle=item.get("garland_angle", 0),
                    blink_mode=item.get("blink_mode", "Волна"),
                    scale=item.get("scale", 1.0),
                    opacity=item.get("opacity", 1.0),
                    on_change=self.save_and_refresh
                )
                decor.show()
                self.decorations.append(decor)
            self.next_id = max_id + 1
            self.refresh_list()
        except Exception as e:
            print("Ошибка загрузки:", e)

    def closeEvent(self, event):
        self.tray.hide()
        for d in self.decorations:
            d.close()
        event.accept()


if __name__ == "__main__":
    app = QApplication(sys.argv)
    app.setQuitOnLastWindowClosed(False)
    window = ManagerWindow()
    window.show()
    sys.exit(app.exec_())
