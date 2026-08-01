import os
import sys
import cv2
import numpy as np
import tkinter as tk
from tkinter import filedialog, messagebox, ttk
from PIL import Image, ImageOps, ImageTk

class MultiImagePassportMaker:
    def __init__(self, root):
        self.root = root
        self.root.title("মাল্টি-ইমেজ পাসপোর্ট ফটো মেকার (আলাদা আলাদা ছবি এক পেজে)")
        self.root.geometry("1300x850")
        self.root.state('zoomed') 
        self.root.configure(bg="#f4f6f9")
        
        # ডাটা স্ট্রাকচার (একাধিক ছবির জন্য)
        self.images_list = []      # প্রতিটি ছবির ডিকশনারি থাকবে: {'raw':, 'cropped':, 'processed':, 'qty':, 'name':}
        self.selected_index = None  # বর্তমানে এডিটিং এর জন্য কোন ছবি সিলেক্টেড
        
        self.preview_tk_img = None
        self.sheet_pil_img = None      
        
        self.crop_start_x = None
        self.crop_start_y = None
        self.crop_rect = None
        
        self.preview_mode = "photo"
        
        self.paper_sizes = {
            "A4 Sheet": (2480, 3508),
            "4R (4\"x6\")": (1200, 1800),
            "5R (5\"x7\")": (1500, 2100),
            "8R (8\"x10\")": (2400, 3000)
        }
        
        self.bg_color_rgb = (0, 112, 192) 
        self.create_ui()
        
    def create_ui(self):
        # হেডার
        header = tk.Frame(self.root, bg="#0f172a", height=60)
        header.pack(fill=tk.X)
        header_label = tk.Label(header, text="পাসপোর্ট ফটো টুল: একাধিক ভিন্ন ছবি এক শিটে প্রিন্ট করার সংস্করণ", font=("Arial", 15, "bold"), fg="white", bg="#0f172a")
        header_label.pack(pady=15)
        
        main_frame = tk.Frame(self.root, bg="#f4f6f9")
        main_frame.pack(fill=tk.BOTH, expand=True, padx=15, pady=15)
        
        # বাম পাশের কন্ট্রোল প্যানেল (স্ক্রোলযোগ্য)
        left_canvas = tk.Canvas(main_frame, bg="white", width=430, bd=1, relief=tk.SOLID)
        scrollbar = ttk.Scrollbar(main_frame, orient="vertical", command=left_canvas.yview)
        left_panel = tk.Frame(left_canvas, bg="white")
        
        left_panel.bind("<Configure>", lambda e: left_canvas.configure(scrollregion=left_canvas.bbox("all")))
        left_canvas.create_window((0, 0), window=left_panel, anchor="nw")
        left_canvas.configure(yscrollcommand=scrollbar.set)
        
        left_canvas.pack(side=tk.LEFT, fill=tk.BOTH, padx=5, pady=5)
        scrollbar.pack(side=tk.LEFT, fill=tk.Y)
        
        # ডান পাশের প্রিভিউ প্যানেল
        right_panel = tk.Frame(main_frame, bg="white", bd=1, relief=tk.SOLID)
        right_panel.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True, padx=10, pady=5)
        
        # ১. ফটো আপলোড বোতাম
        btn_upload = tk.Button(left_panel, text="📸 নতুন ফটো যোগ করুন (একাধিক আনুন)", command=self.upload_image, font=("Arial", 11, "bold"), bg="#2563eb", fg="white", width=40, cursor="hand2")
        btn_upload.pack(padx=15, pady=10)
        
        # গ্যালারি ভিউ (আপলোড করা ছবিগুলোর তালিকা)
        lbl_gal = tk.Label(left_panel, text="আপলোড করা ছবির তালিকা (সম্পাদনার জন্য সিলেক্ট করুন):", font=("Arial", 10, "bold"), bg="white", fg="#475569")
        lbl_gal.pack(anchor=tk.W, padx=15, pady=2)
        
        self.gallery_box = tk.Listbox(left_panel, height=5, width=45, font=("Arial", 10))
        self.gallery_box.pack(padx=15, pady=5)
        self.gallery_box.bind("<<ListboxSelect>>", self.on_image_selected)
        
        # ডিলিট বাটন
        btn_delete = tk.Button(left_panel, text="❌ সিলেক্টেড ছবি তালিকা থেকে মুছুন", command=self.delete_selected_image, bg="#ef4444", fg="white", font=("Arial", 9, "bold"))
        btn_delete.pack(padx=15, pady=2, anchor=tk.E)
        
        tk.Frame(left_panel, height=1, bg="#cbd5e1").pack(fill=tk.X, padx=15, pady=10)
        
        # ২. ব্যাকগ্রাউন্ড চেঞ্জার
        lbl_bg = tk.Label(left_panel, text="১. ব্যাকগ্রাউন্ডের রঙ (সিলেক্টেড ছবির জন্য):", font=("Arial", 11, "bold"), bg="white", fg="#1e293b")
        lbl_bg.pack(anchor=tk.W, padx=15, pady=5)
        
        bg_frame = tk.Frame(left_panel, bg="white")
        bg_frame.pack(fill=tk.X, padx=15, pady=2)
        btn_blue = tk.Button(bg_frame, text="হালকা নীল", command=lambda: self.set_bg_color(0, 112, 192), bg="#0070c0", fg="white", width=11, cursor="hand2")
        btn_blue.grid(row=0, column=0, padx=2)
        btn_white = tk.Button(bg_frame, text="সাদা", command=lambda: self.set_bg_color(255, 255, 255), bg="white", fg="black", bd=1, relief=tk.SOLID, width=11, cursor="hand2")
        btn_white.grid(row=0, column=1, padx=2)
        btn_studio = tk.Button(bg_frame, text="গাঢ় নীল", command=lambda: self.set_bg_color(10, 25, 47), bg="#0a192f", fg="white", width=11, cursor="hand2")
        btn_studio.grid(row=0, column=2, padx=2)
        
        # ৩. ফটো সাইজ
        lbl_sec1 = tk.Label(left_panel, text="২. ফটো সাইজ পরিবর্তন (মিমি):", font=("Arial", 11, "bold"), bg="white", fg="#1e293b")
        lbl_sec1.pack(anchor=tk.W, padx=15, pady=10)
        
        size_frame = tk.Frame(left_panel, bg="white")
        size_frame.pack(fill=tk.X, padx=15, pady=2)
        tk.Label(size_frame, text="প্রস্থ:", bg="white").grid(row=0, column=0, sticky=tk.W)
        self.ent_width = tk.Entry(size_frame, width=5)
        self.ent_width.insert(0, "35")
        self.ent_width.grid(row=0, column=1, padx=2)
        tk.Label(size_frame, text="উচ্চতা:", bg="white").grid(row=0, column=2, sticky=tk.W)
        self.ent_height = tk.Entry(size_frame, width=5)
        self.ent_height.insert(0, "45")
        self.ent_height.grid(row=0, column=3, padx=2)
        btn_apply_size = tk.Button(size_frame, text="সেট", command=self.apply_transforms, bg="#e2e8f0", fg="black")
        btn_apply_size.grid(row=0, column=4, padx=5)
        
        # ৪. ঘূর্ণন
        lbl_sec2 = tk.Label(left_panel, text="৩. ম্যানুয়াল ঘূর্ণন (কোণ):", font=("Arial", 11, "bold"), bg="white", fg="#1e293b")
        lbl_sec2.pack(anchor=tk.W, padx=15, pady=5)
        self.scale_rotate = tk.Scale(left_panel, from_=-180, to=180, orient=tk.HORIZONTAL, bg="white", resolution=0.5, command=self.apply_transforms)
        self.scale_rotate.pack(fill=tk.X, padx=15, pady=2)
        
        # ৫. কপি সংখ্যা (নির্দিষ্ট সিলেক্টেড ছবির জন্য)
        qty_frame = tk.Frame(left_panel, bg="white")
        qty_frame.pack(fill=tk.X, padx=15, pady=10)
        tk.Label(qty_frame, text="এই ছবির কপি সংখ্যা:", font=("Arial", 10, "bold"), bg="white").pack(side=tk.LEFT)
        self.ent_qty = tk.Entry(qty_frame, width=8, font=("Arial", 10, "bold"))
        self.ent_qty.insert(0, "5")
        self.ent_qty.pack(side=tk.LEFT, padx=5)
        btn_update_qty = tk.Button(qty_frame, text="কপি আপডেট", command=self.update_current_qty, bg="#e2e8f0", fg="black")
        btn_update_qty.pack(side=tk.LEFT, padx=2)
        
        # ৬. পেপার ও ওরিয়েন্টেশন সেটিংস
        lbl_sec3 = tk.Label(left_panel, text="৪. পেপার ও ওরিয়েন্টেশন সেটিংস:", font=("Arial", 11, "bold"), bg="white", fg="#1e293b")
        lbl_sec3.pack(anchor=tk.W, padx=15, pady=10)
        
        paper_frame = tk.Frame(left_panel, bg="white")
        paper_frame.pack(fill=tk.X, padx=15, pady=2)
        tk.Label(paper_frame, text="পেপার সাইজ:", bg="white").grid(row=0, column=0, sticky=tk.W, pady=2)
        self.combo_paper = ttk.Combobox(paper_frame, values=list(self.paper_sizes.keys()), state="readonly", width=18)
        self.combo_paper.current(0)
        self.combo_paper.bind("<<ComboboxSelected>>", lambda e: self.generate_print_sheet())
        self.combo_paper.grid(row=0, column=1, padx=5, pady=2)
        
        tk.Label(paper_frame, text="ওরিয়েন্টেশন:", bg="white").grid(row=1, column=0, sticky=tk.W, pady=5)
        self.orient_var = tk.StringVar(value="Portrait")
        rad_portrait = tk.Radiobutton(paper_frame, text="Portrait", variable=self.orient_var, value="Portrait", bg="white", command=self.generate_print_sheet)
        rad_portrait.grid(row=1, column=1, sticky=tk.W, padx=5)
        rad_landscape = tk.Radiobutton(paper_frame, text="Landscape", variable=self.orient_var, value="Landscape", bg="white", command=self.generate_print_sheet)
        rad_landscape.grid(row=1, column=1, sticky=tk.E, padx=5)
        
        # মার্জিন সেটিংস
        margin_frame = tk.LabelFrame(left_panel, text=" পেপার মার্জিন (পিক্সেল) ", bg="white", font=("Arial", 10, "bold"))
        margin_frame.pack(fill=tk.X, padx=15, pady=5)
        tk.Label(margin_frame, text="বাম (Left):", bg="white").grid(row=0, column=0, padx=2, pady=5)
        self.ent_m_left = tk.Entry(margin_frame, width=5)
        self.ent_m_left.insert(0, "120")
        self.ent_m_left.grid(row=0, column=1, padx=2, pady=5)
        tk.Label(margin_frame, text="উপর (Top):", bg="white").grid(row=0, column=2, padx=2, pady=5)
        self.ent_m_top = tk.Entry(margin_frame, width=5)
        self.ent_m_top.insert(0, "120")
        self.ent_m_top.grid(row=0, column=3, padx=2, pady=5)
        btn_apply_margin = tk.Button(margin_frame, text="আপডেট", command=self.generate_print_sheet, bg="#0f172a", fg="white", font=("Arial", 9, "bold"))
        btn_apply_margin.grid(row=0, column=4, padx=5, pady=5)
        
        self.border_var = tk.BooleanVar(value=True)
        chk_border = tk.Checkbutton(left_panel, text="ছবির চারপাশে চিকন কালো বর্ডার দিন", variable=self.border_var, bg="white", command=self.apply_transforms)
        chk_border.pack(anchor=tk.W, padx=15, pady=5)
        
        # ৭. প্রিভিউ মোড বাটন
        lbl_view = tk.Label(left_panel, text="৫. প্রিভিউ মোড পরিবর্তন করুন:", font=("Arial", 11, "bold"), bg="white", fg="#1e293b")
        lbl_view.pack(anchor=tk.W, padx=15, pady=5)
        
        view_frame = tk.Frame(left_panel, bg="white")
        view_frame.pack(fill=tk.X, padx=15, pady=2)
        self.btn_view_photo = tk.Button(view_frame, text="সিলেক্টেড ছবি প্রিভিউ", command=lambda: self.switch_preview_mode("photo"), bg="#cbd5e1", fg="black", width=17)
        self.btn_view_photo.grid(row=0, column=0, padx=2)
        self.btn_view_sheet = tk.Button(view_frame, text="সম্পূর্ণ শিট প্রিভিউ", command=lambda: self.switch_preview_mode("sheet"), bg="#e2e8f0", fg="black", width=17)
        self.btn_view_sheet.grid(row=0, column=1, padx=2)
        
        self.btn_save = tk.Button(left_panel, text="🖨️ প্রিন্ট শিট তৈরি (PDF সেভ করুন)", command=self.save_pdf, font=("Arial", 12, "bold"), bg="#dc2626", fg="white", state=tk.DISABLED, cursor="hand2")
        self.btn_save.pack(fill=tk.X, padx=15, pady=20)
        
        self.lbl_status = tk.Label(left_panel, text="কোনো ছবি আপলোড করা নেই।", font=("Arial", 9, "italic"), bg="white", fg="gray")
        self.lbl_status.pack(pady=5)
        
        self.lbl_prev_title = tk.Label(right_panel, text="লাইভ এডিটিং ও ক্রপিং প্রিভিউ স্ক্রিন", font=("Arial", 11, "bold"), bg="white", fg="#1e293b")
        self.lbl_prev_title.pack(pady=10)
        
        self.canvas = tk.Canvas(right_panel, bg="#f1f5f9", cursor="cross")
        self.canvas.pack(fill=tk.BOTH, expand=True, padx=15, pady=15)
        
        self.canvas.bind("<ButtonPress-1>", self.on_crop_start)
        self.canvas.bind("<B1-Motion>", self.on_crop_drag)
        self.canvas.bind("<ButtonRelease-1>", self.on_crop_end)

    def upload_image(self):
        file_paths = filedialog.askopenfilenames(title="এক বা একাধিক ফটো সিলেক্ট করুন", filetypes=[("Image Files", "*.jpg *.jpeg *.png *.webp")])
        if not file_paths: return
        
        for path in file_paths:
            try:
                file_bytes = np.fromfile(path, dtype=np.uint8)
                raw_img = cv2.imdecode(file_bytes, cv2.IMREAD_COLOR)
            except Exception:
                raw_img = cv2.imread(path)
                
            if raw_img is not None:
                name = os.path.basename(path)
                img_data = {
                    'raw': raw_img,
                    'cropped': raw_img.copy(),
                    'processed': None,
                    'qty': 5,
                    'name': f"{name} (কপি: 5)"
                }
                self.images_list.append(img_data)
        
        self.update_gallery_box()
        # সর্বশেষ আপলোড করা ছবিটি ডিফল্ট সিলেক্ট হবে
        self.gallery_box.selection_clear(0, tk.END)
        self.gallery_box.selection_set(tk.END)
        self.on_image_selected(None)
        
        self.btn_save.config(state=tk.NORMAL)
        self.lbl_status.config(text="ছবি সফলভাবে যুক্ত হয়েছে।", fg="green")

    def update_gallery_box(self):
        self.gallery_box.delete(0, tk.END)
        for img in self.images_list:
            self.gallery_box.insert(tk.END, img['name'])

    def on_image_selected(self, event):
        selection = self.gallery_box.curselection()
        if not selection: return
        
        self.selected_index = selection[0]
        img_data = self.images_list[self.selected_index]
        
        # UI এর কপি সংখ্যা আপডেট করা
        self.ent_qty.delete(0, tk.END)
        self.ent_qty.insert(0, str(img_data['qty']))
        
        if hasattr(self, 'scale_rotate'):
            self.scale_rotate.set(0)
            
        self.apply_transforms()

    def delete_selected_image(self):
        if self.selected_index is None: return
        self.images_list.pop(self.selected_index)
        self.selected_index = None
        self.update_gallery_box()
        
        if self.images_list:
            self.gallery_box.selection_set(0)
            self.on_image_selected(None)
        else:
            self.canvas.delete("all")
            self.btn_save.config(state=tk.DISABLED)
            self.lbl_status.config(text="কোনো ছবি আপলোড করা নেই।", fg="gray")

    def update_current_qty(self):
        if self.selected_index is None: return
        try:
            new_qty = int(self.ent_qty.get())
            if new_qty < 0: raise ValueError
        except ValueError:
            messagebox.showerror("Error", "সঠিক সংখ্যা লিখুন।")
            return
            
        self.images_list[self.selected_index]['qty'] = new_qty
        base_name = self.images_list[self.selected_index]['name'].split(" (কপি:")[0]
        self.images_list[self.selected_index]['name'] = f"{base_name} (কপি: {new_qty})"
        
        self.update_gallery_box()
        self.gallery_box.selection_set(self.selected_index)
        self.generate_print_sheet()

    def set_bg_color(self, r, g, b):
        self.bg_color_rgb = (r, g, b)
        self.apply_transforms()

    def on_crop_start(self, event):
        if self.selected_index is None or self.preview_mode == "sheet": return
        self.crop_start_x = event.x
        self.crop_start_y = event.y
        if self.crop_rect:
            self.canvas.delete(self.crop_rect)
        self.crop_rect = self.canvas.create_rectangle(self.crop_start_x, self.crop_start_y, event.x, event.y, outline="red", width=2, dash=(4, 4))

    def on_crop_drag(self, event):
        if self.selected_index is None or self.preview_mode == "sheet": return
        self.canvas.coords(self.crop_rect, self.crop_start_x, self.crop_start_y, event.x, event.y)

    def on_crop_end(self, event):
        if self.selected_index is None or self.preview_mode == "sheet": return
        end_x, end_y = event.x, event.y
        
        img_data = self.images_list[self.selected_index]
        canvas_w = self.canvas.winfo_width()
        canvas_h = self.canvas.winfo_height()
        img_h, img_w = img_data['raw'].shape[:2]
        
        scale = min(canvas_w/img_w, canvas_h/img_h)
        offset_x = (canvas_w - img_w * scale) / 2
        offset_y = (canvas_h - img_h * scale) / 2
        
        x1 = int((min(self.crop_start_x, end_x) - offset_x) / scale)
        y1 = int((min(self.crop_start_y, end_y) - offset_y) / scale)
        x2 = int((max(self.crop_start_x, end_x) - offset_x) / scale)
        y2 = int((max(self.crop_start_y, end_y) - offset_y) / scale)
        
        x1, y1 = max(0, x1), max(0, y1)
        x2, y2 = min(img_w, x2), min(img_h, y2)
        
        if (x2 - x1) > 20 and (y2 - y1) > 20:
            img_data['cropped'] = img_data['raw'][y1:y2, x1:x2]
            self.apply_transforms()

    def change_background_fast(self, cv_img):
        h, w = cv_img.shape[:2]
        if h < 10 or w < 10: return cv_img
        gray = cv2.cvtColor(cv_img, cv2.COLOR_BGR2GRAY)
        blur = cv2.GaussianBlur(gray, (5, 5), 0)
        _, alpha = cv2.threshold(blur, 240, 255, cv2.THRESH_BINARY_INV)
        mask_blur = cv2.GaussianBlur(alpha, (5, 5), 0)
        mask_normalized = mask_blur.astype(float) / 255.0
        
        bg_color_bgr = (self.bg_color_rgb[2], self.bg_color_rgb[1], self.bg_color_rgb[0])
        new_bg = np.full_like(cv_img, bg_color_bgr)
        
        out = np.zeros_like(cv_img, dtype=np.uint8)
        for i in range(3):
            out[:,:,i] = (mask_normalized * cv_img[:,:,i].astype(float) + (1.0 - mask_normalized) * new_bg[:,:,i].astype(float)).astype(np.uint8)
        return out

    def apply_transforms(self, *args):
        if self.selected_index is None: return
        img_data = self.images_list[self.selected_index]
        
        angle = float(self.scale_rotate.get()) if hasattr(self, 'scale_rotate') else 0.0
        h, w = img_data['cropped'].shape[:2]
        M = cv2.getRotationMatrix2D((w // 2, h // 2), angle, 1.0)
        rotated = cv2.warpAffine(img_data['cropped'], M, (w, h), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)
        
        bg_changed = self.change_background_fast(rotated)
        pil_img = Image.fromarray(cv2.cvtColor(bg_changed, cv2.COLOR_BGR2RGB))
        
        try:
            mm_w, mm_h = float(self.ent_width.get()), float(self.ent_height.get())
        except ValueError:
            mm_w, mm_h = 35, 45
            
        px_w, px_h = int(mm_w * 11.81), int(mm_h * 11.81)
        processed = pil_img.resize((px_w, px_h), Image.Resampling.LANCZOS)
        
        if self.border_var.get():
            processed = ImageOps.expand(processed, border=3, fill='black')
            
        img_data['processed'] = processed
        
        self.generate_print_sheet(redraw=False)
        self.update_canvas_preview()

    def generate_print_sheet(self, redraw=True):
        if not self.images_list: return
        
        try:
            margin_left = int(self.ent_m_left.get())
            margin_top = int(self.ent_m_top.get())
        except ValueError:
            return
            
        selected_paper = self.combo_paper.get()
        base_w, base_h = self.paper_sizes[selected_paper]
        paper_w, paper_h = (base_h, base_w) if self.orient_var.get() == "Landscape" else (base_w, base_h)
        
        spacing_x, spacing_y = 40, 50
        self.sheet_pil_img = Image.new("RGB", (paper_w, paper_h), "white")
        cx, cy = margin_left, margin_top
        
        # প্রতিটি ছবির নিজ নিজ কপি অনুযায়ী লুপ চলবে
        for img_data in self.images_list:
            photo = img_data['processed']
            if photo is None: continue
            
            photo_w, photo_h = photo.size
            for _ in range(img_data['qty']):
                if cx + photo_w > paper_w - margin_left:
                    cx = margin_left
                    cy += photo_h + spacing_y
                if cy + photo_h > paper_h - margin_top:
                    break 
                self.sheet_pil_img.paste(photo, (cx, cy))
                cx += photo_w + spacing_x
                
        if redraw:
            self.update_canvas_preview()

    def switch_preview_mode(self, mode):
        self.preview_mode = mode
        if mode == "photo":
            self.lbl_prev_title.config(text="সিলেক্টেড ছবি এডিটিং ও ক্রপিং মোড")
            self.btn_view_photo.config(bg="#cbd5e1")
            self.btn_view_sheet.config(bg="#e2e8f0")
        else:
            self.lbl_prev_title.config(text=f"সম্পূর্ণ শিট প্রিভিউ (সব ছবি একসাথে)")
            self.btn_view_photo.config(bg="#e2e8f0")
            self.btn_view_sheet.config(bg="#cbd5e1")
            self.generate_print_sheet()
        self.update_canvas_preview()

    def update_canvas_preview(self):
        canvas_w = self.canvas.winfo_width()
        canvas_h = self.canvas.winfo_height()
        if canvas_w < 10: canvas_w, canvas_h = 650, 480 
        
        self.canvas.delete("all")
        
        if self.preview_mode == "photo" and self.selected_index is not None:
            img_data = self.images_list[self.selected_index]
            if img_data['processed'] is not None:
                preview_copy = img_data['processed'].copy()
                preview_copy.thumbnail((canvas_w, canvas_h))
                self.preview_tk_img = ImageTk.PhotoImage(preview_copy)
                self.canvas.create_image(canvas_w//2, canvas_h//2, image=self.preview_tk_img, anchor=tk.CENTER)
                self.crop_rect = None 
            
        elif self.preview_mode == "sheet" and self.sheet_pil_img is not None:
            preview_copy = self.sheet_pil_img.copy()
            preview_copy.thumbnail((canvas_w, canvas_h))
            self.preview_tk_img = ImageTk.PhotoImage(preview_copy)
            
            sh_w, sh_h = preview_copy.size
            x0 = (canvas_w - sh_w) // 2
            y0 = (canvas_h - sh_h) // 2
            self.canvas.create_rectangle(x0, y0, x0 + sh_w, y0 + sh_h, fill="white", outline="#94a3b8", width=2)
            self.canvas.create_image(canvas_w//2, canvas_h//2, image=self.preview_tk_img, anchor=tk.CENTER)

    def save_pdf(self):
        if not self.images_list: return
        output_path = filedialog.asksaveasfilename(defaultextension=".pdf", filetypes=[("PDF Files", "*.pdf")])
        if not output_path: return
        
        try:
            margin_left = int(self.ent_m_left.get())
            margin_top = int(self.ent_m_top.get())
        except ValueError:
            return
            
        selected_paper = self.combo_paper.get()
        base_w, base_h = self.paper_sizes[selected_paper]
        paper_w, paper_h = (base_h, base_w) if self.orient_var.get() == "Landscape" else (base_w, base_h)
        
        spacing_x, spacing_y = 40, 50
        pages = []
        cx, cy = margin_left, margin_top
        current_page = Image.new("RGB", (paper_w, paper_h), "white")
        
        for img_data in self.images_list:
            photo = img_data['processed']
            if photo is None: continue
            photo_w, photo_h = photo.size
            
            for _ in range(img_data['qty']):
                if cx + photo_w > paper_w - margin_left:
                    cx = margin_left
                    cy += photo_h + spacing_y
                if cy + photo_h > paper_h - margin_top:
                    pages.append(current_page)
                    current_page = Image.new("RGB", (paper_w, paper_h), "white")
                    cx, cy = margin_left, margin_top
                current_page.paste(photo, (cx, cy))
                cx += photo_w + spacing_x
                
        pages.append(current_page)
        pages[0].save(output_path, "PDF", resolution=300.0, save_all=True, append_images=pages[1:])
        messagebox.showinfo("Success", "সবগুলো ছবি একসাথে সাজিয়ে সফলভাবে PDF তৈরি হয়েছে!")

if __name__ == '__main__':
    root = tk.Tk()
    app = MultiImagePassportMaker(root)
    
    if sys.platform.startswith('win'):
        import ctypes
        root.after(1000, lambda: ctypes.windll.user32.ShowWindow(ctypes.windll.kernel32.GetConsoleWindow(), 0))
        
    root.after(200, lambda: root.bind("<Configure>", lambda e: app.update_canvas_preview()))
    root.mainloop()