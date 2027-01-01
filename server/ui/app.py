"""server/ui/app.py

Bare-minimum Pygame window: room, anchors, live position, path to a clicked destination.

Left click  = set destination        Right click = move the simulated tag (sim only)
C = clear trail      Q / Esc = quit
Dot colours: green = final position, orange ring = trilateration, blue = true sim position.

WHAT IT DOES
  Live window using pygame: room, beacons, fingerprint spots, live position dot, trail and an A* route to the spot you click. A background thread runs the pipeline while the main thread draws.

HOW IT CONNECTS TO THE REST
  - Uses: config.py, ingest/ (source), pipeline.py (Engine), navigation/astar.py, storage/db.py
  - Started by: scripts/run_ui.py (if pygame/pygame-ce is installed)
"""

from __future__ import annotations
import threading
import time

from server.config import load_context
from server.ingest import make_source
from server.navigation.astar import find_path
from server.pipeline import Engine
from server.storage.db import Database

PPM = 80  # pixels per metre


class _Shared:
    est = None
    true = None
    lock = threading.Lock()


def run(settings_path=None, record=False, max_frames=None):
    import pygame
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

    pygame.init()
    W, H = int(grid.width_m * PPM), int(grid.height_m * PPM)
    screen = pygame.display.set_mode((W, H + 70))
    pygame.display.set_caption("Indoor Positioning")
    font = pygame.font.SysFont(None, 22)
    clock = pygame.time.Clock()
    px = lambda p: (int(p[0] * PPM), int(p[1] * PPM))
    trail, dest, frames = [], None, 0
    print(f"UI running | source={ctx.settings['source']} | fingerprints={len(fps)}")

    running = True
    while running:
        for ev in pygame.event.get():
            if ev.type == pygame.QUIT or (ev.type == pygame.KEYDOWN and ev.key in (pygame.K_q, pygame.K_ESCAPE)):
                running = False
            elif ev.type == pygame.KEYDOWN and ev.key == pygame.K_c:
                trail.clear()
            elif ev.type == pygame.MOUSEBUTTONDOWN and ev.pos[1] < H:
                m = (ev.pos[0] / PPM, ev.pos[1] / PPM)
                if ev.button == 1:
                    dest = m
                elif ev.button == 3 and is_sim:
                    source.tag.target = m

        with state.lock:
            est, true = state.est, state.true
        pos = est.position if est else None
        if pos and (not trail or trail[-1] != pos):
            trail.append(pos)
            del trail[:-200]

        screen.fill((30, 30, 34))
        for r in range(grid.n_rows):
            for c in range(grid.n_cols):
                col = (70, 70, 78) if not grid.is_free(r, c) else (225, 225, 220)
                pygame.draw.rect(screen, col, (c * grid.cell * PPM, r * grid.cell * PPM,
                                               grid.cell * PPM - 1, grid.cell * PPM - 1))
        for p in fps:
            pygame.draw.circle(screen, (170, 170, 175), px((p.x, p.y)), 2)
        for a in ctx.ble_anchors:
            x, y = px((a.x, a.y))
            pygame.draw.polygon(screen, (40, 90, 200), [(x, y - 8), (x - 7, y + 6), (x + 7, y + 6)])
            screen.blit(font.render(a.id, True, (20, 40, 120)), (x + 8, y - 8))
        if len(trail) > 1:
            pygame.draw.lines(screen, (120, 190, 120), False, [px(p) for p in trail], 2)
        if pos and dest:
            path = find_path(grid, pos, dest)
            if path and len(path) > 1:
                pygame.draw.lines(screen, (240, 190, 0), False, [px(p) for p in path], 4)
        if dest:
            d = px(dest)
            pygame.draw.line(screen, (200, 40, 40), (d[0] - 7, d[1] - 7), (d[0] + 7, d[1] + 7), 3)
            pygame.draw.line(screen, (200, 40, 40), (d[0] - 7, d[1] + 7), (d[0] + 7, d[1] - 7), 3)
        if est and est.trilat:
            pygame.draw.circle(screen, (230, 130, 20), px((est.trilat.x, est.trilat.y)), 9, 2)
        if true:
            pygame.draw.circle(screen, (40, 90, 200), px(true), 6, 2)
        if pos:
            pygame.draw.circle(screen, (30, 160, 60), px(pos), 7)

        pygame.draw.rect(screen, (20, 20, 24), (0, H, W, 70))
        if est and pos:
            err = f" | err {((pos[0]-true[0])**2+(pos[1]-true[1])**2)**0.5:.2f} m" if true else ""
            l1 = f"x={pos[0]:.2f} y={pos[1]:.2f} floor={est.floor} via {est.method} | beacons heard: {est.n_ble}{err}"
            l2 = f"wifi check: {est.wifi_status}" + (f" ({est.wifi_disagreement_m:.1f} m apart)" if est.wifi_disagreement_m is not None else "") + f" | latency {est.latency_ms:.1f} ms"
        else:
            l1, l2 = "waiting for position fix...", "(no fingerprints? run scripts/run_survey.py. Trilateration needs >=3 beacons)"
        screen.blit(font.render(l1, True, (235, 235, 235)), (8, H + 8))
        screen.blit(font.render(l2, True, (235, 235, 235)), (8, H + 30))
        screen.blit(font.render("L-click: destination | R-click: move sim tag | C: clear trail | Q: quit", True, (140, 140, 150)), (8, H + 50))
        pygame.display.flip()
        clock.tick(30)
        frames += 1
        if max_frames and frames >= max_frames:
            running = False
    stop.set()
    time.sleep(0.2)
    pygame.quit()