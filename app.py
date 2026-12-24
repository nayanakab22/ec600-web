from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse, PlainTextResponse
from fastapi.templating import Jinja2Templates
import os
import time

app = FastAPI()

# ============================================================
# T-Box move to the new platform (temporary)
# While tbox_installer.py is in this repo, T-Boxes on the OLD script get
# that installer as the answer to their data posts, and it is also served
# at /tbox/installer.py (the "ec_url" in version.json). The old script can
# save the wrong answer as main.py when it downloads while posting, so both
# answers are the same file. Delete tbox_installer.py to switch this off.
# ============================================================

INSTALLER = os.path.join(os.path.dirname(os.path.abspath(__file__)), "tbox_installer.py")


def installer_text():
    try:
        with open(INSTALLER, "rb") as f:
            return f.read()
    except OSError:
        return None


@app.get("/tbox/installer.py")
async def tbox_installer():
    data = installer_text()
    if data is None:
        return JSONResponse(status_code=404, content={"status": "error", "message": "no installer"})
    return PlainTextResponse(data)

templates = Jinja2Templates(directory="templates")


# ============================================================
# Latest T-Box data
# ============================================================

latest_data = {
    "tboxId": "",
    "data": {},
    "gps": {},
    "received_time": 0
}


# ============================================================
# Dashboard
# ============================================================

@app.get("/")
async def dashboard(request: Request):

    return templates.TemplateResponse(
        request=request,
        name="dashboard.html",
        context={
            "data": latest_data
        }
    )


# ============================================================
# Receive data from EC600
# ============================================================

@app.post("/api/data")
async def receive_data(request: Request):

    global latest_data

    try:

        body = await request.json()

        print("====================================")
        print("NEW EC600 DATA RECEIVED")
        print("====================================")
        print(body)

        # ----------------------------------------------------
        # ACTUAL format sent by the EC600 firmware:
        #
        # {
        #     "sv": "3.0",
        #     "Battery1": {...},
        #     "Battery2": {...},
        #     "IMEI": "...",
        #     "tboxId": "...",
        #     "server_time": 1759518796,
        #     "gps": {...}        <- optional, not sent yet
        # }
        #
        # Everything is flat (no nested "data" key), so we
        # store the whole body as "data" and just pull
        # tboxId/gps back out for convenience.
        # ----------------------------------------------------

        latest_data = {
            "tboxId": body.get("tboxId", ""),
            "data": body,
            "gps": body.get("gps", {}),
            "received_time": time.time()
        }

        # old script (server_time = seconds since start): answer with the installer
        st = body.get("server_time")
        old_script = not (isinstance(st, (int, float)) and st > 1000000000)
        data = installer_text() if old_script else None
        if data is not None:
            return PlainTextResponse(data)

        return {
            "status": "ok",
            "message": "Data received successfully"
        }

    except Exception as e:

        print("ERROR receiving data:")
        print(str(e))

        return JSONResponse(
            status_code=400,
            content={
                "status": "error",
                "message": str(e)
            }
        )


# ============================================================
# API - Get latest data
# ============================================================

@app.get("/api/data")
async def get_data():

    return latest_data


# ============================================================
# Health check
# ============================================================

@app.get("/health")
async def health():

    return {
        "status": "online"
    }
