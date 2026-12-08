"""One-time phone pairing controls inside the existing companion settings."""
import tkinter as tk
from tkinter import ttk


def show_pairing(parent, gateway):
    window = tk.Toplevel(parent)
    window.title("Project Aura · Pair phone")
    window.transient(parent.winfo_toplevel())
    body = ttk.Frame(window, padding=20)
    body.pack(fill="both", expand=True)
    ttk.Label(body, text="Connect your phone to Aura", font=("Segoe UI", 16, "bold")).pack(anchor="w")
    ttk.Label(body, text="Keep this PC on and both devices on the same network. In the phone app, choose Pair with PC.\n"
              "Use this link once within five minutes. Your account sign-in stays on this PC.", wraplength=570).pack(anchor="w", pady=10)
    uri = gateway.pairing_uri()
    try:
        import qrcode
        from PIL import ImageTk
        window.qr_image = ImageTk.PhotoImage(qrcode.make(uri, box_size=4, border=4).get_image())
        ttk.Label(body, image=window.qr_image).pack(pady=(0, 12))
    except ImportError:
        # Pairing links also work without the optional QR rendering dependency.
        pass
    text = tk.Text(body, width=70, height=5, wrap="char")
    text.insert("1.0", uri)
    text.configure(state="disabled")
    text.pack(fill="x")
    def copy():
        window.clipboard_clear()
        window.clipboard_append(uri)
        note.configure(text="Pairing link copied. Paste it into the phone app.")
    row = ttk.Frame(body)
    row.pack(fill="x", pady=12)
    ttk.Button(row, text="Copy pairing link", command=copy).pack(side="left")
    def revoke():
        gateway.identity.revoke()
        # The call guard performs the RPC stop without blocking this UI.
        gateway.request_stop("Phone access disconnected on PC")
        note.configure(text="Saved phone access and this pairing link were revoked.")
    ttk.Button(row, text="Revoke phone access", command=revoke).pack(side="left", padx=8)
    ttk.Button(row, text="Done", command=window.destroy).pack(side="right")
    note = ttk.Label(body, text="The link contains a temporary pairing key. Share it only with your phone.", wraplength=570)
    note.pack(anchor="w")
    window.bind("<Escape>", lambda _: window.destroy())
    return window
