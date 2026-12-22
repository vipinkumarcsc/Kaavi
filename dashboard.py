sudo cp /usr/local/bin/kaavi /usr/local/bin/kaavi-toolkit

sudo tee /usr/local/bin/kaavi > /dev/null <<'PY'
#!/usr/bin/env python3
import curses
import os
import time
import platform
import socket
import random
from datetime import datetime

VERSION = "0.2.0"

LOGS = [
    "KAAVI DARK OPS initialized",
    "Security monitoring engine online",
    "Local system telemetry acquired",
    "Network interface discovery complete",
    "Threat intelligence module standby",
    "TLS inspection module ready",
    "Authorized assessment mode active",
    "Monitoring system resource activity",
    "Security event correlation running",
    "Waiting for operator instructions"
]

def memory():
    try:
        data = open("/proc/meminfo").read()
        total = int(data.split("MemTotal:")[1].split()[0])
        available = int(data.split("MemAvailable:")[1].split()[0])
        used = total - available
        return used // 1024, total // 1024, used * 100 // total
    except Exception:
        return 0, 0, 0

def interfaces():
    try:
        result = []
        for line in open("/proc/net/dev").readlines()[2:]:
            name, values = line.split(":")
            fields = values.split()
            result.append((name.strip(), int(fields[0]), int(fields[8])))
        return result
    except Exception:
        return []

def bar(width, percent):
    width = max(1, width)
    filled = min(width, int(width * percent / 100))
    return "[" + "#" * filled + "-" * (width-filled) + "]"

def draw(stdscr):
    curses.curs_set(0)
    stdscr.nodelay(True)
    stdscr.keypad(True)

    curses.start_color()
    curses.use_default_colors()
    curses.init_pair(1, curses.COLOR_GREEN, -1)
    curses.init_pair(2, curses.COLOR_CYAN, -1)
    curses.init_pair(3, curses.COLOR_YELLOW, -1)
    curses.init_pair(4, curses.COLOR_RED, -1)
    curses.init_pair(5, curses.COLOR_WHITE, -1)

    logs = []
    tick = 0
    selected = 0
    menu = ["SYSTEM MONITOR", "NETWORK MONITOR",
            "SECURITY MODULES", "EXISTING KAAVI TOOLKIT", "EXIT"]

    while True:
        stdscr.erase()
        h, w = stdscr.getmaxyx()

        if h < 24 or w < 75:
            stdscr.addstr(1, 2, "Please maximize terminal (minimum 75x24).")
            stdscr.refresh()
            time.sleep(1)
            continue

        used, total, ram = memory()
        try:
            cpu = os.getloadavg()[0]
            cpu_percent = min(100, int(cpu / max(1, os.cpu_count()) * 100))
        except Exception:
            cpu_percent = 0

        now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        title = " K A A V I  //  D A R K   O P S "
        stdscr.attron(curses.color_pair(1) | curses.A_BOLD)
        stdscr.addstr(1, max(1, (w-len(title))//2), title)
        stdscr.attroff(curses.color_pair(1) | curses.A_BOLD)

        stdscr.attron(curses.color_pair(2))
        stdscr.addstr(3, 2, "DEFENSIVE SECURITY OPERATIONS CENTER")
        stdscr.attroff(curses.color_pair(2))
        stdscr.addstr(3, w-25, "VERSION " + VERSION)
        stdscr.addstr(4, 2, "HOST: " + socket.gethostname()[:25])
        stdscr.addstr(4, w-28, now)

        stdscr.attron(curses.color_pair(1))
        stdscr.addstr(6, 2, "+" + "-"*(w-4) + "+")
        stdscr.addstr(7, 2, "|" + " LIVE SYSTEM TELEMETRY ".ljust(w-4) + "|")
        stdscr.addstr(8, 2, "+" + "-"*(w-4) + "+")
        stdscr.attroff(curses.color_pair(1))

        stdscr.addstr(10, 4, "CPU LOAD")
        stdscr.addstr(11, 4, bar(25, cpu_percent) + f" {cpu_percent}%")
        stdscr.addstr(13, 4, "MEMORY")
        stdscr.addstr(14, 4, bar(25, ram) + f" {ram}%")
        stdscr.addstr(16, 4, f"RAM: {used} MB / {total} MB")

        stdscr.attron(curses.color_pair(2))
        stdscr.addstr(10, 43, "NETWORK INTERFACES")
        stdscr.attroff(curses.color_pair(2))
        net = interfaces()
        for i, (name, rx, tx) in enumerate(net[:5]):
            stdscr.addstr(12+i, 43,
                f"{name[:12]:12} RX {rx//1024:8} KB  TX {tx//1024:8} KB")

        left = max(20, w//2)
        stdscr.attron(curses.color_pair(1))
        stdscr.addstr(19, 2, "+" + "-"*(w-4) + "+")
        stdscr.addstr(20, 2, "|" + " OPERATION LOG ".ljust(w-4) + "|")
        stdscr.attroff(curses.color_pair(1))

        if tick % 3 == 0:
            logs.append(random.choice(LOGS))
            logs = logs[-5:]

        for i, log in enumerate(logs):
            stdscr.attron(curses.color_pair(1))
            stdscr.addstr(21+i, 4, f"[{datetime.now():%H:%M:%S}]")
            stdscr.attroff(curses.color_pair(1))
            stdscr.addstr(21+i, 17, log[:w-22])

        menu_y = h-4
        stdscr.attron(curses.color_pair(2))
        stdscr.addstr(menu_y, 2, "OPERATOR CONTROLS")
        stdscr.attroff(curses.color_pair(2))

        for i, item in enumerate(menu):
            label = f" {i+1}. {item} "
            x = 2 + i * max(13, (w-4)//5)
            if i == selected:
                stdscr.attron(curses.color_pair(1) | curses.A_REVERSE)
                stdscr.addstr(menu_y+1, x, label[:max(1,w-x-1)])
                stdscr.attroff(curses.color_pair(1) | curses.A_REVERSE)
            else:
                stdscr.addstr(menu_y+1, x, label[:max(1,w-x-1)])

        stdscr.addstr(h-1, 2, "UP/DOWN: Select   ENTER: Open   Q: Quit")
        stdscr.refresh()

        key = stdscr.getch()
        if key in (ord("q"), ord("Q")):
            break
        elif key == curses.KEY_UP:
            selected = (selected - 1) % len(menu)
        elif key == curses.KEY_DOWN:
            selected = (selected + 1) % len(menu)
        elif key in (10, 13, curses.KEY_ENTER):
            if selected == 4:
                break
            elif selected == 3:
                curses.endwin()
                os.system("/usr/local/bin/kaavi-toolkit")
                stdscr.clear()
                curses.curs_set(0)
                stdscr.nodelay(True)
        tick += 1
        time.sleep(0.35)

def main():
    try:
        curses.wrapper(draw)
    except KeyboardInterrupt:
        pass

if __name__ == "__main__":
    main()
PY

sudo chmod 755 /usr/local/bin/kaavi
hash -r
kaavi
