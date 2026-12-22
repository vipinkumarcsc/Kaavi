
#!/usr/bin/env python3
import curses
import os
import time
import math
import socket
import random
import shutil
from datetime import datetime

VERSION = "1.0.0"

GREEN = 1
CYAN = 2
YELLOW = 3
RED = 4
WHITE = 5
DIM = 6

SCENES = [
    "COMMAND CENTER",
    "CYBER RADAR",
    "NETWORK INTELLIGENCE",
    "THREAT MONITOR",
]

LOGS = [
    "SYSTEM TELEMETRY UPDATED",
    "NETWORK INTERFACE STATUS CHECKED",
    "SECURITY MONITORING ACTIVE",
    "LOCAL HOST INSPECTION COMPLETE",
    "TRAFFIC COUNTERS SYNCHRONIZED",
    "THREAT ANALYSIS ENGINE STANDBY",
    "TLS INSPECTION MODULE READY",
    "AUTHORIZED RECON MODULE READY",
    "SYSTEM INTEGRITY MONITOR RUNNING",
    "OPERATIONS CENTER ONLINE",
]

def read_memory():
    try:
        data = {}
        with open("/proc/meminfo") as f:
            for line in f:
                key, value = line.split(":", 1)
                data[key] = int(value.strip().split()[0])
        total = data["MemTotal"]
        available = data["MemAvailable"]
        used = total - available
        return used // 1024, total // 1024, used * 100 / total
    except Exception:
        return 0, 0, 0

def read_cpu():
    try:
        with open("/proc/stat") as f:
            values = list(map(int, f.readline().split()[1:]))
        idle = values[3] + values[4]
        total = sum(values)
        return total, idle
    except Exception:
        return 0, 0

def read_network():
    result = []
    try:
        with open("/proc/net/dev") as f:
            for line in f.readlines()[2:]:
                name, values = line.split(":")
                fields = list(map(int, values.split()))
                result.append({
                    "name": name.strip(),
                    "rx": fields[0],
                    "tx": fields[8]
                })
    except Exception:
        pass
    return result

def box(stdscr, y, x, h, w, title, color=GREEN):
    if h < 3 or w < 4:
        return
    stdscr.attron(curses.color_pair(color))
    stdscr.addstr(y, x, "+" + "-" * (w - 2) + "+")
    for i in range(1, h - 1):
        stdscr.addstr(y+i, x, "|")
        stdscr.addstr(y+i, x+w-1, "|")
    stdscr.addstr(y+h-1, x, "+" + "-" * (w - 2) + "+")
    stdscr.addstr(y, x+2, " " + title[:max(0,w-6)] + " ")
    stdscr.attroff(curses.color_pair(color))

def put(stdscr, y, x, text, color=WHITE, width=None):
    h, w = stdscr.getmaxyx()
    if y < 0 or y >= h or x < 0 or x >= w:
        return
    text = str(text)
    if width is not None:
        text = text[:width]
    text = text[:max(0, w-x-1)]
    try:
        stdscr.attron(curses.color_pair(color))
        stdscr.addstr(y, x, text)
        stdscr.attroff(curses.color_pair(color))
    except curses.error:
        pass

def bar(percent, width=20):
    percent = max(0, min(100, percent))
    count = int(width * percent / 100)
    return "[" + "#" * count + "." * (width-count) + "]"

def draw_radar(stdscr, cy, cx, radius, frame):
    h, w = stdscr.getmaxyx()
    for angle in range(0, 360, 5):
        rad = math.radians(angle)
        x = int(cx + math.cos(rad) * radius)
        y = int(cy + math.sin(rad) * radius * 0.48)
        if 0 <= y < h and 0 <= x < w:
            try:
                stdscr.addch(y, x, ".")
            except curses.error:
                pass

    for r in range(1, radius+1):
        angle = math.radians(frame % 360)
        x = int(cx + math.cos(angle) * r)
        y = int(cy + math.sin(angle) * r * 0.48)
        if 0 <= y < h and 0 <= x < w:
            put(stdscr, y, x, "*", CYAN)

    for a in [35, 145, 255]:
        rad = math.radians(a)
        x = int(cx + math.cos(rad) * radius * 0.7)
        y = int(cy + math.sin(rad) * radius * 0.34)
        if 0 <= y < h and 0 <= x < w:
            put(stdscr, y, x, "+", YELLOW)

def draw_topology(stdscr, y, x, width, frame):
    nodes = [
        (x+5, y+3, "LOCAL"),
        (x+width//2, y+1, "GATEWAY"),
        (x+width-8, y+3, "REMOTE"),
        (x+width//2, y+6, "MONITOR"),
    ]
    for nx, ny, name in nodes:
        put(stdscr, ny, nx, "[ " + name + " ]", CYAN)

    lines = [
        (nodes[0], nodes[1]),
        (nodes[1], nodes[2]),
        (nodes[0], nodes[3]),
        (nodes[2], nodes[3]),
    ]

    for index, (a, b) in enumerate(lines):
        ax, ay, _ = a
        bx, by, _ = b
        steps = max(abs(bx-ax), abs(by-ay), 1)
        for i in range(steps):
            px = int(ax + (bx-ax)*i/steps)
            py = int(ay + (by-ay)*i/steps)
            if (i + frame//3 + index) % 4 == 0:
                put(stdscr, py, px, "*", YELLOW)
            else:
                put(stdscr, py, px, ".", GREEN)

def draw_header(stdscr, frame, scene):
    h, w = stdscr.getmaxyx()
    title = "K A A V I   //   D A R K   O P S   X"
    put(stdscr, 1, max(2,(w-len(title))//2), title, GREEN)
    put(stdscr, 3, 2, "DEFENSIVE CYBER OPERATIONS PLATFORM", CYAN)
    put(stdscr, 3, w-27, "VERSION " + VERSION, YELLOW)
    put(stdscr, 4, 2, "HOST: " + socket.gethostname(), WHITE)
    put(stdscr, 4, w-27, datetime.now().strftime("%H:%M:%S"), WHITE)
    put(stdscr, 6, 2, "ACTIVE SCENE: " + scene, GREEN)
    put(stdscr, 6, w-27, "FRAME: " + str(frame), CYAN)
    put(stdscr, 7, 2, "=" * (w-4), GREEN)

def scene_command(stdscr, y, x, width, frame):
    used, total, ram = read_memory()
    cpu_total, cpu_idle = read_cpu()
    time.sleep(0.05)
    new_total, new_idle = read_cpu()

    if new_total > cpu_total:
        cpu = 100 * (1 - (new_idle-cpu_idle)/(new_total-cpu_total))
    else:
        cpu = 0

    box(stdscr, y, x, 9, width, "SYSTEM INTELLIGENCE")
    put(stdscr, y+2, x+3, "CPU LOAD     " + bar(cpu) + f" {cpu:.1f}%", CYAN)
    put(stdscr, y+4, x+3, "MEMORY       " + bar(ram) + f" {ram:.1f}%", GREEN)
    put(stdscr, y+6, x+3, f"RAM USED: {used} MB / {total} MB", WHITE)

def scene_radar(stdscr, y, x, width, height, frame):
    box(stdscr, y, x, height, width, "TACTICAL RADAR")
    cy = y + height//2
    cx = x + width//2
    radius = max(3, min(width//2-4, height*2-5))
    draw_radar(stdscr, cy, cx, radius, frame)

def scene_network(stdscr, y, x, width, height, frame):
    box(stdscr, y, x, height, width, "NETWORK INTELLIGENCE")
    draw_topology(stdscr, y+2, x+2, width-4, frame)
    interfaces = read_network()
    row = y+9
    for item in interfaces[:max(0,height-11)]:
        put(stdscr, row, x+3,
            f"{item['name']:<12} RX {item['rx']//1024:>9} KB  TX {item['tx']//1024:>9} KB",
            GREEN)
        row += 1

def scene_threat(stdscr, y, x, width, height, frame):
    box(stdscr, y, x, height, width, "SECURITY INTELLIGENCE")
    items = [
        ("LOCAL SYSTEM TELEMETRY", "ACTIVE", GREEN),
        ("NETWORK VISIBILITY", "ACTIVE", GREEN),
        ("TLS INSPECTION", "READY", CYAN),
        ("AUTHORIZED RECON", "READY", CYAN),
        ("ANOMALY ANALYSIS", "STANDBY", YELLOW),
        ("SECURITY ALERTS", "MONITORING", GREEN),
    ]
    for i, (name, state, color) in enumerate(items):
        put(stdscr, y+2+i*2, x+4, name, WHITE)
        put(stdscr, y+2+i*2, x+width-18, "["+state+"]", color)

def draw_logs(stdscr, y, x, width, logs):
    box(stdscr, y, x, 8, width, "LIVE OPERATIONS FEED")
    for i, entry in enumerate(logs[-5:]):
        put(stdscr, y+2+i, x+3, entry, GREEN, width-6)

def main(stdscr):
    curses.curs_set(0)
    curses.start_color()
    curses.use_default_colors()

    curses.init_pair(GREEN, curses.COLOR_GREEN, -1)
    curses.init_pair(CYAN, curses.COLOR_CYAN, -1)
    curses.init_pair(YELLOW, curses.COLOR_YELLOW, -1)
    curses.init_pair(RED, curses.COLOR_RED, -1)
    curses.init_pair(WHITE, curses.COLOR_WHITE, -1)
    curses.init_pair(DIM, curses.COLOR_BLUE, -1)

    stdscr.nodelay(True)
    stdscr.keypad(True)

    frame = 0
    scene = 0
    auto = True
    last_scene = time.monotonic()
    logs = []
    last_log = 0

    while True:
        stdscr.erase()
        h, w = stdscr.getmaxyx()

        if h < 26 or w < 85:
            put(stdscr, 2, 2, "MAXIMIZE TERMINAL: MINIMUM 85x26", RED)
            stdscr.refresh()
            time.sleep(1)
            continue

        now = time.monotonic()

        if auto and now-last_scene >= 8:
            scene = (scene+1) % len(SCENES)
            last_scene = now

        draw_header(stdscr, frame, SCENES[scene])

        top = 9
        left = 2
        gap = 2
        panel_width = (w-6)//2
        panel_height = max(10, (h-20)//2)

        if scene == 0:
            scene_command(stdscr, top, left, panel_width, frame)
            scene_network(stdscr, top, left+panel_width+gap,
                          panel_width, panel_height+2, frame)
            scene_radar(stdscr, top+panel_height+3, left,
                        panel_width, panel_height, frame)
            scene_threat(stdscr, top+panel_height+3,
                         left+panel_width+gap, panel_width,
                         panel_height, frame)

        elif scene == 1:
            scene_radar(stdscr, top, left, w-4, h-19, frame)

        elif scene == 2:
            scene_network(stdscr, top, left, w-4, h-19, frame)

        else:
            scene_threat(stdscr, top, left, w-4, h-19, frame)

        logs.append(
            f"[{datetime.now():%H:%M:%S}] " + random.choice(LOGS)
        )
        logs = logs[-5:]
        draw_logs(stdscr, h-9, 2, w-4, logs)

        mode = "AUTO" if auto else "MANUAL"
        put(stdscr, h-1, 2,
            f"1-4 SCENES | A AUTO:{mode} | LEFT/RIGHT | Q EXIT",
            CYAN)

        stdscr.refresh()

        key = stdscr.getch()
        if key in (ord("q"), ord("Q")):
            break
        elif key in (ord("a"), ord("A")):
            auto = not auto
            last_scene = time.monotonic()
        elif key in (ord("1"), ord("2"), ord("3"), ord("4")):
            scene = int(chr(key))-1
            auto = False
        elif key == curses.KEY_RIGHT:
            scene = (scene+1) % len(SCENES)
            auto = False
        elif key == curses.KEY_LEFT:
            scene = (scene-1) % len(SCENES)
            auto = False

        frame += 1
        time.sleep(0.12)

if __name__ == "__main__":
    curses.wrapper(main)
