"""Loopback-only synthetic role simulator. No AWS SDK or external service."""
from datetime import datetime, timezone
from http.server import HTTPServer, BaseHTTPRequestHandler
import json
from pathlib import Path
import secrets
from uuid import uuid4

from backend.api import Service, respond
from backend.access import Actor
from backend.events import consume
from backend.reports import local_day
from backend.retrieval import answer, classify
from backend.store import Memory


class Sandbox:
    def __init__(self):
        self.db = Memory()
        self.service = Service(self.db,answer)
        for course in ('net','cs'):
            for uid, name in [('a','Noa'), ('b','Dan'), ('c','Maya'), ('t','Instructor')]:
                self.db.put('class:'+course,'member:'+uid,
                            dict(role='teacher' if uid=='t' else 'student',name=name))

    def call(self, action, data):
        if action=='reset':
            self.__init__()
            return {}
        actor = Actor('a')
        if action in ('report','roster'):
            actor = Actor('t',True)
        if action=='report':
            today = local_day(datetime.now(timezone.utc).isoformat())
            data = dict(data,start=today,end=today)
        if action=='ask':
            data = dict(data,requestId=uuid4().hex)
        result = self.service.call(actor,action,data)
        if action=='ask':
            mid = data['requestId']
            message = dict(messageId=mid,body=json.dumps([data['course'],actor.sub,mid]))
            consume([message],self.db,classify)
        return result


class Handler(BaseHTTPRequestHandler):
    def log_message(self,*args):
        pass

    def send(self, status, data, mime, token=None):
        self.send_response(status)
        self.send_header('Content-Type',mime+'; charset=utf-8')
        self.send_header('Cache-Control','no-store')
        self.send_header('Content-Security-Policy',"default-src 'self'; frame-ancestors 'none'; base-uri 'none'")
        if token:
            self.send_header('Set-Cookie',f'demo={token}; Path=/; HttpOnly; SameSite=Strict')
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        path = self.path.split('?')[0]
        files = {'/':('index.html','text/html'),'/demo.js':('demo.js','text/javascript'),
                 '/demo.css':('demo.css','text/css')}
        if path not in files or self.headers.get('Host') != self.server.host:
            return self.send_error(404)
        name, mime = files[path]
        token = None
        if path == '/':
            token = secrets.token_hex(20)
            if len(self.server.sessions) >= 32:
                self.server.sessions.pop(next(iter(self.server.sessions)))
            self.server.sessions[token] = Sandbox()
        self.send(200,(Path(__file__).parent/'frontend'/name).read_bytes(),mime,token)

    def do_POST(self):
        from http.cookies import SimpleCookie
        cookie = SimpleCookie(self.headers.get('Cookie','')).get('demo')
        session = self.server.sessions.get(cookie.value) if cookie else None
        if (not session or self.headers.get('Host') != self.server.host or
                self.headers.get('Origin') != 'http://'+self.server.host):
            return self.send_error(403)
        size = self.headers.get('Content-Length','')
        if not size.isdecimal() or not 0 < int(size) <= 16384:
            return self.send_error(400)
        result = respond(lambda:session.call(self.path[1:],json.loads(self.rfile.read(int(size)))))
        self.send(result['statusCode'],result['body'].encode(),'application/json')


if __name__ == '__main__':
    with HTTPServer(('127.0.0.1',8769),Handler) as server:
        server.host = '127.0.0.1:8769'
        server.sessions = {}
        print('Open http://127.0.0.1:8769/')
        server.serve_forever()
