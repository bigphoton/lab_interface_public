# -*- coding: utf-8 -*-
"""
Created on Tue Oct 04 13:21:27 2016

@author: jk5430
"""

from __future__ import division

import socket
import json
from time import time
# from sys import getsizeof
# from gevent.ares import channel

class mysocket:
    '''demonstration class only
      - coded for clarity, not efficiency
    '''

    def __init__(self, sock=None):
        if sock is None:
            self.sock = socket.socket(
                socket.AF_INET, socket.SOCK_STREAM)
        else:
            self.sock = sock

    def connect(self, host, port):
        self.sock.connect((host, port))

    def send(self, msg):
        totalsent = 0
        while totalsent < len(msg):
            sent = self.sock.send(str.encode(msg[totalsent:]))
            if sent == 0:
                raise RuntimeError("socket connection broken")
            totalsent = totalsent + sent

    def recv(self, msglen):#, integration_time=None, display_channel_counts=True, channels=[5, 6], display_raw_data=False):
        '''
        Input:
            msglen              - (int) max message length in bytes
            integration_time    - (int/float) max length of time to get data in seconds
            display_channel_counts - (bool)
            channels            - (list(int)) channels to output counts from
            display_raw_data    - (bool) output raw byte strings from server
        Return:
            chunks - (list(dict)) raw data as returned from server
        '''
        chunks = []
        bytes_recd = 0
#         start_time = time()
        while bytes_recd < msglen:
            chunk = str(self.sock.recv(min(msglen - bytes_recd, 2048)))
#             if display_raw_data:
#             print ('\'' + chunk + '\'')
            if chunk == '':
                raise RuntimeError("socket connection broken")
            done = 0
            end = 0
            items_found = 0
            # Look for { ... } pairs, and consider them to be complete messages
            while not done:
                start = chunk.find('{', end);
                if (start >= 0):
                    end = chunk.find('}', start)
                    if (end >= 0):
                        json_str = chunk[start:end+1]
                        json_data = json.loads(json_str, "utf-8")
                        print ("data: ",json_data)
#                         try:
#                             if display_channel_counts and channels:
#                                 self.display_singles(channels, json_data)
#                         except:
#                             print("Counts were not returned from server...")
#                         print (getsizeof(json_data))
                        items_found += 1
                        chunks.append(json_data)
                        
                    else:
                        done = 1
                            
                else:
                    done = 1
            bytes_recd = bytes_recd + len(chunk)
#             if display_raw_data:
#                 print (items_found)
#             if integration_time is not None:
#                 if (time() - start_time) > integration_time:
#                     print ("The integration time of {} s was exceeded.".format(integration_time))
#                     break
#                 if bytes_recd > msglen:
#                     print ("The message length exceeded the limit of {} bytes.".format(msglen))
#             
        return chunks

    def close(self):
        self.sock.close()
    
#     def display_singles(self, channels, json_data):
#         string = "Channel {}: {},\t"*len(channels)
#         counts = json_data["counts"]
#         channel_counts = []
#         for c in channels:
#             channel_counts.append(c)
#             channel_counts.append(counts[c-1])
#         print ("Singles\t\t", string.format(*channel_counts))
# 
#     def display_coincidences(self, channels, json_data):
#         string = "Channel {}: {},\t"*len(channels)
#         counts = json_data["coincidence"]
#         channel_counts = []
#         for c in channels:
#             channel_counts.append(c)
#             channel_counts.append(counts[c-1])
#         print ("Coincidences\t", string.format(*channel_counts))
            
        
class NoServerError(Exception):
    def __init__(self, msg):
        self.msg = msg
    def __str__(self):
        return repr(self.msg)
    

if __name__ == '__main__':
    
    TCP_IP = 'det.phy.bris.ac.uk'
    TCP_PORT = 8080
    
    ms = mysocket()
    try:
        ms.connect(TCP_IP, TCP_PORT)
    except:
        raise NoServerError("Connection to the server failed!")
    
    message = ''
    ms.send(message)

    active_channels = [1,2,3,4]
    print([(1 << (chan - 1)) for chan in active_channels])
    active_channel_bits = sum([(1 << (chan - 1)) for chan in active_channels])
	
    input_threshold = -0.2
    coincidence_window = 256.0
    message = 'active_channels ' + str(active_channel_bits) + ' ' + str(input_threshold) + ' ' + str(coincidence_window)
    print ('sending: ' + message)
    ms.send(message)
    
    # Note SWIR Detector channels 5 and 6 are swapped over.
    channels = [5]
    max_bytes = 4096
    data = ms.recv(max_bytes)#, channels = channels, display_raw_data=False, display_channel_counts=True)

    ms.close()
    
    print ("received data:", data)
#     print ("singles on channel {}: {}".format(channels[0], data[-1]["counts"][channels[0]-1]))
    times, counts = [], []
    for d in data:
        if d["type"] == "counts":
            print (d["counts"][channels[0]-1])
            counts.append(d["counts"][channels[0]-1])
            times.append(d["span_time"])
        else:
            print ("no counts in data chunk")
    if counts:
        counts_per_sec = sum(counts)/sum(times)
        print ("Counts per second: ",counts_per_sec)
    else:
        print ("No data returned")
    