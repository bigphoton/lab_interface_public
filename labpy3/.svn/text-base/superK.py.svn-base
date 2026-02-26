import serial, visa, time
import fig, datetime, os
from collections import OrderedDict
import string, itertools


#===============================================================================
# Querying every permutation of two letters gives the following responses
# !!!! USE THESE WITH CAUTION !!!!
#
# ['ct', 'de', 'fa', 'hr', 'ia', 'la', 'lp', 'of', 'on', 'pa', 'sh', 'st', 'sx', 'xa']
# ['ct=37.8', 'de=0', 'fa=24995', 'hr= 362 h, 58 m', 'ia=2.295', 'la=25.30', 'lp=25.30', 'OK', 'OK', 'pa=102.3', 'sh=0', 'st=7', 'sx=7', 'xa=24.99']
#===============================================================================


class SuperK(object):
    baudrate = 115200
#     data_bits = 8
#     parity = None
#     stop_bits = 1
    
    def __init__(self, port='COM26'):
        self.timeout = 10000 # timeout in ms
        self.instr = serial.Serial(port,
                                 self.baudrate,
                                 timeout=self.timeout,
                                 )
        self.instr.close()
        self.instr.open()
    
    def send(self, command):
        string = command + '\r'
        self.instr.write(string.encode('ascii'))
    
    def parse(self, response):
        response = response.strip()
#         print ('resp:', response ,'.')
        
        try:
            if 'hr' in response:
                return response[4:]
            elif response in ['OK', '', '?', 'A', 'B', 'C', 'D', 'E', 'F']:
                return response
            elif '.' in response:
                return float(response[3:])
            else:
                return int(response[3:])
        except:
            return response
        
    def recv(self):
        # Read from port
        response = ''
        
        # Check if there's anything in the input buffer
        while self.instr.in_waiting > 0:
            # Get a line from the receive buffer
            char = self.instr.read().decode('ascii')
            response += char
        
        return self.parse(response)
    
    def temperature(self):
        # not sure if which one is the temperature command!
        return self.query('ct')
    
    def temperature2(self):
        return self.query('la')
    
    def temperature3(self):
        return self.query('lp')
    
    def temperature4(self):
        return self.query('xa')
    
    def query(self, command):
        self.send(command)
        time.sleep(0.05)
        resp = self.recv()
        return resp
    
    def total_time_running(self):
        return self.query('hr')
    
    def turn_off(self):
        return self.query('off')
    
    def turn_on(self):
        return self.query('on')
    
    def shutter_status(self):
        return self.query('sh')
    
    def open_shutter(self):
        return self.query('sh 0')
    
    def close_shutter(self):
        return self.query('sh 1')
    
    def rep_rate(self):
        return self.query('fa')
    
    def laser_status(self):
        return self.query('st')
    
    def __del__(self):
        self.instr.close()

    def query_every_command(self):
        '''Hack to find all of the usable command string'''
        alphabet = string.ascii_lowercase
        commands,responses = [], []
        for pair in itertools.permutations(alphabet, r=2):
            cmd = ''.join(pair)
            resp = self.query(cmd)
            if resp not in ['','?']:
                print (cmd, resp)
                commands.append(cmd)
                responses.append(resp)
            
        print (commands)
        print (responses)

def timestamp():
    return datetime.datetime.now().strftime('%Y-%m-%d %H-%M-%S')

def log(filename, timeout = 1.0, port = 'COM26'):

    sk = SuperK()
    
    if os.path.exists(filename):
        filename = filename.split('.csv')[0]
        filename += ' ' + timestamp() + '.csv'
    
    
    file = open(filename, 'a')
    header = 'Timestamp, Repetition Rate (Hz), Status Code'
    file.write(header + '\n')

    print (header)
    
    while True:
        try:
            status = sk.laser_status()
            rep_rate = sk.rep_rate()
            line = '{:},{:},{:}'.format(timestamp(), rep_rate, status)
            
            print (line)
            file.write(line + '\n')
            file.flush()
            time.sleep(timeout)
        except:
            file.close()
            plot_log(filename)
            break

    print ('Done !')

def string_to_datetime(string):
    date, _time = string.split(' ')
    year, month, day = date.split('-')
    hour, minute, second = _time.split('-')
    dt = datetime.datetime(year=int(year), month=int(month), day=int(day), hour=int(hour), minute=int(minute), second=int(second))
    return dt
    
def plot_log(filename=''):
    with open(filename, 'r') as f:
        data = f.readlines()[1:]
    
    t_start = string_to_datetime(data[0].split(',')[0])
    time_elapsed, rep_rate = [], []
    for line in data:
        t, r, e = line.split(',')
        
        rep_rate.append(int(r)/1e3)
        time_elapsed.append((string_to_datetime(t) - t_start).total_seconds()/60.)
    
    plot = fig.fig(time_elapsed, rep_rate)
    plot.x_label = 'Time elapsed (minutes)'
    plot.y_label = 'Repetition rate (kHz)'
    
    plot.plot(target = 'file', filename = filename.split('.')[0] + '.pdf')
    
    
if __name__ == '__main__':
    sk = SuperK()
#     print(sk.total_time_running())


    ## TEST THE TEMPERATURE SENSOR COMMAND ##
    t = time.time()
    times = []
    t1, t2, t3, t4 = [], [], [], []
    while time.time() - t < 40:
        t1.append(sk.temperature())
        t2.append(sk.temperature2())
        t3.append(sk.temperature3())
        t4.append(sk.temperature4())
        times.append(time.time() - t)
        print ('t1',t1[-1])
        print ('t2',t2[-1])
        print ('t3',t3[-1])
        print ('t4',t4[-1])
        print ()
        time.sleep(0.25)
    
    plot = fig.fig([(times, t1), (times, t2), (times,t3), (times, t4)])
    plot.legend = ['t{}'.format(i+1) for i in range(4)]
    plot.plot()
        

#     print(sk.query('t1'))
#     print (sk.rep_rate())
#     print (sk.shutter_status())
#     print (sk.laser_status())
#     sk.query_every_command()
    
    
#     path = '/Users/it062703-admin/Dropbox/SWIR/Experiments/Apparatus/SuperK'
#     fn = 'stability_log.csv'
#     log(os.path.join(path, fn))
    
#     plot_log(os.path.join(path,fn))
    