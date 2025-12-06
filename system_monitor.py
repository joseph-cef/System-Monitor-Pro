import tkinter as tk
from tkinter import ttk, LEFT, RIGHT
from tkinter import HORIZONTAL
from tkinter import X, Y, BOTH, LEFT, RIGHT, TOP, BOTTOM
import ttkbootstrap as ttb
from ttkbootstrap.constants import *
import psutil
import platform
import time
import threading
import math
import sys

def get_cpu_temps():
    try:
        temps = psutil.sensors_temperatures()
        if 'coretemp' in temps:
            for entry in temps['coretemp']:
                if 'CPU' in entry.label or 'Core' in entry.label or 'Package' in entry.label:
                    return f"{entry.current:.1f}°C"
        elif temps:
            for name, entries in temps.items():
                if entries:
                    return f"{entries[0].current:.1f}°C ({name})"
        return "N/A"
    except Exception:
        return "N/A"

def get_battery_info():
    battery = psutil.sensors_battery()
    if battery is None:
        return 0, "N/A", "N/A"
    
    status = "Charging" if battery.power_plugged else "Discharging"
    status_icon = "🔌" if battery.power_plugged else "🔋"
    
    return int(battery.percent), status_icon, status

# Utility to convert bytes to human-readable format
def bytes_to_human(b):
    if b < 1024:
        return f"{b} B"
    b /= 1024
    if b < 1024:
        return f"{b:.2f} KB/s"
    b /= 1024
    if b < 1024:
        return f"{b:.2f} MB/s"
    b /= 1024
    return f"{b:.2f} GB/s"

def bytes_to_gb(b):
    return f"{b / (1024**3):.2f} GB"

class SystemMonitorApp(ttb.Window):
    
    def __init__(self, theme_name="darkly"):
        super().__init__(themename=theme_name)
        self.title("System Monitor Pro")
        self.geometry("950x650")
        self.minsize(650, 550)
        self.iconbitmap(self.get_icon_path())
        
        self.update_interval = 1000
        self.stop_event = threading.Event()
        self.net_io_prev = psutil.net_io_counters()
        
        self.create_widgets()
        self.update_clock()
        self.start_monitoring_thread()
        
    def get_icon_path(self):
        return None
        
    def create_widgets(self):
        self.grid_rowconfigure(1, weight=1)
        self.grid_columnconfigure(0, weight=1)
        
        self.navbar = ttb.Frame(self, bootstyle="primary")
        self.navbar.grid(row=0, column=0, sticky="ew")
        
        ttb.Label(
            self.navbar, 
            text="⚙️ System Monitor Pro", 
            font=("Helvetica", 16, "bold"), 
            bootstyle="inverse-primary"
        ).pack(side=LEFT, padx=15, pady=10)
        
        self.notebook = ttb.Notebook(self)
        self.notebook.grid(row=1, column=0, sticky="nsew", padx=10, pady=(0, 5))
        
        self.footer = ttb.Frame(self, bootstyle="dark")
        self.footer.grid(row=2, column=0, sticky="ew")
        
        self.clock_label = ttb.Label(
            self.footer, 
            text="", 
            bootstyle="inverse-dark", 
            font=("Helvetica", 10)
        )
        self.clock_label.pack(side=RIGHT, padx=10, pady=5)
        
        self.tabs = {}
        self.tabs['system'] = self.create_system_info_tab()
        self.tabs['cpu'] = self.create_cpu_monitoring_tab()
        self.tabs['ram'] = self.create_ram_monitoring_tab()
        self.tabs['disk'] = self.create_disk_monitoring_tab()
        self.tabs['network'] = self.create_network_monitoring_tab()
        self.tabs['battery'] = self.create_battery_tab()
        
        self.notebook.add(self.tabs['system']['frame'], text="  📊 System Info  ")
        self.notebook.add(self.tabs['cpu']['frame'], text="  🧠 CPU  ")
        self.notebook.add(self.tabs['ram']['frame'], text="  💾 RAM  ")
        self.notebook.add(self.tabs['disk']['frame'], text="  💽 Disk  ")
        self.notebook.add(self.tabs['network']['frame'], text="  🌐 Network  ")
        self.notebook.add(self.tabs['battery']['frame'], text="  ⚡ Battery  ")

    def create_system_info_tab(self):
        tab = ttb.Frame(self.notebook, padding=15)
        tab.grid_columnconfigure(0, weight=1)
        
        card = self.create_card(tab, "System Information", "info")
        card.grid(row=0, column=0, sticky="ew", pady=10)
        
        labels = {}
        
        system_info = {
            "🌎 OS Name": f"{platform.system()} {platform.release()}",
            "🖥️ Machine Type": platform.machine(),
            "👤 Node Name": platform.node(),
            "🐧 OS Version": platform.version() if platform.system() != "Windows" else platform.win32_edition(),
            "⏳ Uptime (Since)": time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(psutil.boot_time())),
            "🛠️ Architecture": f"{platform.architecture()[0]}",
            "🖧 Processor Model": platform.processor(),
        }
        
        for i, (key, value) in enumerate(system_info.items()):
            ttb.Label(card, text=f"{key}:", font=("Helvetica", 11, "bold")).grid(row=i, column=0, sticky="w", padx=10, pady=5)
            labels[key] = ttb.Label(card, text=value, font=("Helvetica", 11))
            labels[key].grid(row=i, column=1, sticky="w", padx=10, pady=5)
        
        return {'frame': tab, 'labels': labels}

    def create_cpu_monitoring_tab(self):
        tab = ttb.Frame(self.notebook, padding=15)
        tab.grid_columnconfigure(0, weight=1)
        tab.grid_columnconfigure(1, weight=1)
        
        widgets = {'main_bar': None, 'core_bars': [], 'main_label': None}

        cpu_card = self.create_card(tab, "Overall CPU Usage (Real-Time)", "warning")
        cpu_card.grid(row=0, column=0, columnspan=2, sticky="ew", pady=(0, 15))
        
        widgets['main_label'] = ttb.Label(cpu_card, text="CPU: 0%", font=("Helvetica", 16, "bold"), bootstyle="warning")
        widgets['main_label'].pack(pady=(10, 5))
        
        widgets['main_bar'] = ttb.Progressbar(
            cpu_card, 
            orient=HORIZONTAL, 
            mode='determinate', 
            length=500, 
            bootstyle="warning-striped"
        )
        widgets['main_bar'].pack(fill=X, padx=15, pady=(0, 15))
        
        core_frame = ttb.Labelframe(tab, text=f"Per-Core Usage ({psutil.cpu_count()} Threads)", bootstyle="dark", padding=10)
        core_frame.grid(row=1, column=0, columnspan=2, sticky="ew", pady=10)
        core_frame.grid_columnconfigure((0, 1, 2, 3), weight=1)
        
        num_cores = psutil.cpu_count(logical=True)
        cols = 4
        
        for i in range(num_cores):
            row = i // cols
            col = i % cols
            
            core_container = ttb.Frame(core_frame)
            core_container.grid(row=row, column=col, padx=5, pady=5, sticky="ew")
            core_container.grid_columnconfigure(0, weight=1)
            
            core_label = ttb.Label(core_container, text=f"Core {i}: 0%", font=("Helvetica", 9))
            core_label.grid(row=0, column=0, sticky="w")
            
            core_bar = ttb.Progressbar(
                core_container, 
                orient=HORIZONTAL, 
                mode='determinate', 
                length=100, 
                bootstyle="info-striped"
            )
            core_bar.grid(row=1, column=0, sticky="ew", pady=(0, 5))
            
            widgets['core_bars'].append({'label': core_label, 'bar': core_bar})

        return {'frame': tab, 'widgets': widgets}

    def create_ram_monitoring_tab(self):
        tab = ttb.Frame(self.notebook, padding=15)
        tab.grid_columnconfigure(0, weight=1)
        
        widgets = {'bar': None, 'main_label': None, 'details_labels': {}}

        ram_card = self.create_card(tab, "Memory Usage (RAM)", "success")
        ram_card.grid(row=0, column=0, sticky="ew", pady=10)
        
        widgets['main_label'] = ttb.Label(ram_card, text="RAM: 0%", font=("Helvetica", 16, "bold"), bootstyle="success")
        widgets['main_label'].pack(pady=(10, 5))
        
        widgets['bar'] = ttb.Progressbar(
            ram_card, 
            orient=HORIZONTAL, 
            mode='determinate', 
            length=500, 
            bootstyle="success-striped"
        )
        widgets['bar'].pack(fill=X, padx=15, pady=(0, 15))

        detail_frame = ttb.Frame(ram_card)
        detail_frame.pack(fill=X, padx=15, pady=(0, 15))
        
        mem = psutil.virtual_memory()
        
        static_info = {
            "Total RAM": bytes_to_gb(mem.total),
            "Available RAM": "0.00 GB",
            "Used RAM": "0.00 GB",
            "Free RAM": "0.00 GB",
        }
        
        col_count = 2
        for i, (key, value) in enumerate(static_info.items()):
            row = i // col_count
            col = i % col_count
            
            ttb.Label(detail_frame, text=f"  {key}:", font=("Helvetica", 11, "bold")).grid(row=row, column=col*2, sticky="w", pady=3, padx=(10, 5))
            widgets['details_labels'][key] = ttb.Label(detail_frame, text=value, font=("Helvetica", 11), bootstyle="success")
            widgets['details_labels'][key].grid(row=row, column=col*2 + 1, sticky="w", pady=3, padx=(0, 10))
            
        return {'frame': tab, 'widgets': widgets}
        
    def create_disk_monitoring_tab(self):
        tab = ttb.Frame(self.notebook, padding=15)
        tab.grid_columnconfigure(0, weight=1)
        
        widgets = {'bars': {}}
        disk_frame = ttb.Labelframe(tab, text="Disk Partitions Usage", bootstyle="primary", padding=10)
        disk_frame.grid(row=0, column=0, sticky="ew", pady=10)
        disk_frame.grid_columnconfigure(0, weight=1)
        
        partitions = psutil.disk_partitions(all=False)
        
        for i, partition in enumerate(partitions):
            usage = psutil.disk_usage(partition.mountpoint)
            
            card = self.create_card(disk_frame, f"Drive: {partition.device} ({partition.mountpoint})", "primary")
            card.grid(row=i, column=0, sticky="ew", pady=5)

            usage_label = ttb.Label(card, text=f"Usage: {usage.percent}%", font=("Helvetica", 12, "bold"))
            usage_label.pack(pady=(5, 2))
            
            usage_bar = ttb.Progressbar(
                card,
                orient=HORIZONTAL,
                mode='determinate',
                value=usage.percent,
                bootstyle="primary-striped"
            )
            usage_bar.pack(fill=X, padx=15, pady=5)
            
            details_label = ttb.Label(
                card, 
                text=f"Total: {bytes_to_gb(usage.total)} | Used: {bytes_to_gb(usage.used)} | Free: {bytes_to_gb(usage.free)}",
                font=("Helvetica", 10)
            )
            details_label.pack(pady=(0, 5))
            
            widgets['bars'][partition.mountpoint] = {
                'label': usage_label, 
                'bar': usage_bar, 
                'details': details_label
            }
            
        return {'frame': tab, 'widgets': widgets}

    def create_network_monitoring_tab(self):
        tab = ttb.Frame(self.notebook, padding=15)
        tab.grid_columnconfigure(0, weight=1)
        
        widgets = {'labels': {}}

        card = self.create_card(tab, "Network Activity (Global)", "secondary")
        card.grid(row=0, column=0, sticky="ew", pady=10)
        
        # Download/Received Label
        ttb.Label(card, text="⬇️ Download (Received):", font=("Helvetica", 14, "bold"), bootstyle="secondary").grid(row=0, column=0, sticky="w", padx=10, pady=10)
        widgets['labels']['received'] = ttb.Label(card, text="0.00 KB/s", font=("Helvetica", 14), bootstyle="secondary")
        widgets['labels']['received'].grid(row=0, column=1, sticky="e", padx=10, pady=10)

        # Upload/Sent Label
        ttb.Label(card, text="⬆️ Upload (Sent):", font=("Helvetica", 14, "bold"), bootstyle="secondary").grid(row=1, column=0, sticky="w", padx=10, pady=10)
        widgets['labels']['sent'] = ttb.Label(card, text="0.00 KB/s", font=("Helvetica", 14), bootstyle="secondary")
        widgets['labels']['sent'].grid(row=1, column=1, sticky="e", padx=10, pady=10)
        
        card.grid_columnconfigure(1, weight=1)

        return {'frame': tab, 'widgets': widgets}
        
    def create_battery_tab(self):
        tab = ttb.Frame(self.notebook, padding=15)
        tab.grid_columnconfigure(0, weight=1)
        
        widgets = {'bar': None, 'main_label': None, 'status_label': None}
        
        battery_card = self.create_card(tab, "Battery Status", "info")
        battery_card.grid(row=0, column=0, sticky="ew", pady=10)
        
        widgets['main_label'] = ttb.Label(battery_card, text="Battery: 0%", font=("Helvetica", 16, "bold"), bootstyle="info")
        widgets['main_label'].pack(pady=(10, 5))
        
        widgets['bar'] = ttb.Progressbar(
            battery_card, 
            orient=HORIZONTAL, 
            mode='determinate', 
            length=500, 
            bootstyle="info-striped"
        )
        widgets['bar'].pack(fill=X, padx=15, pady=(0, 15))
        
        widgets['status_label'] = ttb.Label(battery_card, text="Status: N/A", font=("Helvetica", 12), bootstyle="secondary")
        widgets['status_label'].pack(pady=(0, 15))
        
        if psutil.sensors_battery() is None:
            widgets['main_label'].configure(text="No Battery Detected 🚫")
            widgets['bar'].configure(value=0)
            widgets['status_label'].configure(text="Status: Desktop/Server")
            
        return {'frame': tab, 'widgets': widgets}

    def create_card(self, parent, title, bootstyle):
        card = ttb.Labelframe(parent, text=f" {title} ", bootstyle=f"{bootstyle}", padding=10)
        card.grid_columnconfigure(0, weight=1)
        return card
    
    def start_monitoring_thread(self):
        self.monitor_thread = threading.Thread(target=self._monitor_loop, daemon=True)
        self.monitor_thread.start()

    def _monitor_loop(self):
        while not self.stop_event.is_set():
            self.after(0, self.update_cpu_metrics)
            self.after(0, self.update_ram_metrics)
            self.after(0, self.update_disk_metrics)
            self.after(0, self.update_network_metrics)
            self.after(0, self.update_battery_metrics)
            
            self.stop_event.wait(self.update_interval / 1000)

    def update_cpu_metrics(self):
        cpu_percent = psutil.cpu_percent(interval=None)
        core_percents = psutil.cpu_percent(interval=None, percpu=True)
        
        widgets = self.tabs['cpu']['widgets']
        
        widgets['main_bar']['value'] = cpu_percent
        widgets['main_label'].config(text=f"CPU: {cpu_percent:.1f}%")

        temp = get_cpu_temps()
        if 'temp_label' not in widgets:
            temp_label = ttb.Label(
                self.tabs['cpu']['frame'], 
                text=f"🌡️ Temp: {temp}", 
                font=("Helvetica", 12), 
                bootstyle="secondary"
            )
            temp_label.grid(row=2, column=0, sticky="w", padx=10, pady=5)
            widgets['temp_label'] = temp_label
        else:
            widgets['temp_label'].config(text=f"🌡️ Temp: {temp}")
            
        for i, percent in enumerate(core_percents):
            if i < len(widgets['core_bars']):
                core_data = widgets['core_bars'][i]
                core_data['bar']['value'] = percent
                core_data['label'].config(text=f"Core {i}: {percent:.1f}%")

    def update_ram_metrics(self):
        mem = psutil.virtual_memory()
        widgets = self.tabs['ram']['widgets']
            
        widgets['bar']['value'] = mem.percent
        widgets['main_label'].config(text=f"RAM: {mem.percent:.1f}%")
        
        widgets['details_labels']['Available RAM'].config(text=bytes_to_gb(mem.available))
        widgets['details_labels']['Used RAM'].config(text=bytes_to_gb(mem.used))
        widgets['details_labels']['Free RAM'].config(text=bytes_to_gb(mem.free))

    def update_disk_metrics(self):
        widgets = self.tabs['disk']['widgets']
        
        for mountpoint, disk_widgets in widgets['bars'].items():
            try:
                usage = psutil.disk_usage(mountpoint)
                
                disk_widgets['bar']['value'] = usage.percent
                disk_widgets['label'].config(text=f"Usage: {usage.percent}%")
                disk_widgets['details'].config(text=f"Total: {bytes_to_gb(usage.total)} | Used: {bytes_to_gb(usage.used)} | Free: {bytes_to_gb(usage.free)}")
            except Exception:
                pass

    def update_network_metrics(self):
        widgets = self.tabs['network']['widgets']
        net_io_current = psutil.net_io_counters()
        
        time_diff = self.update_interval / 1000 # Time in seconds

        # Calculate speeds in bytes/second
        bytes_received_diff = net_io_current.bytes_recv - self.net_io_prev.bytes_recv
        bytes_sent_diff = net_io_current.bytes_sent - self.net_io_prev.bytes_sent
        
        received_speed = bytes_received_diff / time_diff
        sent_speed = bytes_sent_diff / time_diff
        
        widgets['labels']['received'].config(text=bytes_to_human(received_speed))
        widgets['labels']['sent'].config(text=bytes_to_human(sent_speed))
        
        self.net_io_prev = net_io_current

    def update_battery_metrics(self):
        widgets = self.tabs['battery']['widgets']
        
        if psutil.sensors_battery() is None:
            return
            
        percent, icon, status = get_battery_info()
        
        widgets['bar']['value'] = percent
        widgets['main_label'].config(text=f"{icon} Battery: {percent}%")
        
        if percent > 50:
            style = "info"
        elif percent > 20:
            style = "warning"
        else:
            style = "danger"
            
        widgets['main_label'].configure(bootstyle=style)
        widgets['bar'].configure(bootstyle=f"{style}-striped")
        widgets['status_label'].config(text=f"Status: {status}")

    def update_clock(self):
        current_time = time.strftime("%H:%M:%S %p")
        self.clock_label.config(text=f"🕒 {current_time}")
        self.after(1000, self.update_clock)
        
    def on_closing(self):
        self.stop_event.set()
        if self.monitor_thread.is_alive():
            self.monitor_thread.join(timeout=1)
        self.destroy()

if __name__ == "__main__":
    app = SystemMonitorApp()
    app.protocol("WM_DELETE_WINDOW", app.on_closing)
    app.mainloop()