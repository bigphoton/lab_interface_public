# Script to set the biases on the waterloo box over PHP LR 26/07/17

import requests
import re
import os
import numpy as np
from time import sleep

try:
	from fig import fig
except:
	from .fig import fig

try:
    from detectorConnection import mysocket as detect_o_tron
    from misc import data_folder
except:
    from . import detectorConnection


# Dictionary mapping detector input number to bias output address
# Updated 13/09/2017 by JWS
# Should be 1:1 mapping now since new PhotonSpot system installed 10/02/19 LR

# channel_bias_dict = {
# 	11:9,
# 	12:10,
# 	15:11,
# 	16:12,
# 	2:13,
# 	1:14,
# 	6:15,
# 	5:16,
# 	9:1,
# 	10:2,
# 	13:3,
# 	14:4,
# 	3:5,
# 	4:6,
# 	7:7,
# 	8:8
# }

url = 'http://det.phy.bris.ac.uk'
REGEX = '\"(.*)\\n\"'
MAXVOLTAGE= 2.25 # Volts
MAXCURRENT = 25  # micro Amps

def get_bias_old(channel, verbose=False):
    # Get bias voltage
    command = '/detector_admin.php?cmd=bias_get&channel={}'.format(int(channel))
    response = requests.post(url + command)._content.decode('utf-8')
    if verbose: print(response)
    match = re.findall(REGEX, response)
    if match:
        return float(match[0])
    else:
        print ('No bias data for channel {} returned from the server.'.format(channel))
    


def set_bias_old(channel, voltage, verbose=False):
    # Set bias voltage
    if not -MAXVOLTAGE <= voltage <= MAXVOLTAGE:
        print ('Please set the voltage to an interval between -%s V to +%s V' % (MAXVOLTAGE, MAXVOLTAGE))
        return
    command = '/detector_admin.php?cmd=bias_set&channel={}&voltage={}'.format(channel, voltage)
    requests.post(url+command)
    if verbose: print('Bias voltage on channel {} set to {:.3f} V'.format(channel, get_bias(channel)))


    
def get_bias(channel, verbose=False):
    # Get bias voltage
    command = '/bias.php?cmd=bias_get&channel={}'.format(int(channel))
    response = requests.post(url + command)._content.decode('utf-8')
    if verbose: print(response)
    match = re.findall(REGEX, response)
    if match:
        return float(match[0])
    else:
        print ('No bias data for channel {:} returned from the server.'.format(channel))
    


def set_bias(channel, current_uA, verbose=False):
    # Set bias voltage
    if not -MAXCURRENT <= current_uA <= MAXCURRENT:
        print ('Please set the voltage to an interval between -%s uA to +%s uA' % (MAXCURRENT, MAXCURRENT))
        return
    command = '/bias.php?cmd=bias_set&channel={}&voltage={}'.format(channel, voltage)
    requests.post(url+command)
    if verbose: print('Bias voltage on channel {} set to {:.3f} uA'.format(channel, get_bias(channel)))
    



if __name__ == '__main__':
    ch1, ch2 = 5, 6
    voltage_ch1, voltage_ch2 = 2.0, 2.2

    bias_ch1 = channel_bias_dict[ch1]
    bias_ch2 = channel_bias_dict[ch2]
    
    set_bias(bias_ch1, voltage_ch1)
    set_bias(bias_ch2, voltage_ch2)

    print('bias on channel {} = {}V'.format(ch1, get_bias(channel_bias_dict[ch1])))
    print('bias on channel {} = {}V'.format(ch2, get_bias(channel_bias_dict[ch2])))


    # set bias range to scan
#     biases = np.arange(-1.5, -0.8, 0.1)[::-1]
#     print('Bias voltages:', biases, '')
      
#     # SNSPDs channel for singles counts
#     bias_ch1 = 15 # IMPORTANT CHECK WHICH CHANNEL THIS CORRESPONDS TO
#     bias_ch2 = 16 # IMPORTANT CHECK WHICH CHANNEL THIS CORRESPONDS TO
      
#     integration_time = 0.5
      
#     print ('Initialising detector...')
#     # Web server (detect_o_tron) settings
#     msgbytes=int(4096)
#     channels=[5, 6]
#     coincs=[5, 6]
#     histogram_windows_ns = 50
      
#     TCP_IP = 'det.phy.bris.ac.uk'
#     TCP_PORT = 8080
#     thresholds=[0.20,0.20]
#     delay=[0,0]
#     window=256
#     SNSPDs = detect_o_tron(sock = None, channels= channels, biases=thresholds,
#                          delay=delay, coincidence=channels, window=window,
#                          histogram_channels = channels, histogram_windows_ns = histogram_windows_ns)
#     UNITS = 'counts/s'
  
#     # update timing settings
#     try:
#         SNSPDs.connect(TCP_IP, TCP_PORT)
#         SNSPDs.update_timing_window(window)
#     except:
#         raise RuntimeError("A connection to %s couldn't be established" % (TCP_IP))
          
#     try:
#         counts = SNSPDs.singles(channels=channels[0], inttime=integration_time)[0]
#         print( 'singles from detector server channel {} is {:.2f}'.format(channels[0], counts) )
#     except:
#         SNSPDs.close()
#         raise RuntimeError("No counts were returned from the server %s" % (TCP_IP))
     
# #     channel1, channel2, times = [], [], [] 
#     take_max_val = False
#     try:
        
#         SNSPDs.recv(2048)
#         SNSPDs.current_setup['poll_time'] = 0.1
#         SNSPDs.send_setup()
        
#         for V in [0.2]:#[0.05*i for i in range(6)]:
            
#             print ('Setting threshold voltage to {:.2f} V'.format(V))
#             channel1, channel2, times = [], [], []
            
#             for chan in channels:
#                 SNSPDs.current_setup['input_threshold_volts'][chan-1] = V
#             SNSPDs.send_setup()
            
#             for b in [-0.8]*10:
#                 set_bias(bias_ch1, 0.)
#                 set_bias(bias_ch2, 0.)
                
#                 sleep(2.0)
#                 print ('Setting bias to {:.4f} V'.format(b))
#                 set_bias(bias_ch1, b)
#                 set_bias(bias_ch2, b)
                
#                 sleep(2.0)
#                 print ('Collecting singles counts from detector server\n\n')
                
#                 if take_max_val:
#                     cts, tms = [], []
#                     for _ in range(3):
#                         counts, collection_time = SNSPDs.singles(channels, inttime=integration_time, return_span=True)
#                         cts.append(counts)
#                         tms.append(collection_time)
                    
#                     cts = np.array(cts)
#                     tms = np.array(tms)
                    
#                     counts = cts/tms
#                     idx1 = abs(counts[:,0] - max(counts[:,0])).argmin()
#                     idx2 = abs(counts[:,1] - max(counts[:,1])).argmin()
                    
#                     ch1, ch2 = counts[idx1,0], counts[idx2, 1]
#                     # TODO: Think about span times being different for ch1, ch2
#                     collection_time = tms[idx1]
#                 else:
#                     counts, collection_time = SNSPDs.singles(channels, inttime=integration_time, return_span=True)
#                     ch1, ch2 = counts
#                 channel1.append(ch1/collection_time)
#                 channel2.append(ch2/collection_time)
#                 times.append(collection_time)
#             filename = 'SNSPDs_Bias_vs_Counts_channel_{}_threshold_{}V_1.pdf'
#             path = os.path.join(data_folder(), 'Spectra', 'SNSPD_efficiency', filename)
              
#             print ('Scan complete... logging data')
#             # 0.753 T1K
#             for counts, c in zip([channel1, channel2], range(len(channels))):
#                 f = fig([range(10), counts])
#                 f.x_label = 'Bias Voltage (V)'
#                 f.y_label = 'Detector Counts (Hz)'
#                 f.plot(target='file', filename=path.format(channels[c], V))
#                 f.write_to_csv(metadata_kvps = dict(histogram_windows_ns = histogram_windows_ns,
#                                                     TCP_IP = TCP_IP,
#                                                     TCP_PORT = TCP_PORT,
#                                                     threshold = thresholds[c],
#                                                     delay = delay,
#                                                     window = window,
#                                                     detector = 'Photon Spot',
#                                                     channel = channels[c],
#                                                     integration_time = integration_time,
#                                                     temperature_T1K = 0.753,
#                                                     collection_times = times))
#     except:
#         print('Terminating detector connection.')
#         SNSPDs.close()
#         raise
      
#     #===========================================================================
#     # filename = 'SNSPDs_Bias_vs_Counts_channel_{}_threshold.pdf'
#     # path = os.path.join(data_folder(), 'Spectra', 'SNSPD_efficiency', filename)
#     #   
#     # print ('Scan complete... logging data')
#     # # 0.753 T1K
#     # for counts, c in zip([channel1, channel2], range(len(channels))):
#     #     f = fig([biases, counts])
#     #     f.x_label = 'Bias Voltage (V)'
#     #     f.y_label = 'Detector Counts (Hz)'
#     #     f.plot(target='file', filename=path.format(channels[c]))
#     #     f.write_to_csv(metadata_kvps = dict(histogram_windows_ns = histogram_windows_ns,
#     #                                         TCP_IP = TCP_IP,
#     #                                         TCP_PORT = TCP_PORT,
#     #                                         threshold = thresholds[c],
#     #                                         delay = delay,
#     #                                         window = window,
#     #                                         detector = 'Photon Spot',
#     #                                         channel = channels[c],
#     #                                         integration_time = integration_time,
#     #                                         temperature_T1K = 0.753,
#     #                                         collection_times = times))
#     #===========================================================================
          
#     print ('Bias voltage scan finished OK.')
    
#     set_bias(bias_ch1, -0.7, verbose=True)
#     set_bias(bias_ch2, -0.5)
     
 
