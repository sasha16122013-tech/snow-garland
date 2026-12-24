import ctypes
import math
import random
import tkinter as tk
from tkinter import ttk

GWL_EXSTYLE = -20
WS_EX_LAYERED = 0x00080000
WS_EX_TRANSPARENT = 0x00000020
WS_EX_TOPMOST = 0x00000008


class Snowflake:
    def __init__(self, width: int, height: int) -> None:
        self.reset(width, height, random_y=True)

    def reset(self, width: int, height: int, random_y: bool = False) -> None:
        self.x = random.uniform(0, max(1, width))
        self.y = random.uniform(-height, 0) if random_y else random.uniform(-40, -5)
        self.radius = random.uniform(1.8, 4.5)
        self.vy = random.uniform(1.0, 2.8) * (self.radius / 3.0)
        self.vx = random.uniform(-0.4, 0.4)
        self.phase = random.uniform(0, math.tau)

    def update(
        self,
        width: int,
        height: int,
        wind: float,
        mx: int,
        my: int,
        push_radius: float,
        push_force: float,
        dt: float,
    ) -> None:
        self.phase += dt * 2.2
        sway = math.sin(self.phase) * 0.35

        dx = self.x - mx
        dy = self.y - my
        dist_sq = dx * dx + dy * dy
        if 1.0 < dist_sq < push_radius * push_radius:
            dist = math.sqrt(dist_sq)
            factor = (1.0 - dist / push_radius) * push_force
            self.vx += (dx / dist) * factor
            self.vy += (dy / dist) * factor * 0.6

        # Плавное затухание импульса от курсора
        target_vx = wind + sway
        self.vx += (target_vx - self.vx) * min(1.0, dt * 3.0)
        target_vy = 1.4 + self.radius * 0.55
        self.vy += (target_vy - self.vy) * min(1.0, dt * 2.0)

        self.x += self.vx * dt * 60.0
        self.y += self.vy * dt * 60.0

        if self.x < -20:
            self.x = width + 20
        elif self.x > width + 20:
            self.x = -20

        if self.y > height + 20:
            self.reset(width, height, random_y=False)


class POINT(ctypes.Structure):
    _fields_ = [("x", ctypes.c_long), ("y", ctypes.c_long)]


class SnowOverlayApp:
    def __init__(self) -> None:
        self.root = tk.Tk()
        self.root.title("Snow Overlay")

        self.width = self.root.winfo_screenwidth()
        self.height = self.root.winfo_screenheight()

        self.transparent_color = "#010203"
        self.root.overrideredirect(True)
        self.root.geometry(f"{self.width}x{self.height}+0+0")
        self.root.attributes("-topmost", True)
        self.root.attributes("-transparentcolor", self.transparent_color)
        self.root.configure(bg=self.transparent_color)

        self.canvas = tk.Canvas(
            self.root,
            width=self.width,
            height=self.height,
            bg=self.transparent_color,
            highlightthickness=0,
            bd=0,
        )
        self.canvas.pack(fill="both", expand=True)

        self.click_through_enabled = True
        self._apply_click_through(True)

        self.snow_count = 140
        self.wind = 0.25
        self.push_radius = 120.0
        self.push_force = 2.6
        self.flakes = [Snowflake(self.width, self.height) for _ in range(self.snow_count)]
        self.items = [
            self.canvas.create_oval(0, 0, 1, 1, fill="#e8f4ff", outline="")
            for _ in range(self.snow_count)
        ]

        self.controls_win: tk.Toplevel | None = None
        self.last_time = self.root.winfo_fpixels("1i")  # placeholder replaced below
        import time

        self._time = time
        self.last_time = self._time.perf_counter()

        self._build_controls()
        self._tick()

    def _apply_click_through(self, enable: bool) -> None:
        hwnd = ctypes.windll.user32.GetParent(self.root.winfo_id())
        if not hwnd:
            hwnd = self.root.winfo_id()
        style = ctypes.windll.user32.GetWindowLongW(hwnd, GWL_EXSTYLE)
        style |= WS_EX_LAYERED | WS_EX_TOPMOST
        if enable:
            style |= WS_EX_TRANSPARENT
        else:
            style &= ~WS_EX_TRANSPARENT
        ctypes.windll.user32.SetWindowLongW(hwnd, GWL_EXSTYLE, style)

    def _get_cursor_pos(self) -> tuple[int, int]:
        pt = POINT()
        ctypes.windll.user32.GetCursorPos(ctypes.byref(pt))
        return int(pt.x), int(pt.y)

    def _rebuild_flakes(self, new_count: int) -> None:
        new_count = max(10, min(500, int(new_count)))
        self.snow_count = new_count
        self.canvas.delete("all")
        self.flakes = [Snowflake(self.width, self.height) for _ in range(self.snow_count)]
        self.items = [
            self.canvas.create_oval(0, 0, 1, 1, fill="#e8f4ff", outline="")
            for _ in range(self.snow_count)
        ]

    def _build_controls(self) -> None:
        win = tk.Toplevel(self.root)
        win.title("Snow Controls")
        win.geometry("260x190+40+40")
        win.attributes("-topmost", True)
        win.configure(bg="#181a1f")
        self.controls_win = win

        style = ttk.Style(win)
        style.theme_use("clam")

        tk.Label(win, text="Снежинок", bg="#181a1f", fg="#e6edf3").pack(anchor="w", padx=12, pady=(10, 0))
        count_var = tk.IntVar(value=self.snow_count)
        ttk.Scale(
            win,
            from_=20,
            to=400,
            variable=count_var,
            command=lambda v: self._rebuild_flakes(float(v)),
        ).pack(fill="x", padx=12)

        tk.Label(win, text="Ветер", bg="#181a1f", fg="#e6edf3").pack(anchor="w", padx=12, pady=(8, 0))
        wind_var = tk.DoubleVar(value=self.wind)
        ttk.Scale(
            win,
            from_=-2.0,
            to=2.0,
            variable=wind_var,
            command=lambda v: setattr(self, "wind", float(v)),
        ).pack(fill="x", padx=12)

        tk.Label(win, text="Сила курсора", bg="#181a1f", fg="#e6edf3").pack(anchor="w", padx=12, pady=(8, 0))
        force_var = tk.DoubleVar(value=self.push_force)
        ttk.Scale(
            win,
            from_=0.0,
            to=6.0,
            variable=force_var,
            command=lambda v: setattr(self, "push_force", float(v)),
        ).pack(fill="x", padx=12)

        tk.Button(win, text="Выход", command=self.root.destroy, bg="#2b2f3a", fg="#fff", relief="flat").pack(
            pady=12
        )

    def _tick(self) -> None:
        now = self._time.perf_counter()
        dt = min(0.05, max(0.001, now - self.last_time))
        self.last_time = now

        mx, my = self._get_cursor_pos()

        for flake, item in zip(self.flakes, self.items):
            flake.update(
                self.width,
                self.height,
                self.wind,
                mx,
                my,
                self.push_radius,
                self.push_force,
                dt,
            )
            r = flake.radius
            self.canvas.coords(item, flake.x - r, flake.y - r, flake.x + r, flake.y + r)

        self.root.after(16, self._tick)

    def run(self) -> None:
        self.root.mainloop()


if __name__ == "__main__":
    SnowOverlayApp().run()
