"""
╔════════════════════════════╗
║      PROJET OSI CLIENT     ║
╚════════════════════════════╝
"""

import socket
import time
import pickle

class Client_App():

    def __init__(self,x):
        self.socket = None
        self.pseudo = None
        self.send_buffer = []
        self.recv_buffer = []
        self.last_loop_time = time.time()
        self.ip = x   # Ce x corespond à l'ip entrez par le client 
    
    def init_socket(self):
        self.socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        print("veuillez rentrer l'ip:")
        # input_ip = input()
        self.socket.connect((self.ip, 9999))
        self.socket.setblocking(False)
    
    def recv_data(self):
        try:
            data = self.socket.recv(2**13)
            if(data):
                self.recv_buffer.append(data)
                return True
            else:
                return False
        except BlockingIOError:
            return False
    
    def read_recv_buffer(self):
       ret = []
       for chunk in self.recv_buffer:
           while len(chunk) >= 4:
               length = int.from_bytes(chunk[:4], 'big')
               if len(chunk) < 4 + length:
                   break
               ret.append(pickle.loads(chunk[4:4+length]))
               chunk = chunk[4+length:]
       self.recv_buffer[:] = []
       return ret

    def push_send_buffer(self, code, payload):
        data = pickle.dumps({"code": int(code), "payload": payload})
        length = len(data).to_bytes(4, 'big')
        self.send_buffer.append(length + data)

    def send_data(self):
        try:
            for msg in self.send_buffer:
                self.socket.sendall(msg)
            self.send_buffer[:] = []
        except BlockingIOError:
            return

    def communicate(self):
        self.send_data()
        self.recv_data()
    

