import json
import threading
import unittest
from http.server import ThreadingHTTPServer
from unittest.mock import patch
from urllib.request import Request, urlopen

from app import Handler


class ComparisonTransport(unittest.TestCase):
    def test_model_and_capture_are_per_request(self):
        def stream(provider,prompt,usage,*,model):
            yield json.dumps({'op':'panel','id':'p','kind':'array','title':model,'values':['A']})
            usage({'output_tokens':15})

        with ThreadingHTTPServer(('127.0.0.1',0),Handler) as server, patch('app.stream_http',side_effect=stream) as transport:
            thread=threading.Thread(target=server.serve_forever,daemon=True)
            thread.start()
            origin='http://127.0.0.1:'+str(server.server_port)
            try:
                for name in ['gpt-6-luna','gpt-6-sol']:
                    payload=dict(provider='direct',session='branch',text='Test',scene=[],recent=[name],model=name,capture=True)
                    request=Request(origin+'/api/turn',json.dumps(payload).encode(),headers={'Origin':origin,'Content-Type':'application/json'})
                    with urlopen(request) as res:
                        events=[json.loads(line) for line in res]
                    self.assertEqual(events[0]['model'],name)
                    self.assertEqual(json.loads(events[0]['prompt'])['recent'],[name])
                    self.assertEqual(events[-1]['usage']['output_tokens'],15)
                    self.assertEqual(json.loads(events[-1]['output'])['title'],name)
                self.assertEqual(transport.call_count,2)
            finally:
                server.shutdown()
