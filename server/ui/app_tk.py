"""server/ui/app_tk.py

Same live window as app.py, but built on tkinter (included with normal Python installs, no extra package).
Left click = destination | Right click = move the simulated tag (sim only) | C = clear trail | Q / Esc = quit.

WHAT IT DOES
  Same live window as app.py but built on tkinter, which comes with Python, so it works even when pygame cannot be installed.

HOW IT CONNECTS TO THE REST
  - Uses: the same modules as app.py
  - Started by: scripts/run_ui.py (automatic fallback, or with --tk)
"""

from __future__ import annotations
import threading

from server.config import load_context
from server.ingest import make_source
from server.navigation.astar import find_path
from server.pipeline import Engine
from server.storage.db import Database

PPM = 80


class _Shared:
    est = None
    true = None
    lock = threading.Lock()


def run(settings_path=None, record=False, max_frames=None):
    import tkinter as tk
    ctx = load_context(settings_path)
    grid = ctx.grid
    db = Database(ctx.db_path)
    fps = db.load_fingerprints(ctx.settings["map"]["floor"])
    db.close()
    engine = Engine(ctx, fps)
    source = make_source(ctx, realtime=True)
    is_sim = hasattr(source, "tag")
    state, stop = _Shared(), threading.Event()

    def worker():
        rec = sid = None
        if record:
            rec = Database(ctx.db_path)
            sid = rec.start_session("ui-live", ctx.settings["source"])
        try:
            for msg in source.messages():
                if stop.is_set():
                    break
                est = engine.process(msg)
                if rec:
                    rec.add_reading(sid, msg)
                    rec.add_estimate(sid, est)
                with state.lock:
                    state.est = est
                    state.true = source.tag.pos if is_sim else None
        finally:
            if rec:
                rec.close()
            source.close()

    threading.Thread(target=worker, daemon=True).start()

    W, H = int(grid.width_m * PPM), int(grid.height_m * PPM)
    root = tk.Tk()
    root.title("Indoor Positioning")
    canvas = tk.Canvas(root, width=W, height=H + 70, bg="#141418", highlightthickness=0)
    canvas.pack()
    c = grid.cell * PPM
    for r in range(grid.n_rows):
        for q in range(grid.n_cols):
            col = "#E1E1DC" if grid.is_free(r, q) else "#46464E"
            canvas.create_rectangle(q * c, r * c, (q + 1) * c - 1, (r + 1) * c - 1, fill=col, outline="")
    for p in fps:
        canvas.create_oval(p.x * PPM - 2, p.y * PPM - 2, p.x * PPM + 2, p.y * PPM + 2, fill="#AAAAAF", outline="")
    for a in ctx.ble_anchors:
        x, y = a.x * PPM, a.y * PPM
        canvas.create_polygon(x, y - 8, x - 7, y + 6, x + 7, y + 6, fill="#2850C8", outline="")
        canvas.create_text(x + 10, y - 8, text=a.id, anchor="w", fill="#142878", font=("Arial", 10, "bold"))
    canvas.create_rectangle(0, H, W, H + 70, fill="#14141A", outline="")
    status = canvas.create_text(8, H + 8, anchor="nw", fill="#EBEBEB", font=("Arial", 10), text="waiting for position fix...")
    status2 = canvas.create_text(8, H + 30, anchor="nw", fill="#EBEBEB", font=("Arial", 10), text="")
    canvas.create_text(8, H + 50, anchor="nw", fill="#8C8C96", font=("Arial", 9),
                       text="L-click: destination | R-click: move sim tag | C: clear trail | Q: quit")
    trail, dest, frames = [], [None], [0]

    def px(p):
        return p[0] * PPM, p[1] * PPM

    def to_m(ev):
        return ev.x / PPM, ev.y / PPM

    def left(ev):
        if ev.y < H:
            dest[0] = to_m(ev)

    def right(ev):
        if is_sim and ev.y < H:
            source.tag.target = to_m(ev)

    def key(ev):
        k = ev.keysym.lower()
        if k in ("q", "escape"):
            close()
        elif k == "c":
            trail.clear()

    def close():
        stop.set()
        root.destroy()

    def tick():
        canvas.delete("dyn")
        with state.lock:
            est, true = state.est, state.true
        pos = est.position if est else None
        if pos and (not trail or trail[-1] != pos):
            trail.append(pos)
            del trail[:-200]
        if len(trail) > 1:
            canvas.create_line(*[v for p in trail for v in px(p)], fill="#78BE78", width=2, tags="dyn")
        if pos and dest[0]:
            path = find_path(grid, pos, dest[0])
            if path and len(path) > 1:
                canvas.create_line(*[v for p in path for v in px(p)], fill="#F0BE00", width=4, tags="dyn")
        if dest[0]:
            x, y = px(dest[0])
            canvas.create_line(x - 7, y - 7, x + 7, y + 7, fill="#C82828", width=3, tags="dyn")
            canvas.create_line(x - 7, y + 7, x + 7, y - 7, fill="#C82828", width=3, tags="dyn")
        if est and est.trilat:
            x, y = px((est.trilat.x, est.trilat.y))
            canvas.create_oval(x - 9, y - 9, x + 9, y + 9, outline="#E68214", width=2, tags="dyn")
        if true:
            x, y = px(true)
            canvas.create_oval(x - 6, y - 6, x + 6, y + 6, outline="#2850C8", width=2, tags="dyn")
        if pos:
            x, y = px(pos)
            canvas.create_oval(x - 7, y - 7, x + 7, y + 7, fill="#1EA03C", outline="", tags="dyn")
            err = ""
            if true:
                err = f" | err {((pos[0] - true[0]) ** 2 + (pos[1] - true[1]) ** 2) ** 0.5:.2f} m"
            canvas.itemconfig(status, text=f"x={pos[0]:.2f} y={pos[1]:.2f} via {est.method} | beacons heard: {est.n_ble}{err}")
            wd = f" ({est.wifi_disagreement_m:.1f} m apart)" if est.wifi_disagreement_m is not None else ""
            canvas.itemconfig(status2, text=f"wifi check: {est.wifi_status}{wd} | latency {est.latency_ms:.1f} ms")
        frames[0] += 1
        if max_frames and frames[0] >= max_frames:
            close()
            return
        root.after(40, tick)

    canvas.bind("<Button-1>", left)
    canvas.bind("<Button-3>", right)
    canvas.bind("<Button-2>", right)
    root.bind("<Key>", key)
    root.protocol("WM_DELETE_WINDOW", close)
    print(f"Tk UI running | source={ctx.settings['source']} | fingerprints={len(fps)}")
    tick()
    root.mainloop()