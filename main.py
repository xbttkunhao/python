import tkinter as tk
from tkinter import ttk, messagebox
import threading
import time
from M22C import TempController


class TempControllerApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Cryo-con M22C 温控控制面板")
        self.root.geometry("400x650")

        self.tc = None
        self.is_monitoring = False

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

        # 2. 状态监测区 (后台线程自动更新)
        frame_status = ttk.LabelFrame(self.root, text="实时状态监控", padding=10)
        frame_status.pack(fill="x", padx=10, pady=5)

        ttk.Label(frame_status, text="当前温度 (A通道):").grid(
            row=0, column=0, sticky="w"
        )
        self.lbl_temp = ttk.Label(
            frame_status, text="-- K", font=("Arial", 16, "bold"), foreground="blue"
        )
        self.lbl_temp.grid(row=0, column=1, sticky="w")

        ttk.Label(frame_status, text="加热器输出量:").grid(
            row=1, column=0, sticky="w", pady=5
        )
        self.lbl_output = ttk.Label(frame_status, text="-- %")
        self.lbl_output.grid(row=1, column=1, sticky="w")

        # 3. 参数控制区
        frame_ctrl = ttk.LabelFrame(self.root, text="参数设置", padding=10)
        frame_ctrl.pack(fill="x", padx=10, pady=5)

        ttk.Label(frame_ctrl, text="控制回路 (Loop):").grid(
            row=0, column=0, pady=5, sticky="e"
        )
        self.loop_var = tk.StringVar(value="1")
        self.cb_loop = ttk.Combobox(
            frame_ctrl,
            textvariable=self.loop_var,
            values=["1", "2", "3", "4"],
            width=8,
            state="readonly",
        )
        self.cb_loop.grid(row=0, column=1)

        ttk.Label(frame_ctrl, text="控制模式:").grid(
            row=2, column=0, pady=5, sticky="e"
        )
        self.mode_var = tk.StringVar(value="PID")
        self.cb_mode = ttk.Combobox(
            frame_ctrl,
            textvariable=self.mode_var,
            values=["OFF", "MAN", "PID", "TABLE", "RAMPT", "RAMPP"],
            width=8,
            state="readonly",
        )
        self.cb_mode.grid(row=2, column=1)
        self.cb_mode.bind("<<ComboboxSelected>>", self.on_mode_change)

        ttk.Label(frame_ctrl, text="目标温度 (K):").grid(
            row=1, column=0, pady=5, sticky="e"
        )
        self.setpoint_var = tk.StringVar(value="300.0")
        ttk.Entry(frame_ctrl, textvariable=self.setpoint_var, width=10).grid(
            row=1, column=1
        )

        self.lbl_p = ttk.Label(frame_ctrl, text="P (比例):")
        self.lbl_p.grid(row=3, column=0, pady=2, sticky="e")
        self.p_var = tk.StringVar(value="5.0")
        self.entry_p = ttk.Entry(frame_ctrl, textvariable=self.p_var, width=10)
        self.entry_p.grid(row=3, column=1)

        self.lbl_i = ttk.Label(frame_ctrl, text="I (积分):")
        self.lbl_i.grid(row=4, column=0, pady=2, sticky="e")
        self.i_var = tk.StringVar(value="10.0")
        self.entry_i = ttk.Entry(frame_ctrl, textvariable=self.i_var, width=10)
        self.entry_i.grid(row=4, column=1)

        self.lbl_d = ttk.Label(frame_ctrl, text="D (微分):")
        self.lbl_d.grid(row=5, column=0, pady=2, sticky="e")
        self.d_var = tk.StringVar(value="0.0")
        self.entry_d = ttk.Entry(frame_ctrl, textvariable=self.d_var, width=10)
        self.entry_d.grid(row=5, column=1)

        # 4. 安全保护设置
        frame_safety = ttk.LabelFrame(self.root, text="安全保护限制", padding=10)
        frame_safety.pack(fill="x", padx=10, pady=5)

        ttk.Label(frame_safety, text="最高温度报警 (K):").grid(row=0, column=0)
        self.max_temp_var = tk.StringVar(value="320.0")
        ttk.Entry(frame_safety, textvariable=self.max_temp_var, width=10).grid(
            row=0, column=1
        )
        ttk.Label(frame_safety, text="超过此值自动停机", foreground="gray").grid(
            row=0, column=2, padx=5
        )

        # 5. 操作按钮区
        frame_op = ttk.Frame(self.root)
        frame_op.pack(fill="x", padx=10, pady=15)

        self.btn_start = ttk.Button(
            frame_op, text="▶ 启动控温", command=self.start_control, state="disabled"
        )
        self.btn_start.pack(side="left", expand=True, fill="x", padx=5)

        self.btn_stop = ttk.Button(
            frame_op, text="■ 停止控温", command=self.stop_control, state="disabled"
        )
        self.btn_stop.pack(side="right", expand=True, fill="x", padx=5)

        # 设置管理员邮箱
        frame_admin = ttk.LabelFrame(self.root, text="管理员设置", padding=10)
        frame_admin.pack(fill="x", padx=10, pady=5)
        ttk.Label(frame_admin, text="管理员邮箱:").grid(row=0, column=0)
        self.admin_email_var = tk.StringVar(value="xbttkunhao@stu.pku.edu.cn")
        ttk.Entry(
            frame_admin, textvariable=self.admin_email_var, width=30, state="disabled"
        ).grid(row=0, column=1)

    def toggle_connect(self):
        if self.tc is None:
            # 执行连接
            ip = self.ip_var.get()
            try:
                self.tc = TempController(
                    ip, debug=False
                )  # debug模式下会打印所有通信细节，便于调试
                idn = self.tc.idn()
                self.btn_connect.config(text="断开连接")
                self.btn_start.config(state="normal")
                self.btn_stop.config(state="normal")
                messagebox.showinfo("连接成功", f"设备已连接:\n{idn}")

                # 连接成功后开启后台监测线程
                self.is_monitoring = True
                threading.Thread(target=self.monitor_loop, daemon=True).start()

            except Exception as e:
                messagebox.showerror("连接失败", f"无法连接到设备：{str(e)}")
                self.tc = None
        else:
            # 执行断开
            self.is_monitoring = False
            self.tc.stop()  # 断开前先停止输出以保安全
            self.tc.close()
            self.tc = None
            self.btn_connect.config(text="连接")
            self.btn_start.config(state="disabled")
            self.btn_stop.config(state="disabled")
            self.lbl_temp.config(text="-- K")
            self.lbl_output.config(text="-- %")

    def on_mode_change(self, event=None):
        mode = self.mode_var.get()
        if mode == "PID":
            self.lbl_p.grid()
            self.entry_p.grid()
            self.lbl_i.grid()
            self.entry_i.grid()
            self.lbl_d.grid()
            self.entry_d.grid()
        else:
            self.lbl_p.grid_remove()
            self.entry_p.grid_remove()
            self.lbl_i.grid_remove()
            self.entry_i.grid_remove()
            self.lbl_d.grid_remove()
            self.entry_d.grid_remove()

    def start_control(self):
        if self.tc:
            loop = int(self.loop_var.get())
            mode = self.mode_var.get()

            try:
                setpoint_val = float(self.setpoint_var.get())
            except ValueError:
                messagebox.showerror("输入错误", "目标温度请输入有效的数字！")
                return

            p_val, i_val, d_val = 0.0, 0.0, 0.0
            if mode == "PID":
                try:
                    p_val = float(self.p_var.get())
                    i_val = float(self.i_var.get())
                    d_val = float(self.d_var.get())
                except ValueError:
                    messagebox.showerror("输入错误", "P/I/D参数请输入有效的数字！")
                    return

            # 基础环境配置
            self.tc.set_unit("A", "K")
            self.tc.set_source(loop, "A")
            self.tc.set_mode(loop, mode)
            self.tc.set_setpoint(loop, setpoint_val)

            # 配置PID参数
            if mode == "PID":
                self.tc.set_pid(loop, p=p_val, i=i_val, d=d_val)

            self.tc.start()
            messagebox.showinfo(
                "控温启动",
                f"温控器已在 Loop {loop} 启动，模式：{mode}，目标温度：{setpoint_val}K",
            )

    def stop_control(self):
        if self.tc:
            self.tc.stop()
            messagebox.showinfo("控温停止", "温控器已停止输出")

    def monitor_loop(self):
        """后台独立线程，循环获取温度，检测报警"""
        while self.is_monitoring:
            if self.tc:
                try:
                    # 获取当前使用的 Loop
                    loop = int(self.loop_var.get())

                    # 获取当前温度与功率信息
                    temp_str = self.tc.get_temp("A")
                    out_str = self.tc.get_output(loop)

                    # 检查是否超温报警
                    max_temp = float(self.max_temp_var.get())
                    current_temp = float(temp_str)

                    if current_temp > max_temp:
                        # 触发保护：紧急停机！
                        self.tc.stop()
                        self.is_monitoring = (
                            False  # 暂停监控更新，防止弹窗阻塞带来的问题
                        )
                        self.root.after(
                            0,
                            lambda: messagebox.showwarning(
                                "过温紧急保护",
                                f"当前温度 ({current_temp} K) 超过安全限制 ({max_temp} K)！\n已自动切断所有加热与控制输出！",
                            ),
                        )

                    # 使用after将UI更新抛回主线程
                    self.root.after(
                        0,
                        lambda t=float(temp_str), o=out_str: self.update_status_ui(
                            t, o
                        ),
                    )
                except Exception as e:
                    print("监测出现异常:", e)

            time.sleep(1)  # 每秒刷新一次

    def update_status_ui(self, temp, output):
        self.lbl_temp.config(text=f"{temp:.2f} K")
        self.lbl_output.config(text=f"{output}")

    def on_closing(self):
        self.is_monitoring = False
        if self.tc:
            self.tc.stop()
            self.tc.close()
        self.root.destroy()


if __name__ == "__main__":
    root = tk.Tk()
    app = TempControllerApp(root)
    root.protocol("WM_DELETE_WINDOW", app.on_closing)
    root.mainloop()
