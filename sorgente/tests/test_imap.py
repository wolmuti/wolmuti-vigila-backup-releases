"""Il lettore IMAP contro un piccolo server vero, sulla rete locale."""
import re
import socketserver
import threading

import pytest

from vigila.config import Mailbox
from vigila.mail.imap_reader import ImapError, fetch_new, test_connection as login

from helpers import make_raw

MAILS = {5: make_raw("veeam@a.example", "[Success] Uno (1 VMs)", "Veeam", msgid="<1@t>"),
         9: make_raw("veeam@a.example", "[Failed] Due (1 VMs)", "Veeam\nError: disco pieno è", msgid="<2@t>")}


class Server(socketserver.StreamRequestHandler):
    commands: list[str] = []

    def handle(self):
        send = lambda x: self.wfile.write(x if isinstance(x, bytes) else (x + "\r\n").encode())  # noqa: E731
        send("* OK pronto")
        for line in self.rfile:
            tag, _, cmd = line.decode().strip().partition(" ")
            self.commands.append(cmd)
            up = cmd.upper()
            if up.startswith("CAPABILITY"):
                send("* CAPABILITY IMAP4rev1")
            elif up.startswith("LOGIN") and "giusta" not in cmd:
                send(f"{tag} NO [AUTHENTICATIONFAILED] Invalid credentials")
                continue
            elif up.startswith("LIST"):
                send('* LIST () "/" "INBOX"')
            elif up.startswith("EXAMINE"):
                send("* 2 EXISTS")
                send("* OK [UIDVALIDITY 77] ok")
            elif up.startswith("UID SEARCH"):
                m = re.search(r"UID (\d+):\*", cmd)
                low = int(m[1]) if m else 1
                # come i server veri: "N:*" restituisce sempre almeno l'ultima mail
                found = [u for u in MAILS if u >= low] or [max(MAILS)]
                send("* SEARCH " + " ".join(map(str, found)))
            elif up.startswith("UID FETCH"):
                for uid in map(int, cmd.split()[2].split(",")):
                    raw = MAILS[uid]
                    send(f'* 1 FETCH (UID {uid} INTERNALDATE "13-Dec-2026 02:14:00 +0000" BODY[] {{{len(raw)}}}')
                    send(raw)
                    send(")")
            elif up.startswith("LOGOUT"):
                send("* BYE")
                send(f"{tag} OK")
                return
            send(f"{tag} OK fatto")


@pytest.fixture
def mailbox():
    Server.commands = []
    with socketserver.ThreadingTCPServer(("127.0.0.1", 0), Server) as srv:
        srv.daemon_threads = True
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        yield Mailbox(name="m", host="127.0.0.1", port=srv.server_address[1], ssl=False, username="u",
                      password="giusta")
        srv.shutdown()


def test_reads_only_new_mails_and_changes_nothing(mailbox):
    assert login(mailbox) == ["INBOX"]
    got = list(fetch_new(mailbox, {}))
    assert [(f, v, u) for f, v, u, _ in got] == [("INBOX", 77, 5), ("INBOX", 77, 9)]
    assert got[1][3].subject == "[Failed] Due (1 VMs)" and "disco pieno è" in got[1][3].body
    assert [u for _, _, u, _ in fetch_new(mailbox, {"INBOX": (77, 5)})] == [9]
    assert list(fetch_new(mailbox, {"INBOX": (77, 9)})) == []
    assert not [c for c in Server.commands if re.match(r"(?i)(SELECT|UID STORE|UID MOVE|UID COPY|EXPUNGE)", c)]


def test_wrong_password(mailbox):
    mailbox.password = "sbagliata"
    with pytest.raises(ImapError, match="AUTHENTICATIONFAILED"):
        login(mailbox)
