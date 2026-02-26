'''
Created on 30/09/2024

Photonspot getter class to interrogate the photonspot log file
Needs to be run in "sudo" to get into the photonspot home directory

Get the most recent data from the log file (in a fast way)
Construct a dataframe of the gotten data

Can automatically update the log file to the current date (for overnight sweeps)

@author: Aidan Higgins, ah17712
'''

import numpy as np
import pandas as pd
import os
from subprocess import Popen, PIPE
import time

class photon_spot_getter():

    def __init__(self, file_name=None, file_address="/opt/photonspot_logs/", auto_check_data=False):
        self.file_address = file_address
        self.file_name = file_name
        self.ps_df = None
        if file_name is None:
            print("Automatically finding todays log file.")
            self.get_today_logfile()
            print("Log file fond at: ", self.file_path)
        else:
            self.file_path = os.path.join(self.file_address, self.file_name)
        self.auto_check_date = auto_check_data  # This will run get_today_logfile() if True each time data is got


    def get_today_logfile(self):
        # Get todays log file from the directory
        # Date format is yyyymmdd
        today = time.strftime("%Y%m%d")
        self.file_name = today + "_log.csv"
        self.file_path = os.path.join(self.file_address, self.file_name)


    def construct_ps_df(self):
        # Construct the dataframe from the file
        columns = self.get_column_names()
        self.ps_df = pd.DataFrame(columns=columns)


    def update_ps_df(self):
        # Update the dataframe with the last line from the file
        if self.auto_check_date:
            self.get_today_logfile()
        last_line = self.get_last_line()
        last_line = last_line.split(",")
        self.ps_df.loc[len(self.ps_df)] = last_line


    def get_last_line(self, update_today_logfile=False):
        if update_today_logfile:
            self.get_today_logfile()
        # Get the last line from the file
        p = Popen(['tail','-1', self.file_path], shell=False, stderr=PIPE, stdout=PIPE)
        line_result, err = p.communicate()
        if err:
            print(err.decode())
            raise Exception("Error in getting last line")
        else:
            # Use split to get the part of the line that you require
            line_result = line_result.decode().strip('\n')
        return line_result
    

    def get_temp_get_time(self):
        # Get the temperature and time from the last line in the file
        last_line = self.get_last_line(update_today_logfile=True)
        last_line = last_line.split(",")

        time = last_line[0]
        T1k = last_line[2]
        Ts = last_line[3]
        Tp = last_line[4]
        T4k = last_line[5]
        T40k = last_line[6]

        return time, [T1k, Ts, Tp, T4k, T40k]
    

    def get_column_names(self):
        # Returns list of column names from first line in file
        with open(self.file_path, "r") as f:
            line = f.readline().strip('\n')
        column_names = line.split(",")
        return column_names
    

    def write_df_to_csv(self, file_path):
        self.ps_df.to_csv(file_path)
        print("Dataframe written to csv file at: ", file_path)


if __name__ == "__main__":
    # This will automatically get todays log file, 
    # construct a dataframe with the column names from the first line of the file
    ps = photon_spot_getter()
    ps.construct_ps_df()
    ps.update_ps_df()
    print(ps.ps_df.columns)
    print(ps.ps_df.head())

    # Write the dataframe to a csv file
    ps.write_df_to_csv("dummy/test.csv")
    