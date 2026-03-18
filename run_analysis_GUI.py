import tkinter as tk
from tkinter import ttk, filedialog, messagebox
import pandas as pd
import os
import threading
import queue
from datetime import datetime
from pathlib import Path

class App:
    def __init__(self, root):
        self.root = root
        self.root.title("Member List Combiner")
        self.root.geometry("700x600")
        self.root.minsize(600, 450)

        self.files = []
        self.q = queue.Queue()
        self.script_dir = Path(__file__).parent.resolve()

        # Colors
        self.BG = "#1e2227"
        self.FG = "#abb2bf"
        self.ACCENT = "#61afef"
        self.GREEN = "#98c379"
        self.YELLOW = "#e5c07b"
        self.RED = "#e06c75"
        self.SURFACE = "#282c34"

        style = ttk.Style(self.root)
        style.theme_use("clam")
        style.configure("TFrame", background=self.BG)
        style.configure("TLabel", background=self.BG, foreground=self.FG, font=("Segoe UI", 10))
        style.configure("Header.TLabel", font=("Segoe UI", 14, "bold"))
        style.configure("TButton", background=self.ACCENT, foreground="#1e2227",
                       font=("Segoe UI", 10, "bold"), borderwidth=0, padding=8)
        style.map("TButton", background=[("active", "#7bc3f0")])
        style.configure("Success.TButton", background=self.GREEN, foreground="#1e2227")
        style.map("Success.TButton", background=[("active", "#b0d69c")])
        style.configure("TProgressbar", thickness=6, background=self.ACCENT, troughcolor=self.SURFACE)
        self.root.configure(bg=self.BG)

        # Main layout
        main = ttk.Frame(self.root, padding="20")
        main.pack(fill="both", expand=True)
        main.columnconfigure(0, weight=1)
        main.rowconfigure(2, weight=1)

        # Header
        header = ttk.Frame(main)
        header.grid(row=0, column=0, sticky="ew", pady=(0, 15))
        ttk.Label(header, text="Member List Combiner", style="Header.TLabel").pack(side="left")
        self.status = ttk.Label(header, text="Ready", foreground=self.GREEN)
        self.status.pack(side="right")

        # Drop zone
        drop = tk.Frame(main, bg=self.SURFACE, highlightbackground="#3e4451", highlightthickness=2)
        drop.grid(row=1, column=0, sticky="ew", pady=(0, 15))
        self.drop_label = tk.Label(drop, text="Drop CSV files here or click to browse",
                                   bg=self.SURFACE, fg=self.FG, font=("Segoe UI", 11),
                                   padx=40, pady=30, cursor="hand2")
        self.drop_label.pack(fill="both", expand=True)
        self.drop_label.bind("<Button-1>", lambda e: self.browse())

        # File list
        list_frame = tk.Frame(main, bg=self.BG)
        list_frame.grid(row=2, column=0, sticky="nsew", pady=(0, 15))
        list_frame.columnconfigure(0, weight=1)
        list_frame.rowconfigure(0, weight=1)

        self.tree = ttk.Treeview(list_frame, columns=("file", "platform", "records", "status"),
                                 show="headings", height=6)
        self.tree.heading("file", text="File")
        self.tree.heading("platform", text="Platform")
        self.tree.heading("records", text="Records")
        self.tree.heading("status", text="Status")
        self.tree.column("file", width=350)
        self.tree.column("platform", width=90, anchor="center")
        self.tree.column("records", width=70, anchor="center")
        self.tree.column("status", width=70, anchor="center")

        vsb = ttk.Scrollbar(list_frame, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=vsb.set)
        self.tree.grid(row=0, column=0, sticky="nsew")
        vsb.grid(row=0, column=1, sticky="ns")

        # Buttons
        btn_frame = ttk.Frame(main)
        btn_frame.grid(row=3, column=0, sticky="ew", pady=(0, 10))

        self.remove_btn = ttk.Button(btn_frame, text="Remove", command=self.remove)
        self.remove_btn.pack(side="left", padx=(0, 10))
        self.remove_btn.config(state="disabled")

        self.clear_btn = ttk.Button(btn_frame, text="Clear", command=self.clear)
        self.clear_btn.pack(side="left")
        self.clear_btn.config(state="disabled")

        self.save_btn = ttk.Button(btn_frame, text="Save", command=self.quick_save, style="Success.TButton")
        self.save_btn.pack(side="right")
        self.save_btn.config(state="disabled")

        self.save_as_btn = ttk.Button(btn_frame, text="Save As...", command=self.save_as)
        self.save_as_btn.pack(side="right", padx=(0, 10))
        self.save_as_btn.config(state="disabled")

        # Output path
        path_frame = tk.Frame(main, bg=self.SURFACE, padx=10, pady=8)
        path_frame.grid(row=4, column=0, sticky="ew", pady=(0, 10))
        path_frame.columnconfigure(1, weight=1)
        tk.Label(path_frame, text="Output:", bg=self.SURFACE, fg=self.FG,
                font=("Segoe UI", 9, "bold")).grid(row=0, column=0, sticky="w")
        self.path_label = tk.Label(path_frame, text=str(self.script_dir / "members.txt"),
                                  bg=self.SURFACE, fg=self.ACCENT, font=("Segoe UI", 9),
                                  anchor="w", wraplength=600)
        self.path_label.grid(row=0, column=1, sticky="ew", padx=(10, 0))

        # Progress
        self.progress = ttk.Progressbar(main, mode="determinate")
        self.progress.grid(row=5, column=0, sticky="ew")
        self.progress.grid_remove()

        # Info line
        self.info = tk.Label(main, text="Drag files or click above", bg=self.BG, fg=self.FG)
        self.info.grid(row=6, column=0, sticky="w", pady=(10, 0))

        # Bindings
        self.tree.bind("<<TreeviewSelect>>", lambda e: self.remove_btn.config(
            state="normal" if self.tree.selection() else "disabled"))
        self.root.bind("<Control-o>", lambda e: self.browse())
        self.root.bind("<Control-s>", lambda e: self.quick_save() if self.save_btn["state"] == "normal" else None)
        self.root.bind("<Delete>", lambda e: self.remove())

        # Start polling the queue
        self.root.after(50, self.poll_queue)

    def browse(self):
        paths = filedialog.askopenfilenames(title="Select CSV files", filetypes=[("CSV", "*.csv")])
        if paths:
            self.add_files(paths)

    def add_files(self, paths):
        added = 0
        for path in paths:
            if not any(f[0] == path for f in self.files):
                platform, records = self.sniff(path)
                if platform and platform != "Unknown":
                    self.files.append((path, platform, records))
                    added += 1

        if added:
            self.refresh()
            self.update_ui()
            self.info.config(text=f"Added {added} file(s). Click Save when ready.")

    def sniff(self, path):
        """Quick peek at file to see what it is."""
        try:
            df = pd.read_csv(path, nrows=5, usecols=lambda x: x in [
                'Name', 'Tier', 'Patronage Since Date',
                'Member', 'Current level', 'Last update timestamp'
            ])
            cols = set(df.columns)

            if {'Name', 'Tier', 'Patronage Since Date'}.issubset(cols):
                with open(path, 'rb') as f:
                    records = sum(1 for _ in f) - 1
                return "Patreon", records

            if {'Member', 'Current level', 'Last update timestamp'}.issubset(cols):
                with open(path, 'rb') as f:
                    records = sum(1 for _ in f) - 1
                return "YouTube", records

            return "Unknown", 0
        except:
            return "Error", 0

    def refresh(self):
        for item in self.tree.get_children():
            self.tree.delete(item)
        for path, platform, records in self.files:
            self.tree.insert("", "end", values=(Path(path).name, platform, records, "Ready"))

    def update_ui(self):
        has_files = len(self.files) > 0
        self.clear_btn.config(state="normal" if has_files else "disabled")
        self.save_btn.config(state="normal" if has_files else "disabled")
        self.save_as_btn.config(state="normal" if has_files else "disabled")
        self.drop_label.config(text="+ Add more files" if has_files else "Drop CSV files here or click to browse")

        if has_files:
            self.path_label.config(text=str(self.default_path()))

    def default_path(self):
        ts = datetime.now().strftime("%Y%m%d_%H%M")
        return self.script_dir / f"members_{ts}.txt"

    def remove(self):
        sel = self.tree.selection()
        if not sel:
            return
        idx = self.tree.index(sel[0])
        self.files.pop(idx)
        self.refresh()
        self.update_ui()
        if not self.files:
            self.info.config(text="Drag files or click above")

    def clear(self):
        self.files.clear()
        self.refresh()
        self.update_ui()
        self.info.config(text="Drag files or click above")

    def quick_save(self):
        self.run(self.default_path())

    def save_as(self):
        default = self.default_path()
        path = filedialog.asksaveasfilename(
            title="Save combined list",
            defaultextension=".txt",
            filetypes=[("Text", "*.txt")],
            initialfile=default.name,
            initialdir=str(self.script_dir)
        )
        if path:
            self.run(Path(path))

    def run(self, output_path):
        self.save_btn.config(state="disabled")
        self.save_as_btn.config(state="disabled")
        self.clear_btn.config(state="disabled")
        self.progress.grid()
        self.progress["value"] = 0
        self.status.config(text="Working...", foreground=self.YELLOW)
        self.info.config(text=f"Saving to: {output_path.name}")

        threading.Thread(
            target=self.worker,
            args=([f[0] for f in self.files], output_path),
            daemon=True
        ).start()

    def worker(self, paths, output_path):
        try:
            all_data = []
            total = len(paths)

            for i, path in enumerate(paths):
                self.q.put(("progress", (i + 1, total)))

                if self.is_patreon(path):
                    df = pd.read_csv(path, usecols=['Name', 'Tier', 'Patronage Since Date'])
                    df = df.rename(columns={'Name': 'Username', 'Patronage Since Date': 'Join Date'})
                    df['Join Date'] = pd.to_datetime(df['Join Date'], utc=True)
                    df['Platform'] = 'Patreon'
                else:
                    df = pd.read_csv(path, usecols=['Member', 'Current level', 'Last update timestamp'])
                    df = df.rename(columns={'Member': 'Username', 'Current level': 'Tier',
                                           'Last update timestamp': 'Join Date'})
                    df['Join Date'] = pd.to_datetime(df['Join Date'], utc=True)
                    df['Platform'] = 'YouTube'

                all_data.append(df)

            if not all_data:
                self.q.put(("error", "No valid data"))
                return

            combined = pd.concat(all_data, ignore_index=True)
            combined = combined.sort_values('Join Date')

            lines = ["Combined Member List", "=" * 40, ""]

            groups = combined.groupby(['Platform', 'Tier'], sort=False)
            for (platform, tier), group in groups:
                lines.append(f"Platform: {platform}, Tier: {tier}")
                for _, row in group.iterrows():
                    lines.append(str(row['Username']))
                lines.append("")

            lines.append(f"Total members: {len(combined)}")
            lines.append(f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M')}")

            output_path.write_text('\n'.join(lines), encoding='utf-8')
            self.q.put(("done", (len(combined), str(output_path))))

        except Exception as e:
            self.q.put(("error", str(e)))

    def is_patreon(self, path):
        with open(path, 'r', encoding='utf-8', errors='ignore') as f:
            return 'Name' in f.readline() and 'Tier' in f.readline()

    def poll_queue(self):
        while not self.q.empty():
            try:
                msg, data = self.q.get_nowait()

                if msg == "progress":
                    cur, total = data
                    self.progress["value"] = (cur / total) * 100

                elif msg == "done":
                    count, path = data
                    self.status.config(text="Done", foreground=self.GREEN)
                    self.info.config(text=f"Saved {count} members to:\n{path}")
                    self.save_btn.config(state="normal")
                    self.save_as_btn.config(state="normal")
                    self.clear_btn.config(state="normal")
                    self.progress.grid_remove()
                    messagebox.showinfo("Done", f"Saved {count} members")

                elif msg == "error":
                    self.status.config(text="Error", foreground=self.RED)
                    self.info.config(text=f"Oops: {data}")
                    self.save_btn.config(state="normal")
                    self.save_as_btn.config(state="normal")
                    self.clear_btn.config(state="normal")
                    self.progress.grid_remove()
                    messagebox.showerror("Error", str(data))

            except queue.Empty:
                break

        self.root.after(50, self.poll_queue)


if __name__ == "__main__":
    root = tk.Tk()
    App(root)
    root.mainloop()
