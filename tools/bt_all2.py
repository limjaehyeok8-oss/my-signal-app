# 남은 백테스트 #3~#6 을 한 번에. 정보 제공용
import os, runpy
os.environ["BT_LIST"] = "bt_c3 bt_c4 bt_c5 bt_c6"; runpy.run_path(os.path.join(os.path.dirname(os.path.abspath(__file__)), "bt_all.py"), run_name="__main__")
