"""Account and Chrome management API routes."""
from fastapi import APIRouter

from bridge import is_port_open, XiaohongshuPublisher
from config import ACCOUNTS

router = APIRouter(tags=["accounts"])


@router.get("/accounts")
async def list_accounts():
    """Get basic account config."""
    return [{"name": k, **v} for k, v in ACCOUNTS.items()]


@router.get("/accounts/status")
async def accounts_status():
    """Check Chrome and login status for all accounts."""
    result = {}
    for name, cfg in ACCOUNTS.items():
        port = cfg["port"]
        chrome_running = is_port_open(port)
        logged_in = False
        if chrome_running:
            try:
                p = XiaohongshuPublisher(port=port, account_name=name)
                p.connect()
                logged_in = p.check_home_login()
                p.disconnect()
            except Exception:
                pass
        result[name] = {
            "port": port,
            "label": cfg["label"],
            "chrome_running": chrome_running,
            "logged_in": logged_in,
        }
    return result


@router.post("/accounts/{name}/chrome/start")
async def start_chrome(name: str):
    """Launch Chrome for an account."""
    from bridge import launch_chrome
    cfg = ACCOUNTS.get(name)
    if not cfg:
        from fastapi import HTTPException
        raise HTTPException(404, f"Account '{name}' not found")
    port = cfg["port"]
    launch_chrome(port=port, account=name)
    return {"status": "started", "port": port, "account": name}


@router.post("/accounts/{name}/chrome/stop")
async def stop_chrome(name: str):
    """Kill Chrome for an account."""
    from bridge import kill_chrome
    cfg = ACCOUNTS.get(name)
    if not cfg:
        from fastapi import HTTPException
        raise HTTPException(404, f"Account '{name}' not found")
    kill_chrome(cfg["port"])
    return {"status": "stopped", "port": cfg["port"], "account": name}
