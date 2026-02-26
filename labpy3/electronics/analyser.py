import os
import pandas as pd
import matplotlib.pyplot as plt

class Analyser:
    """
    This class performs fundamental 1D and 2D analysis on a transient measurement.

    The input to this class can either be a dataset that corresponds to a measurement, or also a instruction list.

    First the list of files is generated, and after that the data can be analysed in pandas per each run, or part of a single dataset so that metrics can be analysed and compared.

    We use a configuration_id to distinguish between different transient runs, and automatically identify how many varaitions of the data there are, so that 2D data can be converted into 1D data, or into 3D data.
    """

    def __init__(
            self,
            configuration_id_list=None,
            data_directory=None,
            file_name_list=None,
            prefix=None,
    ):
        if file_name_list is None:
            file_name_list = []
            configuration_id_list = []
        self.configuration_id_list = configuration_id_list
        self.data_directory = data_directory  # absolute or relative work
        self.file_name_list = file_name_list
        self.prefix = prefix  # used to match the data filenames, at the start

        self.data = pd.DataFrame()

        # self.__configure_matplotlib_style__()

        self.match_data_file_name()
        self.compile_unique_data_frame()

    def __configure_matplotlib_style__(self):
        plt.style.use("../big_photon_fast.rcParams")

    def match_data_file_name(self):
        """
        Generates or appends list of files to analyse.
        """
        for file_name in os.listdir(self.data_directory):
            if file_name.startswith(self.prefix):
                self.file_name_list.append(file_name)

    def compile_unique_data_frame(self):
        """
        This class generates the initial dataset of which all the data can be acquired.
        """
        for file_name in self.file_name_list:
            data_frame_i = pd.read_csv(self.data_directory + "/" + file_name)
            self.data = pd.concat([self.data, data_frame_i],
                                  ignore_index=True)
            configuration_id_i = data_frame_i["configuration_id"][0]
            self.configuration_id_list.append(configuration_id_i)

