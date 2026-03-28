# Cryo-con Model 22C 温控器 Python 驱动接口 (M22C.py)

本文档旨在介绍如何使用 `M22C.py` 脚本中的 `TempController` 类来控制 **Cryo-con Model 22C** 温控器。该类底层通过 TCP/IP 发送 SCPI 指令与设备进行通信。

---

## 快速开始

可以通过以下基础示例快速连接到您的温控器，读取温度并设置目标温度：

```python
import time
from M22C import TempController

# 1. 连接到温控器 (目前IP为 192.168.0.5)
tc = TempController(ip="192.168.0.5", port=5000, timeout=2, debug=True)

# 2. 获取设备信息
print("设备信息:", tc.idn())

# 3. 读取通道 A 的当前温度
current_temp = tc.get_temp(ch="A")
print(f"当前温度: {current_temp} K")

# 4. 配置控制回路 (Loop 1)
tc.set_source(loop=1, ch="A")     # 设置 Loop 1 参考通道 A 的温度
tc.set_setpoint(loop=1, value=50.0) # 设置目标温度为 50K
tc.set_range(loop=1, rng="HI")    # 设置加热器输出范围(如 HI, MID, LOW)

# 5. 启动控制以开始加热/制冷
tc.start()
print("控制已启动...")

# 6. 等待并监测温度
time.sleep(5)
print("当前加热输出功率:", tc.get_output(loop=1))

# 7. 停止控制并断开连接
tc.stop()
tc.close()
```

---

## API 参考手册

### 1. 初始化类
* `TempController(ip, port=5000, timeout=2, debug=False)`
  - `ip`: 设备的局域网 IPv4 地址。
  - `port`: TCP 端口，默认 `5000`。
  - `timeout`: socket 超时时间。
  - `debug`: 设置为 `True` 时，在控制台打印所有收发数据。

* `cmd(self, cmd, recv=True, wait_opc=True)`
  - 核心底层通信函数，自动发送指令 `cmd`，读取返回值并等待 OPC (*Operation Complete*) 操作完成信号。
* `close()`：关闭与温控器的网络连接。

### 2. 读取传感器温度 (Input)
* `get_temp(ch="A")`：读取指定通道（如 `"A"`, `"B"`）的当前温度。
* `set_unit(ch, unit)`：设置传感器的显示单位（如 `"K"`, `"C"`, `"S"`）。
* `get_unit(ch)`：读取当前的显示单位。
* `get_power(ch)`：读取传感器的驱动功率。
* `get_alarm(ch)`：读取通道的报警状态。
* `reset_input()`：重置传感器输入系统。

### 3. 控制回路控制 (Loop)
设备通常拥有多个控制回路（Loop 1, Loop 2 等）。

* **基础控制流**：
  * `start()`: 启动所有控制回路的物理输出。
  * `stop()`: 停止所有控制回路物理输出（关断加热器）。
  * `control_status()`: 查询整体控制状态（返回 `ON` 或 `OFF`）。

* **回路参数配置**：
  * `set_source(loop, ch)`：设置环路的温度参考通道（如：`loop=1`, `ch="A"`）。
  * `set_setpoint(loop, value)`：设定该回路的目标等待温度（Setpoint）。
  * `get_setpoint(loop)`：读取回路当前的目标温度值。
  * `set_mode(loop, mode)`：工作模式，如 `"OFF"`, `"PID"` 等。
  * `set_range(loop, rng)`：加热器功率限制/范围段（如 `"HI"`, `"MID"`, `"LOW"`）。
  * `get_output(loop)`：读取当前加热器的实际输出百分比 (HTRRead)。

* **PID 参数**：
  * `set_pid(loop, p=None, i=None, d=None)`：可单独或统一设定 P、I、D 值。

* **自整定 (Autotune)**：
  * `autotune_start(loop)`：在当前回路启动自动调整 PID 参数的过程。
  * `autotune_status(loop)`：查看自整定的状态。
  * `autotune_save(loop)`：将计算好的新 PID 参数应用并保存。

### 4. 系统通用操作 (System)
* `idn()`：查询返回设备厂商、型号及固件版本信息。
* `set_lock(on=True)`：布尔值控制。设置为 True 时锁定设备前面板的按键防止误触。
* `save_nv()`：将当前配置写入非易失性存储器（保存设置，掉电不丢失）。
* `beep(seconds)`：让设备的蜂鸣器短鸣指定秒数。
* `set_time(t)` / `set_date(d)`：设置硬件内的小时与日期时间。

### 5. 过温保护 (Overtemp)
* `set_overtemp(temp)`：设定硬件断电保护的最高温度阈值。
* `enable_overtemp(on=True)`：启用或关闭过温保护。

### 6. 数据记录 (Dlog)
* `log_start()` / `log_stop()`：开始/停止机内数据日志记录。
* `log_read()`：读取累积的日志数据。

---

## GUI 控制面板 (main.py)

`main.py` 提供了一个基于 `tkinter` 的图形化用户界面 (GUI)，用于直观地监控和控制 Cryo-con M22C 温控器。它在底层调用了 `M22C.py` 驱动脚本。

### 功能介绍
- **网络连接**：输入温控器的 IP 地址，一键连接/断开设备。
- **实时状态监控**：自动刷新并显示当前的温度（A通道）和加热器输出功率（%）。
- **参数控制**：快捷设定目标温度（Setpoint）并一键应用。
- **安全保护设置**：设置最高温度报警阈值，以便于在超温时进行判断/自动停机。
- **一键启停**：直观的启动控制和停止控制操作按钮。

### 使用方法

1. 确保环境中已安装 Python 并在运行环境内包含 `tkinter` 库（Python自带的标准库，通常不需要额外安装）。
2. 确保在同一目录下存在 `M22C.py` 文件和 `main.py` 文件。
3. 在终端或命令行中执行以下命令启动图形化面板：
   ```bash
   python main.py
   ```
4. **连接设备**：在面板的 **“网络连接”** 区域输入设备的 IP 地址（例如 `192.168.0.5`），然后点击 **“连接”** 按钮。
5. **设置目标温度**：在 **“参数控制”** 区域填入目标温度值（K），点击 **“设置”** 下发参数。
6. **配置安全限值**：在 **“安全保护设置”** 区域中输入允许的最高温度，保障系统安全。
7. **启动控温**：点击 **“▶ 启动控温”** 即可让温控器按照设定的目标开始工作并调节功率。
8. **停止并退出**：实验完成或需要停止时，点击 **“■ 停止控温”** 关断加热器，最后点击 **“断开连接”** 断开网络并关闭窗口。
