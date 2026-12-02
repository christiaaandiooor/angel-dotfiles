#!/usr/bin/env python3
# ✧ vigila que la waybar (barra "top" y dock "dock") siempre esté en pantalla.
# Después de suspender, la pantalla se desconecta y reconecta y a veces la waybar
# se queda sin barras (o se muere). Si faltan, la reinicia. Log en ~/.cache/angel-waybar-guard.log
import json, os, socket, subprocess, threading, time

LOG = os.path.expanduser("~/.cache/angel-waybar-guard.log")
NS = {"top", "dock"}
lock = threading.Lock()
last_restart = 0.0

def log(msg):
    with open(LOG, "a") as f:
        f.write(time.strftime("%Y-%m-%d %H:%M:%S ") + msg + "\n")

def bars_ok():
    try:
        out = subprocess.run(["hyprctl", "layers", "-j"], capture_output=True, text=True, timeout=3).stdout
        d = json.loads(out)
    except Exception:
        return True  # si hyprctl falla, no hacemos nada
    found = {l["namespace"] for m in d.values() for lv in m["levels"].values() for l in lv}
    return NS <= found

def running():
    return subprocess.run(["pgrep", "-x", "waybar"], capture_output=True).returncode == 0

def restart(why):
    global last_restart
    with lock:
        if time.time() - last_restart < 15:
            return
        last_restart = time.time()
        log(f"reiniciando waybar ({why})")
        subprocess.run(["pkill", "-x", "waybar"])
        time.sleep(0.5)
        # vía Hyprland para que las apps abiertas desde el dock hereden su entorno
        subprocess.run(["hyprctl", "dispatch", 'hl.dsp.exec_cmd("waybar")'], capture_output=True)

def check(why):
    if running() and bars_ok():
        return
    time.sleep(5)  # por si alguien la está recargando a mano (SUPER+SHIFT+W, cambio de tema)
    if not running():
        restart(f"{why}: waybar no estaba corriendo")
    elif not bars_ok():
        restart(f"{why}: faltaban barras")

def events():
    path = f"{os.environ['XDG_RUNTIME_DIR']}/hypr/{os.environ['HYPRLAND_INSTANCE_SIGNATURE']}/.socket2.sock"
    while True:
        try:
            s = socket.socket(socket.AF_UNIX); s.connect(path)
            buf = b""
            while chunk := s.recv(4096):
                buf += chunk
                *lines, buf = buf.split(b"\n")
                for ln in lines:
                    ev = ln.split(b">>")[0]
                    if ev in (b"monitoradded", b"monitoraddedv2", b"monitorremoved", b"monitorremovedv2"):
                        log(f"evento {ev.decode()}")
                        # dale tiempo a waybar de recrear sus barras solita
                        threading.Timer(4, check, args=(ev.decode(),)).start()
        except Exception as e:
            log(f"socket2: {e}")
        time.sleep(3)

threading.Thread(target=events, daemon=True).start()
log("vigilante iniciado")
time.sleep(10)
while True:
    check("revisión")
    time.sleep(10)
