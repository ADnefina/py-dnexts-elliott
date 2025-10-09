# semaphore_manager.py
from multiprocessing import Semaphore
from multiprocessing import cpu_count
from utils.yml_config_util import YmlConfigUtil


# _manager = None
sem_wb = None
sem_sc = None

max_processes_wave_builder = None
max_processes_structure_computer = None


#   最大 cpu 使用核心
config_max_processes = YmlConfigUtil.load_int("scan.config.max_processes", 8)

cpu_count_num = cpu_count()
# max_processes_wave_builder = min(max(int(config_max_processes / 2), 1), cpu_count_num)
# max_processes_structure_computer = min(max(int(config_max_processes / 2), 1), cpu_count_num)
max_processes_wave_builder = min(max(int(config_max_processes), 1), cpu_count_num)
max_processes_structure_computer = min(max(int(config_max_processes), 1), cpu_count_num)

#
sem_wb = Semaphore(max_processes_wave_builder)
sem_sc = Semaphore(max_processes_structure_computer)
