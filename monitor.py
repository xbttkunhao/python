import tkinter as tk
from tkinter import ttk, messagebox
import threading
import time
from M22C import TempController


class MonitorApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Cryo-con M22C 独立监测程序")
        self.root.geometry("400x350")

        self.tc = None
        self.is_monitoring = False
        self.is_beeping = False
        self.active_max_temp = 320.0  # 实际生效的温度阈值

        self.setup_ui()

    def setup_ui(self):
        # 1. 连接设置区
        frame_conn = ttk.LabelFrame(self.root, text="网络连接", padding=10)
        frame_conn.pack(fill="x", padx=10, pady=5)

        ttk.Label(frame_conn, text="IP 地址:").grid(row=0, column=0, padx=5)
        self.ip_var = tk.StringVar(value="192.168.0.5")
        ttk.Entry(frame_conn, textvariable=self.ip_var, width=15).grid(row=0, column=1)
        self.btn_connect = ttk.Button(
            frame_conn, text="连接", command=self.toggle_connect
        )
        self.btn_connect.grid(row=0, column=2, padx=10)

        # 2. 状态监测区
        frame_status = ttk.LabelFrame(
            self.root, text="实时状态监控 (6秒自动刷新)", padding=10
        )
        frame_status.pack(fill="x", padx=10, pady=5)

        ttk.Label(frame_status, text="当前温度 (A通道):").grid(
            row=0, column=0, sticky="w"
        )
        self.lbl_temp = ttk.Label(
            frame_status, text="-- K", font=("Arial", 16, "bold"), foreground="blue"
        )
        self.lbl_temp.grid(row=0, column=1, sticky="w")

        ttk.Label(frame_status, text="加热器输出量 (Loop 1):").grid(
            row=1, column=0, sticky="w", pady=5
        )
        self.lbl_output = ttk.Label(frame_status, text="-- %")
        self.lbl_output.grid(row=1, column=1, sticky="w")

        # 3. 报警设置区
        frame_safety = ttk.LabelFrame(self.root, text="报警阈值设置", padding=10)
        frame_safety.pack(fill="x", padx=10, pady=5)

        ttk.Label(frame_safety, text="最高温度报警 (K):").grid(row=0, column=0)
        self.max_temp_var = tk.StringVar(value="320.0")
        ttk.Entry(frame_safety, textvariable=self.max_temp_var, width=10).grid(
            row=0, column=1
        )
        ttk.Button(frame_safety, text="设置", command=self.apply_max_temp).grid(
            row=0, column=2, padx=5
        )
        ttk.Label(frame_safety, text="超过此值开始蜂鸣", foreground="gray").grid(
            row=0, column=3, padx=5
        )

        # 4. 操作区
        frame_op = ttk.Frame(self.root)
        frame_op.pack(fill="x", padx=10, pady=10)

        self.btn_unbeep = ttk.Button(
            frame_op, text="🔕 解除蜂鸣", command=self.stop_beep, state="disabled"
        )
        self.btn_unbeep.pack(expand=True, fill="x", pady=5)

    def apply_max_temp(self):
        try:
            val = float(self.max_temp_var.get())
            self.active_max_temp = val
            messagebox.showinfo("成功", f"报警阈值已设置为: {val} K")
        except ValueError:
            messagebox.showerror("输入错误", "请输入有效的数字！")

    def toggle_connect(self):
        if self.tc is None:
            ip = self.ip_var.get()
            try:
                self.tc = TempController(ip, debug=False)
                idn = self.tc.idn()
                self.btn_connect.config(text="断开连接")
                messagebox.showinfo("连接成功", f"设备已连接:\n{idn}")

                self.is_monitoring = True
                threading.Thread(target=self.monitor_loop, daemon=True).start()
            except Exception as e:
                messagebox.showerror("连接失败", f"无法连接到设备：{str(e)}")
                self.tc = None
        else:
            self.is_monitoring = False
            self.stop_beep()
            # 仅断开，不执行任何写控制（如 stop 控温）
            if self.tc:
                self.tc.close()
            self.tc = None
            self.btn_connect.config(text="连接")
            self.lbl_temp.config(text="-- K")
            self.lbl_output.config(text="-- %")

    def stop_beep(self):
        self.is_beeping = False
        self.btn_unbeep.config(state="disabled")

    def beep_worker(self):
        """后台独立执行蜂鸣器发声的进程"""
        while self.is_beeping:
            # 调用设备的蜂鸣器，命令其发声1秒
            if self.tc:
                try:
                    self.tc.beep(1)
                except Exception as e:
                    print(f"蜂鸣命令失败: {e}")

            # 醒来后检测是否已经解除蜂鸣，否则再等 1 秒（间隔1秒）
            for _ in range(10):
                if not self.is_beeping:
                    break
                time.sleep(0.1)

    def monitor_loop(self):
        """后台独立线程，循环获取温度，检测报警，不干预控制"""
        while self.is_monitoring:
            if self.tc:
                try:
                    # 仅读取参数
                    temp_str = self.tc.get_temp("A")
                    out_str = self.tc.get_output(1)

                    try:
                        current_temp = float(temp_str)
                        # 使用用户设定的并已激活的值
                        max_temp = self.active_max_temp

                        # 检测超温
                        if current_temp > max_temp and not self.is_beeping:
                            self.is_beeping = True
                            self.root.after(
                                0, lambda: self.btn_unbeep.config(state="normal")
                            )
                            # 启动蜂鸣器报警线程
                            threading.Thread(
                                target=self.beep_worker, daemon=True
                            ).start()
                    except ValueError:
                        pass

                    self.root.after(
                        0, lambda t=temp_str, o=out_str: self.update_status_ui(t, o)
                    )
                except Exception as e:
                    print(f"读取数据出错: {e}")

            # 6秒钟的读取间隔，采用小步睡眠以便于快速响应程序关闭
            for _ in range(60):
                if not self.is_monitoring:
                    break
                time.sleep(0.1)

    def update_status_ui(self, temp, out):
        self.lbl_temp.config(text=f"{temp} K")
        # 温控器返回的 out_str 可能是带单位的，或者是纯数字
        self.lbl_output.config(text=f"{out} %" if "%" not in str(out) else str(out))


if __name__ == "__main__":
    root = tk.Tk()
    app = MonitorApp(root)
    root.mainloop()
