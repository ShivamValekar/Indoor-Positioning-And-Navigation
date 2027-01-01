"""server/ingest/__init__.py

WHAT IT DOES
  `make_source(ctx)` builds the message source chosen in settings.yaml (`source: sim | serial | udp`). Every source gives the same thing: a stream of `TagMessage` objects.

HOW IT CONNECTS TO THE REST
  - Builds: simulator.py, serial_reader.py, udp_listener.py
  - Used by: scripts/run_survey.py, run_live.py, evaluate.py, ui/app.py, ui/app_tk.py
"""

from server.config import Context


def make_source(ctx: Context, name=None, realtime=True, seed=None):
    """Build the message source chosen in settings.yaml (or `name`): sim | serial | udp."""
    name = name or ctx.settings["source"]
    if name == "sim":
        from server.ingest.simulator import SimulatedSource
        return SimulatedSource.from_context(ctx, realtime=realtime, seed=seed)
    if name == "serial":
        from server.ingest.serial_reader import SerialSource
        return SerialSource(**ctx.settings["serial"])
    if name == "udp":
        from server.ingest.udp_listener import UdpSource
        return UdpSource(**ctx.settings["udp"])
    raise ValueError(f"unknown source '{name}' (use sim | serial | udp)")