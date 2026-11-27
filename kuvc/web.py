"""Small helpers shared by the KU-VC web apps (demo home, student wallet, verifier desks).

Each app runs as its own service on its own port; this module only provides the shared
page frame (kuvc/templates/site_base.html) and static files. No data is shared.
"""
import time
from pathlib import Path

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

import kuvc
from . import config
from .credentials import CREDENTIAL_TYPES, label

KUVC_DIR = Path(kuvc.__file__).resolve().parent


def setup(app: FastAPI, app_dir: Path, site_app: str) -> Jinja2Templates:
    """Mount /static/ku (+ the app's own /static) and return templates that can extend site_base.html."""
    app.mount("/static/ku", StaticFiles(directory=KUVC_DIR / "static"), name="ku-static")
    if (app_dir / "static").is_dir():
        app.mount("/static", StaticFiles(directory=app_dir / "static"), name="static")
    templates = Jinja2Templates(directory=[app_dir / "templates", KUVC_DIR / "templates"])
    templates.env.globals.update(config=config, label=label, CREDENTIAL_TYPES=CREDENTIAL_TYPES,
                                 site_app=site_app, asset_v=f"{kuvc.__version__}-{int(time.time())}")
    return templates
