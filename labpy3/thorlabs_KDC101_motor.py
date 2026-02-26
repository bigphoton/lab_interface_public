"""
For controlling the Thorlabs KDC101 Brushed DC Servo Motor Controller


Aidan Higgins, 31/10/2024
"""

import thorlabs_apt_device as apt
import time
import datetime


class KDC101:
    def __init__(self, serial_number='83857306'):
        self.serial_number = serial_number
        self.device = apt.devices.kdc101.KDC101(serial_number=serial_number, home=False)
        print("Successfully connected to KDC101 controller.")
        print("Status: ", self.device.status_)


    def set_enable(self, enable=True):
        self.device.set_enabled(state=enable)
    

    def move_absolute(self, position):
        self.device.move_absolute(position)
        self.wait_for_motor_to_stop()

    def move_relative(self, distance):
        self.device.move_relative(distance)
        self.wait_for_motor_to_stop()


    def home(self):
        self.device.home()


    def stop(self):
        self.device.stop()


    def get_velocity(self, bay=0, channel=0):
        # Velocity can be used to check if the motor has finished moving
        dict = self.get_status(bay=bay, channel=channel)
        return dict['velocity']
    

    def wait_for_motor_to_stop(self, verbose=False):
        max_wait_time = 10  # seconds
        knife_edge_finished_moving = False 

        time.sleep(0.1)  # May take some time for the motor to start moving

        start_time = datetime.datetime.now()

        while not knife_edge_finished_moving:
            moving_forward = self.device.status['moving_forward']
            moving_reverse = self.device.status['moving_reverse']

            if not moving_forward and not moving_reverse:
                knife_edge_finished_moving = True

                if verbose:
                    print("Knife edge has finished moving")
                    time_taken = datetime.datetime.now() - start_time
                    print(f'Time taken: {time_taken.total_seconds()} seconds')

            elapsed_time = datetime.datetime.now() - start_time

            if elapsed_time.total_seconds() > max_wait_time:
                print('Knife edge did not finish moving')
                break
            
            time.sleep(0.3)


    def get_status(self, bay=0, channel=0):
        return self.device.status_[bay][channel]

    
    def debug_print_status(self, bay=0, channel=0):
        while True:
            print(self.get_status_[bay][channel])
            time.sleep(0.1)



if __name__ == "__main__":
    motor = KDC101()
    motor.set_enable()
    print("Moving motor to position 0")
    motor.move_absolute(0)
    print("Moving motor to position 100")
    motor.move_absolute(100)
    