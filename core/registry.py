import importlib
import pkgutil
from dataclasses import dataclass, field
from typing import Callable

from .store import secret


@dataclass
class Platform:
    name: str
    label: str
    fields: list
    check: Callable
    publish: Callable
    needs_image: bool = False
    emoji: str = "🔗"

    def configured(self):
        return all(secret(f) for f in self.fields)


@dataclass
class Intent:
    name: str
    keywords: list
    handler: Callable
    desc: str = ""


@dataclass
class Agent:
    name: str
    label: str
    desc: str
    run: Callable


class Registry:
    def __init__(self):
        self.platforms, self.intents, self.agents = {}, {}, {}
        self.jobs, self.routers, self.loaded = [], [], []

    def platform(self, name, *, label, fields, check, publish, needs_image=False, emoji="🔗"):
        self.platforms[name] = Platform(name, label, fields, check, publish, needs_image, emoji)

    def intent(self, name, *, keywords, handler, desc=""):
        self.intents[name] = Intent(name, keywords, handler, desc)

    def agent(self, name, *, label, desc, run):
        self.agents[name] = Agent(name, label, desc, run)

    def job(self, name, *, every_minutes, run):
        self.jobs.append({"name": name, "every": every_minutes, "run": run, "last": None})

    def router(self, r):
        self.routers.append(r)


registry = Registry()


def load_plugins():
    """Every plugins/*.py (not starting with _) exposing register(registry) is loaded.
    A broken plugin is reported but never stops the app."""
    import plugins
    for m in sorted(pkgutil.iter_modules(plugins.__path__), key=lambda x: x.name):
        if m.name.startswith("_"):
            continue
        try:
            importlib.import_module(f"plugins.{m.name}").register(registry)
            registry.loaded.append({"name": m.name, "ok": True})
        except Exception as e:
            registry.loaded.append({"name": m.name, "ok": False, "error": str(e)[:120]})
