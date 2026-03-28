import socket
import time


class TempController:
    """
    Cryo-con Model 22C 温控器 Python 控制类
    基于 SCPI over TCP/IP 协议
    """

    def __init__(self, ip, port=5000, timeout=2, debug=False):
        self.ip = ip
        self.port = port
        self.debug = debug

        self.s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self.s.settimeout(timeout)
        self.s.connect((ip, port))

    # ========================
    # 基础通信
    # ========================

    def _log(self, msg):
        if self.debug:
            print(msg)

    def cmd(self, cmd, recv=True, wait_opc=True):
        """
        发送 SCPI 命令

        参数：
        - cmd: SCPI 字符串
        - recv: 是否读取返回值
        - wait_opc: 是否自动等待执行完成
        """
        # 一些基础查询命令无需等待 OPC
        if cmd.lower().strip() in ["*opc?", "*idn?"]:
            wait_opc = False

        self._log(f"发送： {cmd}")
        self.s.sendall((cmd + "\n").encode())

        data = None
        if recv:
            try:
                data = self.s.recv(1024).decode().strip()
                self._log(f"接收： {data}")
            except socket.timeout:
                data = ""

        if wait_opc:
            original_timeout = self.s.gettimeout()
            self.s.settimeout(2.0)
            while True:
                self.s.sendall(b"*opc?\n")
                try:
                    opc_res = self.s.recv(1024).decode().strip()
                    if opc_res == "1":
                        break
                except socket.timeout:
                    # 等待超时则继续循环查询
                    pass
                time.sleep(0.1)
            self.s.settimeout(original_timeout)

        return data

    def close(self):
        """关闭连接"""
        self.s.close()

    # ========================
    # IEEE 通用命令
    # ========================

    def idn(self):
        """查询设备信息 *IDN?"""
        return self.cmd("*idn?")

    def reset(self):
        """设备复位 *RST"""
        self.cmd("*rst", recv=False)

    def clear_status(self):
        """清除状态 *CLS"""
        self.cmd("*cls", recv=False)

    def opc(self):
        """等待操作完成 *OPC?"""
        return self.cmd("*opc?")

    # ========================
    # 控制开关
    # ========================

    def start(self):
        """启动所有控制回路 CONTrol"""
        self.cmd("control", recv=False)
        print("")

    def stop(self):
        """停止所有控制回路 STOP"""
        self.cmd("stop", recv=False)

    def control_status(self):
        """查询控制状态 CONTrol? → ON/OFF"""
        return self.cmd("control?")

    # ========================
    # SYSTEM 系统命令
    # ========================

    def set_lock(self, on=True):
        """锁定面板 SYSTem:LOCKout"""
        self.cmd(f"system:lockout {'on' if on else 'off'}")

    def save_nv(self):
        """保存到非易失存储 SYSTem:NVSave"""
        self.cmd("system:nvsave", wait_opc=True)

    def beep(self, seconds):
        """蜂鸣器 SYSTem:BEEP"""
        self.cmd(f"system:beep {seconds}")

    def set_name(self, name):
        """设备名称 SYSTem:NAMe"""
        self.cmd(f'system:name "{name}"')

    def get_fw(self):
        """固件版本 SYSTem:FWREV?"""
        return self.cmd("system:fwrev?")

    def set_time(self, t):
        """设置时间 SYSTem:TIMe hh:mm:ss"""
        self.cmd(f'system:time "{t}"')

    def set_date(self, d):
        """设置日期 SYSTem:DATE mm/dd/yyyy"""
        self.cmd(f'system:date "{d}"')

    # ========================
    # INPUT 输入通道
    # ========================

    def get_temp(self, ch="A"):
        """读取温度 INPut?"""
        return self.cmd(f"input? {ch}")

    def set_unit(self, ch, unit):
        """设置单位 INPut:UNITs"""
        self.cmd(f"input {ch}:units {unit}", wait_opc=True)

    def get_unit(self, ch):
        """读取单位 INPut:UNITs?"""
        return self.cmd(f"input {ch}:units?")

    def get_power(self, ch):
        """读取传感器功率 INPut:POWer?"""
        return self.cmd(f"input {ch}:power?")

    def get_alarm(self, ch):
        """读取报警状态 INPut:ALARm?"""
        return self.cmd(f"input {ch}:alarm?")

    def reset_input(self):
        """重置输入 INPut:RESet"""
        self.cmd("input:reset", wait_opc=True)

    # ========================
    # LOOP 控制（核心）
    # ========================

    def set_setpoint(self, loop, value):
        """设置目标温度 LOOP:SETPt"""
        self.cmd(f"loop {loop}:setpt {value}", wait_opc=True)

    def get_setpoint(self, loop):
        """读取目标温度 LOOP:SETPt?"""
        return float(self.cmd(f"loop {loop}:setpt?"))

    def set_source(self, loop, ch):
        """设置控制源 LOOP:SOURce"""
        self.cmd(f"loop {loop}:source {ch}", wait_opc=True)

    def set_mode(self, loop, mode):
        """设置控制模式 LOOP:TYPe"""
        self.cmd(f"loop {loop}:type {mode}", wait_opc=True)

    def get_mode(self, loop):
        """读取控制模式 LOOP:TYPe?"""
        return self.cmd(f"loop {loop}:type?")

    def set_range(self, loop, rng):
        """设置加热范围 LOOP:RANGe"""
        self.cmd(f"loop {loop}:range {rng}", wait_opc=True)

    def get_range(self, loop):
        """读取加热范围 LOOP:RANGe?"""
        return self.cmd(f"loop {loop}:range?")

    # ===== PID =====

    def set_pid(self, loop, p=None, i=None, d=None):
        """设置 PID 参数"""
        if p is not None:
            self.cmd(f"loop {loop}:pgain {p}")
        if i is not None:
            self.cmd(f"loop {loop}:igain {i}")
        if d is not None:
            self.cmd(f"loop {loop}:dgain {d}")

    def get_pid(self, loop):
        """读取 PID 参数"""
        p = self.cmd(f"loop {loop}:pgain?")
        i = self.cmd(f"loop {loop}:igain?")
        d = self.cmd(f"loop {loop}:dgain?")
        return float(p), float(i), float(d)

    def get_output(self, loop):
        """读取输出功率 LOOP:HTRRead?"""
        return self.cmd(f"loop {loop}:htrread?")

    # ========================
    # AUTOTUNE
    # ========================

    def autotune_start(self, loop):
        """启动自整定"""
        self.cmd(f"loop {loop}:autotune:start")

    def autotune_status(self, loop):
        """查询自整定状态"""
        return self.cmd(f"loop {loop}:autotune:status?")

    def autotune_save(self, loop):
        """保存自整定结果"""
        self.cmd(f"loop {loop}:autotune:save")

    # ========================
    # OVERTEMP 过温保护
    # ========================

    def set_overtemp(self, temp):
        """设置过温阈值"""
        self.cmd(f"overtemp:temperature {temp}")

    def enable_overtemp(self, on=True):
        """开启/关闭过温保护"""
        self.cmd(f"overtemp:enable {'on' if on else 'off'}")

    # ========================
    # 网络
    # ========================

    def get_ip(self):
        """读取IP地址"""
        return self.cmd("network:ipaddress")

    def set_port(self, port):
        """设置端口"""
        self.cmd(f"network:port {port}")

    # ========================
    # 数据记录
    # ========================

    def log_start(self):
        """开启数据记录"""
        self.cmd("dlog:state on")

    def log_stop(self):
        """停止数据记录"""
        self.cmd("dlog:state off")

    def log_read(self):
        """读取日志"""
        return self.cmd("dlog:read?")
