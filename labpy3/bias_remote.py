from __future__ import division, print_function
import requests, re, os
import numpy as np
from time import sleep


url = 'http://det.phy.bris.ac.uk'
REGEX = '\"(.*)\\n\"'
MAXVOLTAGE= 2.25 # Volts
MAXCURRENT = 25  # micro Amps

def get_bias_SRS(channel, verbose=False):
    # Get bias voltage OLD PHOTONSPOT SYSTEM
    # NOTE: return value from get bias is only to 1 significant figure
    command = '/detector_admin.php?cmd=bias_get&channel={:}'.format(int(channel))
    response = requests.post(url + command)._content.decode('utf-8')
    match = re.findall(REGEX, response)
    if match:
        bias = float(match[0])
        if verbose:
            print(bias)
        return float(match[0])
    else:
        print ('No bias data for channel {:} returned from the server.'.format(channel))
    

def set_bias_SRS(channel, voltage, verbose=False):
    # Set bias voltage OLD PHOTONSPOT SYSTEM
    # NOTE: return value from get bias is only to 1 significant figure
    if not -MAXVOLTAGE <= voltage <= MAXVOLTAGE:
        print ('Please set the voltage to an interval between -%s V to +%s V' % (MAXVOLTAGE, MAXVOLTAGE))
        return
    command = '/detector_admin.php?cmd=bias_set&channel={:}&voltage={:}'.format(channel, voltage)
    requests.post(url+command)
    if verbose:
        print('Bias voltage on channel {:} set to {:.3f} V'.format(channel, get_bias(channel)))


    
def get_bias(channel, verbose=False):
    # Get bias currents NEW PHOTONSPOT SYSTEM
    command = '/bias.php?cmd=bias_get&channel={}'.format(int(channel))
    response = requests.post(url + command)._content.decode('utf-8')
    match = re.findall(REGEX, response)
    if match:
        bias = float(match[0])
        return bias
    else:
        print ('No bias data for channel {:} returned from the server.'.format(channel))


def get_bias_all(verbose=False):
    # Get all bias currents NEW PHOTONSPOT SYSTEM
    command = '/bias.php?cmd=bias_get_all'
    response = requests.post(url + command)._content.decode('utf-8')
    match = re.findall(REGEX, response)
    if match:
        bias = [float(m) for m in match[0][1:-1].split(',')]
        if verbose:
            print(bias)
        return bias
    else:
        print ('No bias data for channel {:} returned from the server.'.format(channel))


def set_bias(channel, current_uA, verbose=False):
    # Set bias current NEW PHOTONSPOT SYSTEM
    # Channel is either int (1-16) or channel string i.e. CTRL2_A1
    if not -MAXCURRENT <= current_uA <= MAXCURRENT:
        print ('Please set the voltage to an interval between -%s uA to +%s uA' % (MAXCURRENT, MAXCURRENT))
        return
    command = '/bias.php?cmd=bias_set&channel={:}&current={:}'.format(channel, current_uA)
    requests.post(url+command)
    if verbose:
        print('Bias current on channel {:} set to {:.3f} uA'.format(channel, get_bias(channel)))


def delatch(channel):
    # Delatch the channel
    command = '/bias.php?cmd=delatch&channel={:}'.format(channel)
    requests.post(url+command)


if __name__ == '__main__':
    get_bias_all(verbose = True)

