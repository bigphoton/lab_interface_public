''' Talks to DAC

TODO: Load/Save presets from/to file
TODO:

'''

from numpy import array, nan
from traits.api import Bool, Int
from traits.api import Float, Instance, Button, String, on_trait_change, Array, Enum, Range, Dict, Str, HasTraits
from traitsui.api import View, Item, Group, HGroup, BooleanEditor, TextEditor, RangeEditor, Handler
from traitsui.message import message
#from instruments.general_instrument import GeneralInstrument
from threading import Thread
from time import sleep, time
from pyface.api import GUI
from pyftdi.ftdi import Ftdi
from pyftdi import spi
from webcolors import name_to_rgb

#sp = spi.SpiController()
#sp.configure('ftdi://ftdi:232h:1/1')
#slave = sp.get_port(cs=0, freq=1E6, mode=0)
#slave.write(b'\x30\xf0\x00')

mincurrent = 0.0 # absolute min is -250
maxcurrent = 20.0 # absolute max is 250
debug = False
simulate = False
preset = 9.0
address = 'ftdi://ftdi:232h:1/1'
type='SAB'

if type == 'SAB':
    channelnamemap = {
        8: '1A',
        7: '1B',
        6: '2A',
        5: '2B',
        #4: '3A',
        #3: '3B',
        #2: '4A',
        #1: '4B'
    }
elif type == 'NIM':
    channelnamemap = {
        8: '1',
        7: '2',
        6: '3',
        5: '4',
        4: '5',
        3: '6',
        2: '7',
        1: '8',
    }
    channelnamemap2 = {
        16: '9',
        15: '10',
        14: '11',
        13: '12',
        12: '13',
        11: '14',
        10: '15',
        9: '16'
    }

elif type == 'NIM2':
    channelnamemap = {
        1: '17',
        2: '18',
        3: '19',
        4: '20',
        5: '21',
        6: '22',
        7: '23',
        8: '24',
    }
    channelnamemap2 = {
        9: '25',
        10: '26',
        11: '27',
        12: '28',
        13: '29',
        14: '30',
        15: '31',
        16: '32'
    }

def alphabg(fontc='black', weight='bold', bg='green', alpha=0.15):
    c = name_to_rgb(bg)
    style = '* {' + 'font-size: 40px; font: {weight}; color: {fontc}; background-color: rgba({r},{g},{b},{a}) '.format(
        weight=weight, fontc=fontc, a=alpha, r=c.red, g=c.green, b=c.blue
    ) + '}'
    return style

def darkbg(fontc='black', weight='bold', bg='green', alpha=1):
    return alphabg(fontc, weight, bg, alpha)

def nobg(fontc='black', weight='normal'):
    style = '* {' + 'font: {weight}; color: {fontc};'.format(
        weight=weight, fontc=fontc
    ) + '}'
    return style

# column 1
def mapping(ID):
    return channelnamemap.get(ID, lambda:"Invalid ID")

# column 2
def mapping2(ID):
    return channelnamemap2.get(ID, lambda:"Invalid ID")

class Channel(HasTraits):
    #t = Instance(Time, ())
    #settings = Instance(Settings, ())

    #Connect = Button('Connect')
    #Channel = Enum('0', '1', '2', '3', '4', '5', '6', '7', '8', '9', '10', '11', '12', '13', '14', '15')
    Name = Str('1A')
    ID = Int(8)
    ZeroButton = Button('0')
    PresetButton = Button('Preset')
    #DACValue = Range(0, 65535, 32768)
    DACValue = Range(0, 65535, 2)
    VoltageOut = Float(0.0)
    CurrentOut = Float(0.0)
    ActualVoltageOut = Float(0.01)
    ActualCurrentOut = Float(0.01)
    #OffsetVoltage = Float(2.5)
    OffsetVoltage = Float(0.02)
    MaxVoltage = Float(5.0)
    SeriesResistance = Float(10.0e3)
    Debug = Bool(debug)
    Preset = Range(mincurrent,maxcurrent,6.0)
    SaveToPresetButton = Button('save')

    #operating_state = Enum(dict_test)

    #editor = TextEditor(auto_set=False, enter_set=True)

    view = View(
        HGroup(
            #Item('Connect', show_label=False),
            Item('Name', style='readonly', show_label=False, style_sheet=darkbg('white', 'bold', 'black')),
            #Item('ID', style='readonly', show_label=False),
            HGroup(
                Item('ZeroButton', show_label=False),
                Item('PresetButton', show_label=False),
                Item('Preset', show_label=False, style='readonly'),
                label='shortcuts',
                show_border=True,
            ),
            Group(
                Item('DACValue', style='readonly'),
                Item('VoltageOut', style='readonly', editor=RangeEditor(
                                             format='%.4f',
                                             low=-2.5,
                                             high=2.5,
                                             enter_set=True,
                                             mode='auto')),
                Item('ActualVoltageOut', style='readonly', label='Output Voltage (V)'),
                Item('ActualCurrentOut', style='readonly', label='Output Current (uA)'),
                visible_when='Debug'
            ),
            Item('CurrentOut', show_label=False, editor=RangeEditor(
                format='%.2f',
                low=mincurrent,
                high=maxcurrent,
                enter_set=True,
                mode='auto')),
            Item('SaveToPresetButton', show_label=False),
            show_border=True
        ),
    )

    def __init__(self, *args, **keywords):
        super(Channel, self).__init__(*args, **keywords)

    def _VoltageOut_changed(self):
        setval = 65535*(self.VoltageOut + self.OffsetVoltage)/self.MaxVoltage
        print(setval)
        DACValue = round(65535*(self.VoltageOut + self.OffsetVoltage)/self.MaxVoltage)
        print(DACValue)
        if DACValue > 65535:
            DACValue = 65535
        elif DACValue < 0:
            DACValue = 0

        self.DACValue = DACValue

    def _CurrentOut_changed(self):
        if self.CurrentOut > maxcurrent:
            self.CurrentOut = maxcurrent
            return
        elif self.CurrentOut < mincurrent:
            self.CurrentOut = mincurrent
            return

        VoltageOut = self.CurrentOut * self.SeriesResistance * 1e-6
        if VoltageOut > self.MaxVoltage - self.OffsetVoltage:
            VoltageOut = self.MaxVoltage - self.OffsetVoltage
        elif VoltageOut < -self.OffsetVoltage:
            VoltageOut = -self.OffsetVoltage

        self.VoltageOut = VoltageOut

    def _DACValue_changed(self):
        self.ActualVoltageOut = (self.DACValue/65535.0)*self.MaxVoltage - self.OffsetVoltage
        self.ActualCurrentOut = 1e6*self.ActualVoltageOut / self.SeriesResistance
        # set DAC value
        self.setDAC(self.DACValue)
        #print(time())

    def setDAC(self, value):
        #>c = 0x30F000
        #3207168
        #>bin(c)
        #'0b1100001111000000000000'
        #hex(c)
        #'0x30f000'
        #c.to_bytes(3, 'big')
        # 3 = write code to n and update n
        print('writing to DAC {0} [0-15]: {1} [0-65535]'.format(self.ID-1, value))
        dac_int = (3 << 20) + (self.ID-1 << 16) + value
        print(bin(dac_int))
        dac_str = dac_int.to_bytes(3, 'big')
        self.write(dac_str)
        sleep(0.1)

    def _ZeroButton_fired(self):
        self.CurrentOut = 0

    def _PresetButton_fired(self):
        self.CurrentOut = self.Preset

    def _SaveToPresetButton_fired(self):
        self.Preset = round(self.CurrentOut, 2)

class MainWindowHandler(Handler):
    def init(self, info):
        pass

    def close(self, info, is_OK):
        ''' this function will kill open threads upon exit '''
        if (info.object.messaging_thread and info.object.messaging_thread.is_alive()):
            info.object.messaging_thread.wants_abort = True
            while info.object.messaging_thread.is_alive():
                sleep(0.1)
            print("Messaging Thread terminated.")
        return True


class MessagingThread(Thread):
    wants_abort = False

    def run(self):
        print('starting messaging thread')
        #self.cmd_tlm.start_client()
        #sleep(5) # wait 5s for thread to start, and for other processes to start

        #i=60
        #self.cmd_tlm.counter = 60

        while not self.wants_abort:
            #print('i: {1} time is {0}'.format(datetime.now(), i))

            # if self.cmd_tlm.counter % 60 == 0:
            #     self.cmd_tlm.send_telemetry(tlmcontent='time, heaters, temperatures, compressor')
            # elif self.cmd_tlm.counter % 2 == 0:
            #     self.cmd_tlm.send_telemetry(tlmcontent='time')
            # elif self.cmd_tlm.counter % 2 == 1:
            #     self.cmd_tlm.send_telemetry(tlmcontent='time, heaters, temperatures')
            #
            # if self.cmd_tlm.counter==1:
            #     self.cmd_tlm.counter = 60
            # else:
            #     self.cmd_tlm.counter = self.cmd_tlm.counter-1
            #self.cmd_tlm.read_next_message()
            print('messaging thread running..')
            sleep(1)

#####################
### ControlPanel  ###
#####################


class ControlPanel(HasTraits):
    #channel = {}

    item_list = []
    for i in channelnamemap.keys():
        print(i)
        key = "channel_{0}".format(i)
        vars()['{0}'.format(key)] = Instance(Channel(ID=i, Name=mapping(i)), ())
        #getattr("{0}".format(key)).write = dac.write
        item_to_add = Item('{0}'.format(key), show_label=False, style='custom') #editor=InstanceEditor(view='group_view'),
        item_list.append(item_to_add)
    channelgroups1 = Group(item_list)
    channelgroups2 = Group()

    if type == 'NIM' or type == 'NIM2':
        item_list = []
        for i in channelnamemap2.keys():
            key = "channel_{0}".format(i)
            vars()['{0}'.format(key)] = Instance(Channel(ID=i, Name=mapping2(i)), ())
            item_to_add = Item('{0}'.format(key), show_label=False, style='custom') #editor=InstanceEditor(view='group_view'),
            item_list.append(item_to_add)
            channelgroups2 = Group(item_list)

    #channel0 = Instance(Channel, (), {'ID':0})
    #channel5 = Instance(Channel, (), {'ID':5})
    messaging_thread = Instance(MessagingThread, transient=True)
    start_stop_acquisition_button = Button('Start/Stop')
    set_all_to_zero_button = Button('Set All to Zero')
    set_all_to_preset_button = Button('Set All to Global Preset')
    Preset = Float(9)

    view = View(
        Group(
            #HGroup(
            #    Item('set_all_to_zero_button', show_label=False),
            #    Item('set_all_to_preset_button', show_label=False),
            #    Item('Preset')
            #),
            #Item('start_stop_acquisition_button', show_label=False),
            #Item('channel0', show_label=False, style='custom'),
            #Item('channel5', show_label=False, style='custom'),
            HGroup(channelgroups1, channelgroups2),
        ),
        handler=MainWindowHandler(),
    )

    def _start_stop_acquisition_button_fired(self):
        """ Callback of the "start stop acquisition" button. This starts
            the acquisition thread, or kills it/
        """
        if self.messaging_thread and self.messaging_thread.is_alive():
            self.messaging_thread.wants_abort = True
            print('stopping messaging thread')
        else:
            self.messaging_thread = MessagingThread()
            self.messaging_thread.dac = self.dac
            self.messaging_thread.start()

    def _set_all_to_preset_button_fired(self):
        for i in range(1,17):
            key = "channel_{0}".format(i)
            #self.vars()['{0}'.format(key)].CurrentOut = 5
            getattr(control, "{0}".format(key)).CurrentOut =self.Preset

    def _set_all_to_zero_button_fired(self):
        for i in channelnamemap.keys():
                key = "channel_{0}".format(i)
                #self.vars()['{0}'.format(key)].CurrentOut = 5
                getattr(control, "{0}".format(key)).CurrentOut = 0
        if type == 'NIM' or type == 'NIM2':
            for i in channelnamemap2.keys():
                key = "channel_{0}".format(i)
                #self.vars()['{0}'.format(key)].CurrentOut = 5
                getattr(control, "{0}".format(key)).CurrentOut = 0
            

    def connect(self):
        Ftdi.show_devices()
        #device = 'ftdi://ftdi:232h:1/1'
        device = address
        print('Attempting to connect to device at address:', address)
        sp = spi.SpiController()
        if not simulate:
            sp.configure(device)
            self.dac = sp.get_port(cs=0, freq=1E6, mode=0)
            #for i in range(1, 17):
            for i in channelnamemap.keys():
                key = "channel_{0}".format(i)
                getattr(control, "{0}".format(key)).write = self.dac.write
            if type == 'NIM' or type == 'NIM2':
                for i in channelnamemap2.keys():
                    key = "channel_{0}".format(i)
                    getattr(control, "{0}".format(key)).write = self.dac.write
        else:
            print('no FTDI device found... simulating!')
            self.dac = SimulatedDAC
            for i in channelnamemap.keys():
                key = "channel_{0}".format(i)
                getattr(control, "{0}".format(key)).write = self.dac.write
            if type == 'NIM' or type == 'NIM2':
                for i in channelnamemap2.keys():
                    key = "channel_{0}".format(i)
                    getattr(control, "{0}".format(key)).write = self.dac.write

class SimulatedDAC(HasTraits):
    def write(value):
        print('wrote: {0}'.format(value))

if __name__ == "__main__":
    '''
    Executed if called directly
    Use for testing module
    '''
    #dac = DAC()
    #dac.configure_traits()
    control = ControlPanel()
    control.connect()
    control.configure_traits()