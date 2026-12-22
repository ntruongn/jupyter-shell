"""Interactive terminal for a token-authenticated Jupyter Server."""
import argparse
import re
import shlex
import uuid
import codecs
import getpass
import ipaddress
import json
import os
import shutil
import socket
import sys
from contextlib import contextmanager
from urllib.error import HTTPError
from urllib.parse import quote, urlsplit
from urllib.request import Request, ProxyHandler, HTTPRedirectHandler, build_opener

from websockets.sync.client import connect
from websockets.exceptions import WebSocketException


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args):
        return None


def server_urls(url, allow_http_lan=False):
    u = urlsplit(url.strip())
    if not u.hostname or u.username is not None or u.query or u.fragment or '\\' in url:
        raise ValueError("Use the server URL without credentials, query or fragment.")
    endpoint = u.netloc
    if u.scheme != "https" and not (u.scheme == "http" and u.hostname in
                                    ("localhost", "127.0.0.1", "::1")):
        if u.scheme != "http" or not allow_http_lan:
            raise ValueError("HTTPS required. For trusted private IPv4 only, use --allow-http-lan.")
        # Pin both transports to the checked address, keeping the original Host.
        try:
            records = socket.getaddrinfo(u.hostname, u.port, socket.AF_INET, socket.SOCK_STREAM)
        except socket.gaierror as err:
            raise ValueError(f"Cannot resolve {u.hostname} to IPv4: {err}") from err
        addresses = [ipaddress.IPv4Address(record[4][0]) for record in records]
        networks = [ipaddress.ip_network(net) for net in
                    ("10.0.0.0/8", "172.16.0.0/12", "192.168.0.0/16")]
        if not addresses or not all(any(addr in net for net in networks) for addr in addresses):
            raise ValueError("HTTP only allowed for private LAN addresses.")
        endpoint = str(addresses[0]) + (f":{u.port}" if u.port is not None else "")
        print("Warning: HTTP and WS send token and terminal traffic unencrypted.", file=sys.stderr)
    path = u.path.rstrip('/').removesuffix('/lab')
    return f"{u.scheme}://{u.netloc}{path}", f"{u.scheme}://{endpoint}{path}"


def base_url(url, allow_http_lan=False):
    return server_urls(url, allow_http_lan)[0]


@contextmanager
def keyboard():
    if os.name == 'nt':
        import ctypes
        import msvcrt
        from ctypes import wintypes
        k = ctypes.WinDLL('kernel32', use_last_error=True)
        k.GetStdHandle.restype = wintypes.HANDLE
        saved = []
        try:
            for idx, flags, remove in [(-11, 5, 0), (-10, 512, 7)]:
                h = wintypes.HANDLE(k.GetStdHandle(idx))
                mode = wintypes.DWORD()
                if not k.GetConsoleMode(h, ctypes.byref(mode)) or not k.SetConsoleMode(
                        h, (mode.value | flags) & ~remove):
                    raise OSError("Use Windows Terminal with VT input support.")
                saved.append((h, mode.value))

            def read():
                if not msvcrt.kbhit():
                    return ''
                char = msvcrt.getwch()
                if char in ('\0', '\xe0'):
                    return {'H':'\x1b[A', 'P':'\x1b[B', 'M':'\x1b[C', 'K':'\x1b[D',
                            'S':'\x1b[3~', 'G':'\x1b[H', 'O':'\x1b[F'}.get(msvcrt.getwch(), '')
                return '\x7f' if char == '\b' else char
            yield read
        finally:
            for h, mode in reversed(saved):
                k.SetConsoleMode(h, mode)
    else:
        import select
        import termios
        import tty
        fd = sys.stdin.fileno()
        old = termios.tcgetattr(fd)
        decoder = codecs.getincrementaldecoder('utf8')('replace')

        def read():
            if not select.select([fd], [], [], 0)[0]:
                return ''
            data = os.read(fd, 4096)
            return decoder.decode(data) if data else '\x1d'
        try:
            tty.setraw(fd)
            yield read
        finally:
            termios.tcsetattr(fd, termios.TCSADRAIN, old)


def interact(ws):
    size = None
    with keyboard() as read:
        while True:
            current = shutil.get_terminal_size()
            if current != size:
                size = current
                ws.send(json.dumps(['set_size', size.lines, size.columns, 0, 0]))
            try:
                keys = read()
            except KeyboardInterrupt:
                keys = '\x03'
            if '\x1d' in keys:
                return
            if keys:
                ws.send(json.dumps(['stdin', keys]))
            try:
                msg = json.loads(ws.recv(timeout=0 if keys else 0.015))
            except TimeoutError:
                continue
            if msg[0] == 'stdout':
                sys.stdout.write(msg[1])
                sys.stdout.flush()
            elif msg[0] == 'disconnect':
                return


def one_command(ws, command):
    # A fresh POSIX terminal. Split the sentinel so input echo cannot match it.
    tag = uuid.uuid4().hex
    quoted = shlex.quote(command)
    line = (f"stty -echo; t='{tag[:16]}''{tag[16:]}'; "
            "printf '%sSTART\\n' \"$t\"; "
            f"sh -c {quoted} </dev/null; "
            "printf '%sEND%d\\n' \"$t\" \"$?\"; exit\r")
    ws.send(json.dumps(['stdin', line]))
    buf = ''
    started = False
    while True:
        try:
            msg = json.loads(ws.recv(timeout=0.5))
        except TimeoutError:
            continue
        if msg[0] == 'disconnect':
            raise OSError('Terminal closed before reporting exit status.')
        if msg[0] != 'stdout':
            continue
        buf += msg[1]
        if not started:
            match = re.search(tag + r'START\r?\n', buf)
            if not match:
                buf = buf[-64:]
                continue
            buf = buf[match.end():]
            started = True
        match = re.search(tag + r'END(\d+)\r?\n', buf)
        if match:
            print(buf[:match.start()].replace('\r\n', '\n'), end='', flush=True)
            return int(match.group(1))
        pos = buf.find(tag)
        if pos < 0:
            pos = len(buf)
            for n in range(min(len(buf), len(tag)-1), 0, -1):
                if buf.endswith(tag[:n]):
                    pos -= n
                    break
            if pos and buf[pos-1] == '\r':
                pos -= 1
        print(buf[:pos].replace('\r\n', '\n'), end='', flush=True)
        buf = buf[pos:]


def run():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('-url', '--url', default=os.getenv('JUPYTER_URL'))
    group = parser.add_mutually_exclusive_group()
    group.add_argument('--list', action='store_true', help='list terminals')
    group.add_argument('-term', '--term', '--attach', dest='attach', metavar='NAME', help='resume a terminal')
    parser.add_argument('--allow-http-lan', action='store_true',
                        help='allow unencrypted HTTP/WS on trusted private IPv4 networks')
    group.add_argument('-c', '--command', help='run one POSIX shell command and return')
    parser.add_argument('-token', '--token', help='API token (prefer hidden prompt or JUPYTER_TOKEN)')
    parser.add_argument('cmd', nargs=argparse.REMAINDER, help='command and arguments, after options')
    args = parser.parse_args()
    if args.cmd:
        if args.attach is not None or args.list or args.command is not None:
            parser.error('choose one of a positional command, -c, -term or --list')
        cmd = args.cmd[1:] if args.cmd[0] == '--' else args.cmd
        if not cmd:
            parser.error('missing command')
        args.command = cmd[0] if len(cmd) == 1 else shlex.join(cmd)
    base, endpoint = server_urls(args.url or input('Jupyter URL: '), args.allow_http_lan)
    direct = base.startswith('http://')
    opener = build_opener(NoRedirect(), *([ProxyHandler({})] if direct else []))
    if not (args.command is not None or args.list) and not (sys.stdin.isatty() and sys.stdout.isatty()):
        raise ValueError('Run in an interactive terminal.')
    token = args.token or os.getenv('JUPYTER_TOKEN') or getpass.getpass('API token: ')
    if not token.strip():
        raise ValueError('An API token is required.')
    headers = {'Authorization': 'token ' + token.strip()}
    server = urlsplit(base)
    http_headers = {**headers, 'Host': server.netloc} if direct else headers
    if args.attach:
        name = args.attach
    else:
        req = Request(endpoint + '/api/terminals', data=None if args.list else b'{}',
                      headers={**http_headers, 'Content-Type': 'application/json'})
        with opener.open(req, timeout=15) as response:
            result = json.load(response)
        if args.list:
            print(json.dumps(result, indent=2))
            return
        name = result['name']
    if args.command is None:
        print(f'Terminal {name!r} | Ctrl+] detach | exit closes the shell', flush=True)
    url = 'ws' + base[4:] + '/terminals/websocket/' + quote(name, safe='')
    try:
        sock = None
        if endpoint != base:
            target = urlsplit(endpoint)
            sock = socket.create_connection((target.hostname, target.port or 80), timeout=15)
        origin = f'http://{server.netloc}' if direct else None
        with connect(url, sock=sock, origin=origin, proxy=None if direct else True, additional_headers=headers,
                     open_timeout=15, close_timeout=2) as ws:
            if args.command is not None:
                return one_command(ws, args.command)
            interact(ws)
    finally:
        if args.command is not None:
            req = Request(endpoint + '/api/terminals/' + quote(name, safe=''),
                          method='DELETE', headers=http_headers)
            try:
                opener.open(req, timeout=8).close()
            except HTTPError as err:
                if err.code != 404:
                    print(f'Check terminal {name!r}: HTTP {err.code}', file=sys.stderr)
            except OSError as err:
                print(f'Check terminal {name!r}: {err}', file=sys.stderr)


def main():
    try:
        return run()
    except (KeyboardInterrupt, EOFError):
        return 130
    except HTTPError as err:
        print(f'HTTP {err.code}. Check URL, API token and terminal permissions.', file=sys.stderr)
        return 1
    except (OSError, WebSocketException, ValueError, KeyError, TypeError) as err:
        print(f'Connection error: {err}', file=sys.stderr)
        return 1



if __name__ == '__main__':
    sys.exit(main())
