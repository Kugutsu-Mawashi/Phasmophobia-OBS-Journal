import sys,json,threading
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from journal_bridge import State,make_handler
from http.server import ThreadingHTTPServer
if __name__ == '__main__':
    s=State();server=ThreadingHTTPServer(('127.0.0.1',0),make_handler(s));threading.Thread(target=server.serve_forever,daemon=True).start()
    print(server.server_port,flush=True)
    try:
     for line in sys.stdin:
      v=json.loads(line);s.publish(v);print("sample",flush=True)
    finally:server.shutdown();server.server_close()
