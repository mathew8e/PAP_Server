import tkinter as tk
from tkinter import ttk, filedialog, messagebox
import tkinter.font as tkfont
import http.server
import socketserver
import threading
import webbrowser
import os
import base64

DEFAULT_PORT = 8000

# Minimal embedded PNG (1x1) used as default icon; replace with your own if you want.
ICON_PNG = (
    "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVQIW2NgYGBgAAAABAABJzQnCgAAAABJRU5ErkJggg=="
)

class StaticHoster:
    def __init__(self):
        self.server_thread = None
        self.httpd = None
        self.port = DEFAULT_PORT

        # Events to coordinate server start/stop between threads
        self._stop_requested = threading.Event()
        self._server_ready = threading.Event()

        self.root = tk.Tk()
        self.root.title("Static Web Hoster")
        self.root.geometry("420x260")
        self.root.minsize(380, 220)

        # Apply a simple modern ttk theme and styles
        self.style = ttk.Style(self.root)
        try:
            self.style.theme_use("clam")
        except Exception:
            pass
        default_font = tkfont.nametofont("TkDefaultFont")
        default_font.configure(size=10, family="Segoe UI")
        self.style.configure("TButton", padding=6)
        self.style.configure("TLabel", padding=4)
        self.style.configure("Header.TLabel", font=(default_font.actual()["family"], 12, "bold"))

        # Load icon from embedded PNG (fallback) or existing icon file
        try:
            self._icon = tk.PhotoImage(data=ICON_PNG)
            self.root.iconphoto(True, self._icon)
        except Exception:
            pass
        # If you have an icon.ico in the same folder, use it (useful for PyInstaller --icon)
        ico_path = os.path.join(os.path.dirname(__file__), "icon.ico")
        if os.path.exists(ico_path):
            try:
                self.root.iconbitmap(ico_path)
            except Exception:
                pass

        # Layout
        container = ttk.Frame(self.root, padding=12)
        container.pack(fill=tk.BOTH, expand=True)

        header = ttk.Label(container, text="Static Web Hoster", style="Header.TLabel")
        header.pack(anchor=tk.W, pady=(0, 8))

        # Folder selection
        folder_frame = ttk.Frame(container)
        folder_frame.pack(fill=tk.X, pady=6)

        self.folder_button = ttk.Button(folder_frame, text="Vybrat složku s webem", command=self.choose_folder)
        self.folder_button.pack(side=tk.LEFT)

        self.dir_label = ttk.Label(folder_frame, text="Žádná složka vybrána", wraplength=280)
        self.dir_label.pack(side=tk.LEFT, padx=10)

        # Controls: port and buttons
        controls = ttk.Frame(container)
        controls.pack(fill=tk.X, pady=6)

        port_label = ttk.Label(controls, text="Port:")
        port_label.pack(side=tk.LEFT)

        self.port_var = tk.IntVar(value=DEFAULT_PORT)
        self.port_entry = ttk.Entry(controls, width=6, textvariable=self.port_var)
        self.port_entry.pack(side=tk.LEFT, padx=(6, 12))

        self.start_button = ttk.Button(controls, text="Start serveru", command=self.start_server, state=tk.DISABLED)
        self.start_button.pack(side=tk.LEFT)

        self.stop_button = ttk.Button(controls, text="Stop serveru", command=self.stop_server, state=tk.DISABLED)
        self.stop_button.pack(side=tk.LEFT, padx=6)

        self.open_button = ttk.Button(controls, text="Otevřít v prohlížeči", command=self.open_browser, state=tk.DISABLED)
        self.open_button.pack(side=tk.LEFT)

        # Status and progress
        status_frame = ttk.Frame(container)
        status_frame.pack(fill=tk.X, pady=(10, 0))

        self.status_label = ttk.Label(status_frame, text="Server not running")
        self.status_label.pack(side=tk.LEFT)

        self.progress = ttk.Progressbar(status_frame, mode="indeterminate", length=120)
        self.progress.pack(side=tk.RIGHT)

        # Window close handler
        self.root.protocol("WM_DELETE_WINDOW", self.on_closing)

        self.root.mainloop()

    def choose_folder(self):
        folder = filedialog.askdirectory()
        if folder:
            self.folder = folder
            self.start_button.config(state=tk.NORMAL)
            self.dir_label.config(text=f"Vybrána složka:\n{self.folder}")

    def start_server(self):
        if not hasattr(self, "folder") or not self.folder:
            messagebox.showwarning("No folder", "Please choose a folder first.")
            return
        try:
            self.port = int(self.port_var.get())
        except Exception:
            messagebox.showerror("Invalid port", "Port must be a number.")
            return

        # Prepare events and start server thread
        self._stop_requested.clear()
        self._server_ready.clear()

        self.start_button.config(state=tk.DISABLED)
        self.stop_button.config(state=tk.NORMAL)
        self.open_button.config(state=tk.NORMAL)
        self.status_label.config(text=f"Starting server on http://localhost:{self.port}...")
        self.progress.start(10)

        self.server_thread = threading.Thread(target=self.run_server, daemon=True)
        self.server_thread.start()

        # Wait briefly for server to bind; if it fails, rollback UI and inform user
        started = self._server_ready.wait(timeout=2)
        if not started:
            self.progress.stop()
            self.start_button.config(state=tk.NORMAL)
            self.stop_button.config(state=tk.DISABLED)
            self.open_button.config(state=tk.DISABLED)
            self.status_label.config(text="Server failed to start")
            messagebox.showerror("Server error", "Server failed to start. Check the port or folder and try again.")

    def stop_server(self):
        # Signal stop to run_server
        self._stop_requested.set()

        def shutdown_and_cleanup():
            try:
                # If server is already ready, ask it to shutdown
                if self.httpd:
                    self.httpd.shutdown()
                    self.httpd.server_close()
                else:
                    # Wait briefly for server to become ready then shutdown
                    if self._server_ready.wait(timeout=2):
                        if self.httpd:
                            self.httpd.shutdown()
                            self.httpd.server_close()
            except Exception:
                pass
            # Ensure thread termination
            if self.server_thread:
                try:
                    self.server_thread.join(timeout=3)
                except Exception:
                    pass
            # Update UI in main thread
            self.root.after(0, self._on_stopped_ui_update)

        threading.Thread(target=shutdown_and_cleanup, daemon=True).start()

    def _on_stopped_ui_update(self):
        self.server_thread = None
        self.httpd = None
        self.start_button.config(state=tk.NORMAL)
        self.stop_button.config(state=tk.DISABLED)
        self.open_button.config(state=tk.DISABLED)
        self.status_label.config(text="Server not running")
        self.progress.stop()
        self._server_ready.clear()
        self._stop_requested.clear()

    def run_server(self):
        try:
            os.chdir(self.folder)
            handler = http.server.SimpleHTTPRequestHandler
            socketserver.TCPServer.allow_reuse_address = True
            self.httpd = socketserver.TCPServer(("0.0.0.0", self.port), handler)
            # Signal that server is bound and ready
            self._server_ready.set()

            # If stop was requested before we began serving, shutdown immediately
            if self._stop_requested.is_set():
                try:
                    self.httpd.shutdown()
                    self.httpd.server_close()
                finally:
                    self._server_ready.clear()
                    self.httpd = None
                return

            self.httpd.serve_forever()
        except Exception as e:
            def _show_error():
                messagebox.showerror("Server error", str(e))
                # ensure UI resets
                self._on_stopped_ui_update()
            self.root.after(0, _show_error)
        finally:
            # cleanup
            try:
                if self.httpd:
                    self.httpd.server_close()
            except Exception:
                pass
            self._server_ready.clear()
            self.httpd = None
            # ensure UI updated
            self.root.after(0, self._on_stopped_ui_update)

    def open_browser(self):
        webbrowser.open(f"http://localhost:{self.port}")

    def on_closing(self):
        # Ensure server is stopped before exit
        self.stop_server()
        self.root.destroy()


if __name__ == "__main__":
    StaticHoster()
