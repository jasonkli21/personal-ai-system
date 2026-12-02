"""Separate loopback peer for the joined strict-free acceptance witnesses."""

import http.client
import multiprocessing
from hashlib import sha256
from http.server import BaseHTTPRequestHandler, HTTPServer

import httpx
import pytest

from tests.test_inference_execution import response


def serve(observations):
    class Receiver(BaseHTTPRequestHandler):
        def log_message(self, _format, *args):
            pass

        def do_POST(self):
            body = self.rfile.read(int(self.headers["Content-Length"]))
            observations.send((self.path.rsplit(":", 1)[-1], sha256(body).hexdigest()))
            reply = response(httpx.Request("POST", f"https://fixture.invalid{self.path}"))
            self.send_response(reply.status_code)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(reply.content)))
            self.end_headers()
            self.wfile.write(reply.content)

    with HTTPServer(("127.0.0.1", 0), Receiver) as server:
        observations.send(server.server_port)
        server.serve_forever()


@pytest.fixture
def gemini_loopback_receiver():
    # Spawn rather than inheriting any PAS state, store connection, or auth fixture.
    context = multiprocessing.get_context("spawn")
    incoming, outgoing = context.Pipe(duplex=False)
    child = context.Process(target=serve, args=(outgoing,), daemon=True)
    child.start()
    outgoing.close()
    try:
        assert incoming.poll(10), "synthetic Gemini peer did not start"
        port = incoming.recv()

        def receive(request):
            # Keep the adapter's canonical request and fixed host. The injected
            # transport relays only its path and bytes to the independent peer.
            connection = http.client.HTTPConnection("127.0.0.1", port, timeout=3)
            try:
                connection.request("POST", request.url.path, body=request.content, headers={})
                reply = connection.getresponse()
                return httpx.Response(
                    reply.status, headers={"Content-Type": "application/json"}, content=reply.read()
                )
            finally:
                connection.close()

        def observed():
            arrivals = []
            while incoming.poll():
                arrivals.append(incoming.recv())
            return arrivals

        yield receive, observed
    finally:
        child.terminate()
        child.join(5)
        incoming.close()
