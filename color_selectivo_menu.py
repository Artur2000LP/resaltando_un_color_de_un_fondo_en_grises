# -*- coding: utf-8 -*-
"""Resalta un color y convierte el resto de la imagen a escala de grises."""

import os
import time
import tkinter as tk
from tkinter import filedialog, messagebox

import cv2
import numpy as np
from PIL import Image, ImageTk


BASE_DIR = os.path.dirname(os.path.abspath(__file__))
OUTPUT_DIR = os.path.join(BASE_DIR, "Resultados_Color_Selectivo")
COLORS = {
    "Rojo": 0,
    "Naranja": 14,
    "Amarillo": 28,
    "Verde": 60,
    "Cian": 90,
    "Azul": 115,
    "Morado": 150,
    "Rosa": 165,
}


class ColorSelectivoApp:
    BG = "#0b1220"
    PANEL = "#121e30"
    PANEL2 = "#1b2a3d"
    BORDER = "#263a54"
    TEXT = "#e8eef8"
    MUTED = "#9bb0cc"
    BLUE = "#3478f6"
    RED = "#d84957"

    def __init__(self, root):
        self.root = root
        root.title("Color selectivo | Proyecto 10")
        root.geometry("1180x760")
        root.minsize(940, 640)
        root.configure(bg=self.BG)

        self.mode = "foto"
        self.cap = None
        self.source_kind = None
        self.camera_job = None
        self.current_source_frame = None
        self.current_result = None
        self.photo_ref = None
        self.color_name = tk.StringVar(value="Rojo")
        self.sensitivity = tk.IntVar(value=24)
        self.sensitivity_text = tk.StringVar(value="Tono ±12°")
        self.mirror = tk.BooleanVar(value=True)
        self.status = tk.StringVar(value="Elige una fotografía o inicia la cámara.")

        self._build_ui()
        self.show_mode("foto")
        self.root.protocol("WM_DELETE_WINDOW", self.close)

    def _build_ui(self):
        shell = tk.Frame(self.root, bg=self.BG)
        shell.pack(fill="both", expand=True)
        sidebar = tk.Frame(shell, bg=self.PANEL, width=230)
        sidebar.pack(side="left", fill="y")
        sidebar.pack_propagate(False)
        tk.Label(sidebar, text="VISIÓN", bg=self.PANEL, fg=self.BLUE,
                 font=("Segoe UI", 10, "bold")).pack(anchor="w", padx=22, pady=(25, 6))
        tk.Label(sidebar, text="Color\nselectivo", bg=self.PANEL, fg=self.TEXT,
                 justify="left", font=("Segoe UI", 21, "bold")).pack(anchor="w", padx=22, pady=(0, 28))

        self.nav = {}
        for key, label in (("foto", "▧   Foto"), ("tiempo", "▶   Tiempo real")):
            button = tk.Button(sidebar, text=label, command=lambda page=key: self.show_mode(page),
                               anchor="w", padx=17, pady=12, bd=0, bg=self.PANEL, fg=self.MUTED,
                               activebackground=self.BLUE, activeforeground="white",
                               font=("Segoe UI", 11), cursor="hand2")
            button.pack(fill="x", padx=12, pady=3)
            self.nav[key] = button
        tk.Label(sidebar, text="Conserva el color elegido\ny pasa el resto a grises.",
                 bg=self.PANEL, fg=self.MUTED, justify="left",
                 font=("Segoe UI", 9)).pack(side="bottom", anchor="w", padx=22, pady=22)

        self.main = tk.Frame(shell, bg=self.BG)
        self.main.pack(side="left", fill="both", expand=True)
        header = tk.Frame(self.main, bg=self.BG)
        header.pack(fill="x", padx=28, pady=(18, 12))
        self.page_title = tk.Label(header, text="", bg=self.BG, fg=self.TEXT,
                                   font=("Segoe UI", 21, "bold"))
        self.page_title.pack(side="left")
        tk.Button(header, text="Cerrar", command=self.close, bg=self.RED, fg="white",
                  activebackground="#bd3745", activeforeground="white", bd=0,
                  padx=18, pady=8, font=("Segoe UI", 10, "bold"), cursor="hand2").pack(side="right")

        self.body = tk.Frame(self.main, bg=self.BG)
        self.body.pack(fill="both", expand=True, padx=25, pady=(0, 9))
        tk.Label(self.main, textvariable=self.status, bg=self.BG, fg=self.MUTED,
                 anchor="w", font=("Segoe UI", 9)).pack(fill="x", padx=29, pady=(0, 12))

        menu = tk.Menu(self.root)
        file_menu = tk.Menu(menu, tearoff=0)
        file_menu.add_command(label="Abrir fotografía…", command=self.open_photo)
        file_menu.add_command(label="Abrir video…", command=self.open_video)
        file_menu.add_command(label="Guardar resultado", command=self.save_result)
        file_menu.add_separator()
        file_menu.add_command(label="Detener cámara/video", command=self.stop_source)
        file_menu.add_command(label="Cerrar", command=self.close)
        menu.add_cascade(label="Archivo", menu=file_menu)
        self.root.config(menu=menu)

    def _button(self, parent, text, command, primary=False, danger=False):
        color = self.RED if danger else self.BLUE if primary else self.PANEL2
        return tk.Button(parent, text=text, command=command, bg=color, fg="white",
                         activebackground=color, activeforeground="white", bd=0,
                         padx=12, pady=9, font=("Segoe UI", 9, "bold"), cursor="hand2")

    def show_mode(self, mode):
        self.stop_source()
        self.mode = mode
        self.current_source_frame = None
        self.current_result = None
        self.page_title.config(text={"foto": "Resaltar en fotografía",
                                     "tiempo": "Color selectivo en vivo"}[mode])
        for key, button in self.nav.items():
            active = key == mode
            button.config(bg=self.BLUE if active else self.PANEL,
                          fg="white" if active else self.MUTED)
        for child in self.body.winfo_children():
            child.destroy()
        self.body.grid_rowconfigure(0, weight=1)
        self.body.grid_columnconfigure(0, weight=1)
        self.body.grid_columnconfigure(1, weight=0, minsize=285)

        video_panel = tk.Frame(self.body, bg="#070d18", highlightthickness=1,
                               highlightbackground=self.BORDER)
        video_panel.grid(row=0, column=0, sticky="nsew", padx=(0, 14))
        self.preview = tk.Label(video_panel, text="Selecciona una fotografía o inicia la cámara",
                                bg="#070d18", fg=self.MUTED, font=("Segoe UI", 12))
        self.preview.pack(fill="both", expand=True, padx=10, pady=10)

        controls = tk.Frame(self.body, bg=self.PANEL, highlightthickness=1,
                            highlightbackground=self.BORDER)
        controls.grid(row=0, column=1, sticky="nsew")
        tk.Label(controls, text="Controles", bg=self.PANEL, fg=self.TEXT,
                 font=("Segoe UI", 12, "bold")).pack(anchor="w", padx=17, pady=(15, 10))
        tk.Label(controls, text="Color que se conserva", bg=self.PANEL, fg=self.MUTED,
                 font=("Segoe UI", 9)).pack(anchor="w", padx=17, pady=(0, 4))
        self.color_menu = tk.OptionMenu(controls, self.color_name, *COLORS.keys(),
                                       command=self._color_changed)
        self.color_menu.config(bg=self.PANEL2, fg=self.TEXT, activebackground=self.PANEL2,
                               activeforeground=self.TEXT, bd=0, highlightthickness=0,
                               anchor="w", font=("Segoe UI", 9))
        self.color_menu["menu"].config(bg=self.PANEL2, fg=self.TEXT,
                                       activebackground=self.BLUE, activeforeground="white")
        self.color_menu.pack(fill="x", padx=16, pady=(0, 12))

        sensitivity_row = tk.Frame(controls, bg=self.PANEL)
        sensitivity_row.pack(fill="x", padx=17)
        tk.Label(sensitivity_row, text="Sensibilidad del tono", bg=self.PANEL, fg=self.MUTED,
                 font=("Segoe UI", 9)).pack(side="left")
        tk.Label(sensitivity_row, textvariable=self.sensitivity_text, bg=self.PANEL, fg=self.BLUE,
                 font=("Segoe UI", 9, "bold")).pack(side="right")
        tk.Scale(controls, from_=8, to=50, orient="horizontal", showvalue=False,
                 variable=self.sensitivity, command=self._sensitivity_changed,
                 bg=self.PANEL, fg=self.MUTED, troughcolor=self.PANEL2,
                 activebackground=self.BLUE, highlightthickness=0, bd=0).pack(fill="x", padx=14, pady=(0, 12))
        tk.Checkbutton(controls, text="Vista espejo (cámara/video)", variable=self.mirror,
                       bg=self.PANEL, fg=self.TEXT, selectcolor=self.PANEL2,
                       activebackground=self.PANEL, activeforeground=self.TEXT,
                       font=("Segoe UI", 9)).pack(anchor="w", padx=17, pady=(0, 11))
        tk.Frame(controls, bg=self.BORDER, height=1).pack(fill="x", padx=16, pady=(0, 12))

        if mode == "foto":
            self._button(controls, "Abrir fotografía", self.open_photo, primary=True).pack(fill="x", padx=16, pady=4)
            self._button(controls, "Guardar resultado", self.save_result).pack(fill="x", padx=16, pady=4)
        else:
            self._button(controls, "Iniciar cámara", self.start_camera, primary=True).pack(fill="x", padx=16, pady=4)
            self._button(controls, "Abrir video", self.open_video).pack(fill="x", padx=16, pady=4)
            self._button(controls, "Detener", self.stop_source, danger=True).pack(fill="x", padx=16, pady=4)
            self._button(controls, "Guardar fotograma", self.save_result).pack(fill="x", padx=16, pady=4)
        tk.Label(controls, text="Si el color no se resalta completo, aumenta la sensibilidad. Si aparecen tonos parecidos, redúcela.",
                 bg=self.PANEL, fg=self.MUTED, wraplength=250, justify="left",
                 font=("Segoe UI", 9)).pack(anchor="w", padx=17, pady=(13, 8))
        self.status.set("Elige el color que quieres conservar.")

    def _color_changed(self, _value=None):
        self._refresh_current_image()

    def _sensitivity_changed(self, value):
        tolerance = max(4, int(float(value) / 2))
        self.sensitivity_text.set(f"Tono ±{tolerance}°")
        self._refresh_current_image()

    def _transform(self, frame):
        if frame is None:
            return None
        height, width = frame.shape[:2]
        if width > 960:
            new_height = max(1, int(height * 960 / width))
            frame = cv2.resize(frame, (960, new_height), interpolation=cv2.INTER_AREA)

        hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)
        center = COLORS.get(self.color_name.get(), 0)
        tolerance = max(4, int(self.sensitivity.get() / 2))
        low_h, high_h = center - tolerance, center + tolerance
        lower_sv = np.array([0, 65, 45], dtype=np.uint8)
        upper_sv = np.array([179, 255, 255], dtype=np.uint8)

        if low_h < 0:
            mask_a = cv2.inRange(hsv, np.array([0, 65, 45], dtype=np.uint8),
                                 np.array([high_h, 255, 255], dtype=np.uint8))
            mask_b = cv2.inRange(hsv, np.array([180 + low_h, 65, 45], dtype=np.uint8),
                                 upper_sv)
            mask = cv2.bitwise_or(mask_a, mask_b)
        elif high_h > 179:
            mask_a = cv2.inRange(hsv, np.array([low_h, 65, 45], dtype=np.uint8), upper_sv)
            mask_b = cv2.inRange(hsv, np.array([0, 65, 45], dtype=np.uint8),
                                 np.array([high_h - 180, 255, 255], dtype=np.uint8))
            mask = cv2.bitwise_or(mask_a, mask_b)
        else:
            mask = cv2.inRange(hsv, np.array([low_h, 65, 45], dtype=np.uint8),
                               np.array([high_h, 255, 255], dtype=np.uint8))

        mask = cv2.medianBlur(mask, 5)
        kernel = np.ones((3, 3), np.uint8)
        mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, kernel, iterations=1)
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        gray = cv2.cvtColor(gray, cv2.COLOR_GRAY2BGR)
        foreground = cv2.bitwise_and(frame, frame, mask=mask)
        background = cv2.bitwise_and(gray, gray, mask=cv2.bitwise_not(mask))
        return cv2.add(background, foreground)

    def _refresh_current_image(self):
        if self.cap is not None:
            return
        if self.current_source_frame is not None:
            self.current_result = self._transform(self.current_source_frame)
            self._show_frame(self.current_result)

    def _show_frame(self, frame):
        if frame is None or not hasattr(self, "preview") or not self.preview.winfo_exists():
            return
        area_w = max(320, self.preview.winfo_width() - 18)
        area_h = max(260, self.preview.winfo_height() - 18)
        height, width = frame.shape[:2]
        scale = min(area_w / width, area_h / height)
        size = (max(1, int(width * scale)), max(1, int(height * scale)))
        resized = cv2.resize(frame, size, interpolation=cv2.INTER_AREA if scale < 1 else cv2.INTER_LINEAR)
        rgb = cv2.cvtColor(resized, cv2.COLOR_BGR2RGB)
        self.photo_ref = ImageTk.PhotoImage(Image.fromarray(rgb))
        self.preview.configure(image=self.photo_ref, text="")

    def open_photo(self):
        path = filedialog.askopenfilename(title="Selecciona una fotografía", filetypes=[
            ("Imágenes", "*.jpg *.jpeg *.png *.bmp"), ("Todos los archivos", "*.*")])
        if not path:
            return
        frame = cv2.imread(path)
        if frame is None:
            messagebox.showerror("No se pudo abrir", "El archivo no es una imagen compatible.")
            return
        self.stop_source()
        self.current_source_frame = self._resize_source(frame)
        self.current_result = self._transform(self.current_source_frame)
        self._show_frame(self.current_result)
        self.status.set(f"Color resaltado: {self.color_name.get()}")

    def _resize_source(self, frame):
        height, width = frame.shape[:2]
        if width <= 960:
            return frame
        return cv2.resize(frame, (960, max(1, int(height * 960 / width))), interpolation=cv2.INTER_AREA)

    def start_camera(self):
        self.stop_source()
        backend = cv2.CAP_DSHOW if os.name == "nt" else cv2.CAP_ANY
        self.cap = cv2.VideoCapture(0, backend)
        if not self.cap.isOpened():
            self.cap.release()
            self.cap = None
            messagebox.showerror("Cámara no disponible", "No se pudo abrir la cámara. Cierra otras aplicaciones que puedan estar usándola.")
            return
        self.cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
        self.cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
        self.cap.set(cv2.CAP_PROP_FPS, 20)
        self.source_kind = "camera"
        self.current_source_frame = None
        self.current_result = None
        self.status.set("Cámara activa. El color seleccionado se conserva y el resto se muestra en grises.")
        self._video_tick()

    def open_video(self):
        path = filedialog.askopenfilename(title="Selecciona un video", filetypes=[
            ("Videos", "*.mp4 *.avi *.mov *.mkv"), ("Todos los archivos", "*.*")])
        if not path:
            return
        self.stop_source()
        self.cap = cv2.VideoCapture(path)
        if not self.cap.isOpened():
            self.cap.release()
            self.cap = None
            messagebox.showerror("No se pudo abrir", "No se pudo leer ese archivo de video.")
            return
        self.source_kind = "video"
        self.current_source_frame = None
        self.current_result = None
        self.status.set(f"Reproduciendo: {os.path.basename(path)}")
        self._video_tick()

    def _video_tick(self):
        if self.cap is None:
            return
        ok, frame = self.cap.read()
        if not ok:
            if self.source_kind == "video":
                self.stop_source()
                self.status.set("Video terminado.")
            return
        if self.mirror.get():
            frame = cv2.flip(frame, 1)
        frame = self._resize_source(frame)
        self.current_source_frame = frame
        self.current_result = self._transform(frame)
        self._show_frame(self.current_result)
        delay = 35
        if self.source_kind == "video":
            fps = self.cap.get(cv2.CAP_PROP_FPS)
            if 1 <= fps <= 60:
                delay = max(15, int(1000 / fps))
        self.camera_job = self.root.after(delay, self._video_tick)

    def _save_image(self, frame):
        if frame is None:
            return None
        os.makedirs(OUTPUT_DIR, exist_ok=True)
        filename = f"color_{time.strftime('%Y%m%d_%H%M%S')}_{time.time_ns() % 1000000:06d}.jpg"
        path = os.path.join(OUTPUT_DIR, filename)
        if cv2.imwrite(path, frame, [cv2.IMWRITE_JPEG_QUALITY, 92]):
            return path
        return None

    def save_result(self):
        if self.current_result is None:
            messagebox.showinfo("Sin resultado", "Primero abre una imagen o inicia la vista en tiempo real.")
            return
        path = self._save_image(self.current_result)
        if path:
            self.status.set(f"Resultado guardado: {path}")
        else:
            messagebox.showerror("No se pudo guardar", "No se pudo guardar la imagen procesada.")

    def stop_source(self):
        if self.camera_job is not None:
            try:
                self.root.after_cancel(self.camera_job)
            except tk.TclError:
                pass
            self.camera_job = None
        if self.cap is not None:
            self.cap.release()
            self.cap = None
        self.source_kind = None

    def close(self):
        self.stop_source()
        self.root.destroy()


def main():
    root = tk.Tk()
    ColorSelectivoApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
