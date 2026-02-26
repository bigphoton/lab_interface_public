# Script to set the biases on the waterloo box over PHP LR 26/07/17

import requests
import re
import os, json
import numpy as np
from time import sleep


import fig
try:
    from detectorConnection import mysocket as detect_o_tron
    from misc import data_folder
except:
    from . import detectorConnection


url = 'http://det.phy.bris.ac.uk'
REGEX = '\"(.*)\\n\"'

def get_bias(channel, verbose=False):
    # Get bias voltage
    command = '/detector_admin.php?cmd=bias_get&channel={}'.format(int(channel))
    response = requests.post(url + command)._content.decode('utf-8')
    if verbose: print(response)
    match = re.findall(REGEX, response)
    if match:
        return float(match[0])
    else:
        print ('No bias data for channel {} returned from the server.'.format(channel))
    


def set_bias(channel, voltage, verbose=False):
    # Set bias voltage
    if not -2.0 < voltage < 2.0:
        print ('Please set the voltage to an interval between -2 V to +2 V')
        return
    command = '/detector_admin.php?cmd=bias_set&channel={}&voltage={}'.format(channel, voltage)
    requests.post(url+command)
    if verbose: print('Bias voltage on channel {} set to {:.3f} V'.format(channel, get_bias(channel)))
    



if __name__ == '__main__':
      
    # SNSPDs channel for singles counts
    bias_ch1 = 15 # IMPORTANT CHECK WHICH CHANNEL THIS CORRESPONDS TO
    bias_ch2 = 16 # IMPORTANT CHECK WHICH CHANNEL THIS CORRESPONDS TO
      
    integration_time = 0.5
      
    print ('Initialising detector...')
    # Web server (detect_o_tron) settings
    msgbytes=int(4096)
    channels=[5, 6]
    coincs=[5, 6]
    histogram_windows_ns = 50
      
    TCP_IP = 'det.phy.bris.ac.uk'
    TCP_PORT = 8080
    thresholds=[0.20,0.20]
    delay=[0,0]
    window=256
    SNSPDs = detect_o_tron(
                         timeout = 5)
  
    # update timing settings
    try:
        SNSPDs.connect(TCP_IP, TCP_PORT)
        SNSPDs.update_timing_window(window)
    except:
        raise RuntimeError("A connection to %s couldn't be established" % (TCP_IP))
    
    
    
    channel1, channel2, times = [], [], [] 

#     try:
    # Initialise detector
    print ('starting')
    SNSPDs.send(json.dumps({'type':'setup'}))
    SNSPDs.recv(2048, verbose = False)
    SNSPDs.current_setup['poll_time'] = 0
    SNSPDs.send_setup()
    
    
    set_bias(bias_ch1, -0.7)
    set_bias(bias_ch2, -0.7)
    
    
    cryo_temp = 0.748
    biases = np.arange(0,-1.2,-0.02)
    
    
    
    print ('looping')
    for b in biases:
        
        # Jiggle biases
        set_bias(bias_ch1, 0.)
        set_bias(bias_ch2, 0.)
        
        
        set_bias(bias_ch1, b)
        set_bias(bias_ch2, b)
        
        
        tries = 0
        SNSPDs.send("counts")
        while tries < 200:
            tries += 1
            packet = SNSPDs.receive_packet(timeout = 3)
            if packet['type'] == 'counts':
                break
        
        sleep(0.3)
        
        tries = 0
        SNSPDs.send("counts")
        while tries < 200:
            tries += 1
            packet = SNSPDs.receive_packet(timeout = 3)
            if packet['type'] == 'counts':
                break
        
        ch1 = packet['counts'][5-1]
        ch2 = packet['counts'][6-1]
        collection_time = packet['span_time']
        
        print ('measured singles {:.2f}/{:.2f} as {:}, {:}'.format(b, min(biases), ch1, ch2))
        
        # Record
        channel1.append(ch1)
        channel2.append(ch2)
        times.append(collection_time)
    
          
    print ('Scan complete... logging data')
    
    f = fig.fig([biases, 
            [c/t for c,t in zip(channel1,times)],
            [c/t for c,t in zip(channel2,times)]])
    f.x_label = 'Bias Voltage (V)'
    f.y_label = 'Detector Counts (Hz)'
    f.plot(target = 'file', filename = "C:/Users/it062703-admin/Desktop/Data/Detectors/Dark counts/Dark counts vs bias.pdf")
    
    fig.write_to_csv(
        [(b,t,c1/t,c2/t) for b,t,c1,c2 in zip(biases, times, channel1, channel2)],
        filename = "C:/Users/it062703-admin/Desktop/Data/Detectors/Dark counts/Dark counts vs bias.csv",
        top_labels = ['Bias (V)','Integration time (s)','Channel 1 singles (Hz)','Channel 2 singles (Hz)'],
        metadata_kvps = {
            'Cryostate temperature (K)':cryo_temp,
            'Detector channel 1':channels[0],
            'Detector channel 2':channels[1]})
    
    f.plot(target = 'screen')
        
#     except:
#         print ('got error')
    
    
    print ('Resetting biases to -0.7 V.')
    set_bias(bias_ch1, -0.7)
    set_bias(bias_ch2, -0.7)
    
    print('Terminating detector connection.')
    SNSPDs.close()
     
 
