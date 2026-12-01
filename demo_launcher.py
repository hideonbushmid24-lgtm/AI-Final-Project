"""Unified, presentation-friendly launcher for the AI Final Project demos.

Run from the repository root:
    python demo_launcher.py

The launcher starts one existing Pygame task at a time. Closing the task
returns to this menu. Task implementations and solver logic are untouched.
"""

from __future__ import annotations

import subprocess
import sys
import tempfile
import tkinter as tk
from pathlib import Path
from tkinter import messagebox


PROJECT_ROOT = Path(__file__).resolve().parent
VENV_PYTHON = PROJECT_ROOT / ".venv" / "Scripts" / "python.exe"
PYTHON_EXECUTABLE = str(VENV_PYTHON if VENV_PYTHON.exists() else Path(sys.executable))

# Restrained palette: warm grey canvas, white surfaces, navy typography,
# and one clear accent per task. Avoids the excessive neon / sci-fi look.
COLORS = {
    "page": "#F3F6F8",
    "surface": "#FFFFFF",
    "surface_hover": "#FBFDFE",
    "navy": "#172B43",
    "navy_soft": "#243B55",
    "text": "#1F2E3D",
    "muted": "#687887",
    "muted_light": "#8997A4",
    "border": "#DCE4EA",
    "border_hover": "#C4D1DB",
    "line": "#E8EDF1",
    "blue": "#3978B9",
    "blue_light": "#EAF2FA",
    "teal": "#288B83",
    "teal_light": "#E8F4F2",
    "plum": "#7665A6",
    "plum_light": "#F0EDF7",
    "button_text": "#FFFFFF",
    "success": "#39856C",
    "status_bg": "#EAF3EF",
}

TASKS = {
    "task1": {
        "number": "01",
        "eyebrow": "CONSTRAINT / SEARCH",
        "title": "N-Queens",
        "subtitle": "SAT & Local Search",
        "description": "Đặt N quân hậu trên bàn cờ sao cho không có hai quân nào tấn công nhau.",
        "details": [
            "Propositional Logic & CNF",
            "Glucose3 SAT Solver",
            "Min-Conflicts: Random / Most-Conflicted",
        ],
        "module": "source.task1.nqueens.gui",
        "accent": COLORS["blue"],
        "tint": COLORS["blue_light"],
        "button": "MỞ DEMO TASK 1",
        "icon": "queens",
    },
    "task2": {
        "number": "02",
        "eyebrow": "GAME / ADVERSARIAL SEARCH",
        "title": "Tank Battle",
        "subtitle": "Minimax & Alpha-Beta",
        "description": "Trò chơi đối kháng theo lượt, nơi AI lựa chọn hành động trên chiến trường.",
        "details": [
            "Minimax & Alpha-Beta Pruning",
            "Heuristic Minimax",
            "Nodes, Cutoffs & Search Time",
        ],
        "module": "source.task2.tank_battle.ui.app",
        "accent": COLORS["teal"],
        "tint": COLORS["teal_light"],
        "button": "MỞ DEMO TASK 2",
        "icon": "tank",
    },
    "task3": {
        "number": "03",
        "eyebrow": "PUZZLE / CONSTRAINTS",
        "title": "Kakuro CSP",
        "subtitle": "Constraint Satisfaction",
        "description": "Giải Kakuro bằng ràng buộc tổng, tính duy nhất và tìm kiếm có định hướng.",
        "details": [
            "Variables, Domains, Constraints",
            "GAC & Constraint Propagation",
            "Backtracking: MRV, Degree, LCV",
        ],
        "module": "source.task3.kakuro.ui.app",
        "accent": COLORS["plum"],
        "tint": COLORS["plum_light"],
        "button": "MỞ DEMO TASK 3",
        "icon": "kakuro",
    },
}


class DemoLauncher:
    """Main menu that launches the existing task applications as child processes."""

    def __init__(self) -> None:
        self.root = tk.Tk()
        self.root.title("AI Final Project | Demo Center")
        self.root.configure(bg=COLORS["page"])
        self.root.geometry("1180x780")
        self.root.minsize(1040, 700)
        self._center_window(1180, 780)

        self.process: subprocess.Popen[bytes] | None = None
        self.log_handle = None
        self.log_path: Path | None = None
        self.status_var = tk.StringVar(value="Sẵn sàng · Chọn một bài toán để bắt đầu trình diễn")
        self.launch_buttons: dict[str, tk.Button] = {}
        self.card_frames: dict[str, tk.Frame] = {}
        self.status_dot: tk.Label | None = None

        self._build_ui()
        self.root.protocol("WM_DELETE_WINDOW", self._on_close)

    def _center_window(self, width: int, height: int) -> None:
        self.root.update_idletasks()
        screen_width = self.root.winfo_screenwidth()
        screen_height = self.root.winfo_screenheight()
        x = max(0, (screen_width - width) // 2)
        y = max(0, (screen_height - height) // 2)
        self.root.geometry(f"{width}x{height}+{x}+{y}")

    def _label(
        self,
        parent: tk.Widget,
        text: str,
        *,
        size: int = 12,
        color: str | None = None,
        bold: bool = False,
        bg: str | None = None,
        **kwargs,
    ) -> tk.Label:
        return tk.Label(
            parent,
            text=text,
            bg=bg or parent.cget("bg"),
            fg=color or COLORS["text"],
            font=("Segoe UI", size, "bold" if bold else "normal"),
            justify=kwargs.pop("justify", "left"),
            anchor=kwargs.pop("anchor", "w"),
            **kwargs,
        )

    def _build_ui(self) -> None:
        outer = tk.Frame(self.root, bg=COLORS["page"])
        outer.pack(fill="both", expand=True, padx=42, pady=(28, 25))

        # Header identity row
        header_row = tk.Frame(outer, bg=COLORS["page"])
        header_row.pack(fill="x")

        brand = tk.Frame(header_row, bg=COLORS["page"])
        brand.pack(side="left", fill="y")
        mark = tk.Canvas(brand, width=38, height=38, bg=COLORS["navy"],
                         highlightthickness=0, bd=0)
        mark.create_text(19, 19, text="AI", fill="#FFFFFF",
                         font=("Segoe UI", 12, "bold"))
        mark.pack(side="left", padx=(0, 11))
        brand_text = tk.Frame(brand, bg=COLORS["page"])
        brand_text.pack(side="left", anchor="center")
        self._label(brand_text, "INTRODUCTION TO ARTIFICIAL INTELLIGENCE",
                    size=9, color=COLORS["muted"], bold=True).pack(anchor="w")
        self._label(brand_text, "FINAL PROJECT DEMONSTRATION",
                    size=10, color=COLORS["navy"], bold=True).pack(anchor="w", pady=(2, 0))

        course_badge = tk.Frame(header_row, bg=COLORS["surface"],
                                highlightbackground=COLORS["border"], highlightthickness=1,
                                padx=13, pady=8)
        course_badge.pack(side="right", anchor="center")
        self._label(course_badge, "COURSE 503043", size=9,
                    color=COLORS["navy"], bold=True).pack()

        # Intro section
        intro = tk.Frame(outer, bg=COLORS["page"])
        intro.pack(fill="x", pady=(36, 24))
        self._label(intro, "DEMO CENTER", size=10, color=COLORS["teal"],
                    bold=True).pack(anchor="w")
        self._label(intro, "Chọn bài toán để trình diễn", size=30,
                    color=COLORS["navy"], bold=True).pack(anchor="w", pady=(7, 4))
        self._label(
            intro,
            "Một điểm truy cập cho cả ba nội dung của dự án. Chọn Task bên dưới để mở ứng dụng demo tương ứng.",
            size=11, color=COLORS["muted"],
        ).pack(anchor="w")

        # Cards
        cards = tk.Frame(outer, bg=COLORS["page"])
        cards.pack(fill="both", expand=True)
        for index in range(3):
            cards.grid_columnconfigure(index, weight=1, uniform="task-card")
        cards.grid_rowconfigure(0, weight=1)

        for column, (task_key, task) in enumerate(TASKS.items()):
            self._build_task_card(cards, task_key, task, column)

        # Status / usage footer
        footer = tk.Frame(outer, bg=COLORS["surface"],
                          highlightbackground=COLORS["border"], highlightthickness=1,
                          padx=17, pady=12)
        footer.pack(fill="x", pady=(20, 0))

        footer_left = tk.Frame(footer, bg=COLORS["surface"])
        footer_left.pack(side="left", fill="x", expand=True)
        status_row = tk.Frame(footer_left, bg=COLORS["surface"])
        status_row.pack(anchor="w")
        self.status_dot = tk.Label(status_row, text="●", bg=COLORS["surface"],
                                   fg=COLORS["success"], font=("Segoe UI", 10))
        self.status_dot.pack(side="left", padx=(0, 8))
        tk.Label(status_row, textvariable=self.status_var, bg=COLORS["surface"],
                 fg=COLORS["navy"], font=("Segoe UI", 10, "bold"),
                 anchor="w").pack(side="left")

        self._label(
            footer_left,
            "Đóng cửa sổ Task đang chạy để tự động quay lại màn hình này.",
            size=9, color=COLORS["muted"],
        ).pack(anchor="w", pady=(4, 0))

        self._label(footer, "3 TASKS  ·  1 LAUNCHER", size=9,
                    color=COLORS["muted"], bold=True).pack(side="right", padx=(12, 0))

    def _draw_task_icon(self, canvas: tk.Canvas, kind: str, accent: str) -> None:
        """Draw small, quiet line illustrations for each task card."""
        canvas.delete("all")
        canvas.configure(bg=COLORS["surface"])
        if kind == "queens":
            # 5x5 board with a few queen markers.
            x0, y0, cell = 20, 12, 11
            for row in range(5):
                for col in range(5):
                    fill = "#F4F7FA" if (row + col) % 2 == 0 else "#E4EBF1"
                    canvas.create_rectangle(x0 + col * cell, y0 + row * cell,
                                            x0 + (col + 1) * cell, y0 + (row + 1) * cell,
                                            fill=fill, outline="")
            for row, col in enumerate((1, 3, 0, 2)):
                cx = x0 + col * cell + cell / 2
                cy = y0 + row * cell + cell / 2
                canvas.create_oval(cx - 3, cy - 3, cx + 3, cy + 3,
                                   fill=accent, outline="")
            canvas.create_rectangle(x0, y0, x0 + 55, y0 + 55,
                                    outline=accent, width=1)
        elif kind == "tank":
            # Compact tank silhouette.
            canvas.create_rectangle(18, 30, 83, 49, fill="#E6EEF0", outline=accent, width=2)
            canvas.create_rectangle(27, 22, 72, 37, fill=accent, outline=accent)
            canvas.create_rectangle(48, 15, 77, 21, fill=COLORS["navy_soft"], outline="")
            canvas.create_rectangle(23, 48, 78, 53, fill=COLORS["navy_soft"], outline="")
            for x in (31, 43, 55, 67):
                canvas.create_oval(x - 3, 47, x + 3, 53, fill="#FFFFFF", outline=accent, width=1)
        else:
            # Kakuro-like clue grid.
            x0, y0, cell = 20, 10, 18
            for row in range(3):
                for col in range(3):
                    x1, y1 = x0 + col * cell, y0 + row * cell
                    fill = "#E9EEF2" if (row + col) % 2 == 0 else "#FFFFFF"
                    canvas.create_rectangle(x1, y1, x1 + cell, y1 + cell,
                                            fill=fill, outline="#C8D3DC", width=1)
            canvas.create_rectangle(x0, y0, x0 + cell, y0 + cell,
                                    fill=COLORS["navy_soft"], outline=accent, width=1)
            canvas.create_line(x0 + 2, y0 + cell - 2, x0 + cell - 2, y0 + 2,
                               fill=accent, width=2)
            canvas.create_text(x0 + 12, y0 + 5, text="↓", fill="#FFFFFF",
                               font=("Segoe UI", 7, "bold"))
            canvas.create_text(x0 + 5, y0 + 13, text="→", fill="#FFFFFF",
                               font=("Segoe UI", 7, "bold"))
            canvas.create_text(x0 + 27, y0 + 9, text="16", fill=COLORS["navy"],
                               font=("Segoe UI", 7, "bold"))
            canvas.create_text(x0 + 9, y0 + 27, text="7", fill=COLORS["navy"],
                               font=("Segoe UI", 8, "bold"))

    def _build_task_card(self, parent: tk.Widget, task_key: str, task: dict, column: int) -> None:
        card = tk.Frame(
            parent,
            bg=COLORS["surface"],
            highlightbackground=COLORS["border"],
            highlightthickness=1,
            padx=20,
            pady=18,
        )
        card.grid(
            row=0, column=column, sticky="nsew",
            padx=(0 if column == 0 else 9, 0 if column == 2 else 9),
        )
        self.card_frames[task_key] = card

        top = tk.Frame(card, bg=COLORS["surface"])
        top.pack(fill="x")
        number_pill = tk.Frame(top, bg=task["tint"], padx=9, pady=5)
        number_pill.pack(side="left")
        self._label(number_pill, f"TASK {task['number']}", size=8,
                    color=task["accent"], bold=True).pack()
        self._label(top, task["eyebrow"], size=8,
                    color=COLORS["muted_light"], bold=True).pack(side="right", anchor="center")

        icon_area = tk.Frame(card, bg=COLORS["surface"], height=80)
        icon_area.pack(fill="x", pady=(18, 12))
        icon_area.pack_propagate(False)
        icon_bg = tk.Canvas(icon_area, width=112, height=72, bg=task["tint"],
                            highlightthickness=0, bd=0)
        icon_bg.pack(side="left")
        self._draw_task_icon(icon_bg, task["icon"], task["accent"])
        self._label(icon_area, task["subtitle"], size=9,
                    color=COLORS["muted"], bold=True).pack(side="left", padx=(14, 0), anchor="center")

        self._label(card, task["title"], size=22,
                    color=COLORS["navy"], bold=True).pack(anchor="w")
        self._label(
            card,
            task["description"],
            size=10,
            color=COLORS["muted"],
            wraplength=300,
            justify="left",
        ).pack(anchor="w", fill="x", pady=(8, 15))

        divider = tk.Frame(card, bg=COLORS["line"], height=1)
        divider.pack(fill="x", pady=(0, 14))
        self._label(card, "NỘI DUNG TRÌNH DIỄN", size=8,
                    color=COLORS["muted_light"], bold=True).pack(anchor="w", pady=(0, 9))

        for detail in task["details"]:
            line = tk.Frame(card, bg=COLORS["surface"])
            line.pack(fill="x", anchor="w", pady=4)
            marker = tk.Label(line, text="•", bg=COLORS["surface"],
                              fg=task["accent"], font=("Segoe UI", 12, "bold"))
            marker.pack(side="left", anchor="n", padx=(0, 8))
            self._label(line, detail, size=9, color=COLORS["text"],
                        wraplength=275).pack(side="left", fill="x", expand=True)

        spacer = tk.Frame(card, bg=COLORS["surface"])
        spacer.pack(fill="both", expand=True)

        button = tk.Button(
            card,
            text=task["button"] + "     →",
            command=lambda key=task_key: self.launch_task(key),
            bg=COLORS["navy"],
            fg=COLORS["button_text"],
            activebackground=COLORS["navy_soft"],
            activeforeground=COLORS["button_text"],
            disabledforeground="#AAB5C0",
            relief="flat",
            bd=0,
            cursor="hand2",
            font=("Segoe UI", 9, "bold"),
            padx=10,
            pady=13,
            highlightthickness=0,
        )
        button.pack(fill="x", pady=(14, 0))
        self.launch_buttons[task_key] = button
        button.bind("<Enter>", lambda _event, b=button: b.configure(bg=COLORS["navy_soft"]))
        button.bind("<Leave>", lambda _event, b=button: b.configure(bg=COLORS["navy"]))

    def launch_task(self, task_key: str) -> None:
        if self.process is not None and self.process.poll() is None:
            messagebox.showinfo(
                "Demo đang chạy",
                "Hãy đóng cửa sổ Task hiện tại trước khi mở Task khác.",
                parent=self.root,
            )
            return

        task = TASKS[task_key]
        log_dir = Path(tempfile.gettempdir()) / "AI_Final_Project_DemoLogs"
        log_dir.mkdir(parents=True, exist_ok=True)
        self.log_path = log_dir / f"{task_key}.log"

        try:
            self.log_handle = self.log_path.open("w", encoding="utf-8", errors="replace")
            command = [PYTHON_EXECUTABLE, "-m", task["module"]]
            self.process = subprocess.Popen(
                command,
                cwd=str(PROJECT_ROOT),
                stdout=self.log_handle,
                stderr=subprocess.STDOUT,
            )
        except (OSError, ValueError) as exc:
            if self.log_handle:
                self.log_handle.close()
                self.log_handle = None
            self.process = None
            messagebox.showerror(
                "Không thể mở demo",
                f"Không khởi chạy được {task['title']}.\n\n{exc}",
                parent=self.root,
            )
            return

        self.status_var.set(f"Đang chạy {task['title']} · Đóng cửa sổ ứng dụng để quay lại menu")
        if self.status_dot:
            self.status_dot.configure(fg=COLORS["teal"])
        for button in self.launch_buttons.values():
            button.configure(state="disabled", bg="#AEB9C3")
        self.root.withdraw()
        self._watch_task_process(task_key)

    def _watch_task_process(self, task_key: str) -> None:
        if self.process is None:
            return

        return_code = self.process.poll()
        if return_code is None:
            self.root.after(400, lambda: self._watch_task_process(task_key))
            return

        self.process = None
        if self.log_handle:
            self.log_handle.flush()
            self.log_handle.close()
            self.log_handle = None

        self.root.deiconify()
        self.root.lift()
        for button in self.launch_buttons.values():
            button.configure(state="normal", bg=COLORS["navy"])
        if self.status_dot:
            self.status_dot.configure(fg=COLORS["success"])

        task_title = TASKS[task_key]["title"]
        if return_code == 0:
            self.status_var.set(f"Đã đóng {task_title} · Sẵn sàng chọn bài toán tiếp theo")
        else:
            self.status_var.set(f"{task_title} kết thúc với mã lỗi {return_code}")
            if self.status_dot:
                self.status_dot.configure(fg="#B85C55")
            details = ""
            if self.log_path and self.log_path.exists():
                try:
                    details = self.log_path.read_text(encoding="utf-8", errors="replace")[-3500:]
                except OSError:
                    details = "Không đọc được file log."
            message = f"{task_title} đã dừng với mã lỗi {return_code}."
            if details.strip():
                message += f"\n\nThông tin lỗi gần nhất:\n{details.strip()}"
            else:
                message += "\n\nHãy kiểm tra môi trường Python và các thư viện trong requirements.txt."
            messagebox.showerror("Lỗi khi chạy Task", message, parent=self.root)

    def _on_close(self) -> None:
        if self.process is not None and self.process.poll() is None:
            close = messagebox.askyesno(
                "Đóng Demo Center",
                "Một Task vẫn đang chạy. Bạn có muốn đóng Demo Center không? Ứng dụng Task sẽ tiếp tục chạy.",
                parent=self.root,
            )
            if not close:
                return
        self.root.destroy()

    def run(self) -> None:
        self.root.mainloop()


def main() -> None:
    if not PROJECT_ROOT.joinpath("source").is_dir():
        raise SystemExit(
            "Không tìm thấy thư mục source. Hãy đặt demo_launcher.py ở thư mục gốc repository AI-Final-Project."
        )
    DemoLauncher().run()


if __name__ == "__main__":
    main()
