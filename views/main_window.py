from PyQt6.QtWidgets import (QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, 
                             QLabel, QLineEdit, QPushButton, QTableWidget, 
                             QTableWidgetItem, QMessageBox, QHeaderView, QFormLayout,
                             QComboBox, QSpacerItem, QSizePolicy) # <--- เพิ่ม QComboBox, Spacer
from PyQt6.QtCore import Qt
from controllers.emp_controller import EmployeeController
import math # <--- เพิ่ม math เพื่อคำนวณจำนวนหน้า

class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("ระบบบันทึกข้อมูลพนักงาน (PyQt6 + MariaDB)")
        self.setGeometry(100, 100, 900, 700)

        self.controller = EmployeeController() # เรียกใช้ conntroller
        self.selected_id = None # ตัวแปรเก็บ ID ที่กำลังเลือกในตาราง

        # --- ตัวแปรสำหรับ Pagination ---
        self.current_page = 1      # หน้าปัจจุบัน
        self.page_size = 10        # จำนวนแถวต่อหน้า (Default)
        self.total_records = 0     # จำนวนข้อมูลทั้งหมด
        self.total_pages = 1       # จำนวนหน้าทั้งหมด

        self.init_ui()
        self.load_data() # โหลดข้อมูลเมื่อเปิดโปรแกรม

    def init_ui(self):
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        main_layout = QVBoxLayout()
        central_widget.setLayout(main_layout)

        # --- 1. ส่วนค้นหา (Search) ---
        search_layout = QHBoxLayout()
        self.input_search = QLineEdit()
        self.input_search.setPlaceholderText("พิมพ์เพื่อค้นหา...")
        self.input_search.textChanged.connect(self.on_search_changed) # แก้ชื่อฟังก์ชันเล็กน้อย
        search_layout.addWidget(QLabel("🔍 ค้นหา:"))
        search_layout.addWidget(self.input_search)
        main_layout.addLayout(search_layout)

        # --- 2. ส่วนฟอร์ม (Form) - เหมือนเดิม (ย่อโค้ดไว้นะครับ) ---
        form_layout = QFormLayout()
        self.input_name = QLineEdit()
        self.input_email = QLineEdit()
        self.input_position = QLineEdit()
        self.input_salary = QLineEdit()
        form_layout.addRow("ชื่อ:", self.input_name)
        form_layout.addRow("อีเมล:", self.input_email)
        form_layout.addRow("ตำแหน่ง:", self.input_position)
        form_layout.addRow("เงินเดือน:", self.input_salary)
        main_layout.addLayout(form_layout)

        # --- 3. ส่วนปุ่มจัดการ (Action Buttons) - เหมือนเดิม ---
        btn_layout = QHBoxLayout()
        self.btn_add = QPushButton("เพิ่มข้อมูล")
        self.btn_add.clicked.connect(self.add_data)
        self.btn_update = QPushButton("แก้ไข")
        self.btn_update.clicked.connect(self.update_data)
        self.btn_delete = QPushButton("ลบ")
        self.btn_delete.clicked.connect(self.delete_data)
        self.btn_clear = QPushButton("ล้างฟอร์ม")
        self.btn_clear.clicked.connect(self.clear_form)
        
        # จัด Style ให้ปุ่มเดิม
        self.btn_add.setStyleSheet("background-color: #4CAF50; color: white;")
        self.btn_update.setStyleSheet("background-color: #2196F3; color: white;")
        self.btn_delete.setStyleSheet("background-color: #f44336; color: white;")
        self.btn_update.setEnabled(False)
        self.btn_delete.setEnabled(False)

        btn_layout.addWidget(self.btn_add)
        btn_layout.addWidget(self.btn_update)
        btn_layout.addWidget(self.btn_delete)
        btn_layout.addWidget(self.btn_clear)
        main_layout.addLayout(btn_layout)

        # --- 4. ส่วนตาราง (Table) ---
        self.table = QTableWidget()
        self.table.setColumnCount(5)
        self.table.setHorizontalHeaderLabels(["ID", "ชื่อ", "อีเมล", "ตำแหน่ง", "เงินเดือน"])
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.table.cellClicked.connect(self.on_table_click)
        main_layout.addWidget(self.table)

        # --- 5. ส่วน Pagination (ของใหม่! ⭐) ---
        pagination_layout = QHBoxLayout()

        # 5.1 ตัวเลือกจำนวนแถว (Rows per page)
        self.combo_page_size = QComboBox()
        self.combo_page_size.addItems(["10", "20", "30", "40", "50", "100"])
        self.combo_page_size.currentTextChanged.connect(self.on_page_size_changed) # เมื่อเปลี่ยนค่า
        
        pagination_layout.addWidget(QLabel("แสดง:"))
        pagination_layout.addWidget(self.combo_page_size)
        pagination_layout.addWidget(QLabel("แถว/หน้า"))

        # ตัวคั่นดันปุ่มไปขวา
        spacer = QSpacerItem(40, 20, QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum)
        pagination_layout.addItem(spacer)

        # 5.2 ปุ่มเปลี่ยนหน้า
        self.btn_prev = QPushButton("< ก่อนหน้า")
        self.btn_prev.clicked.connect(self.prev_page)
        
        self.lbl_page_info = QLabel("หน้า 1 / 1")
        self.lbl_page_info.setStyleSheet("font-weight: bold; margin: 0 10px;")

        self.btn_next = QPushButton("ถัดไป >")
        self.btn_next.clicked.connect(self.next_page)

        pagination_layout.addWidget(self.btn_prev)
        pagination_layout.addWidget(self.lbl_page_info)
        pagination_layout.addWidget(self.btn_next)

        main_layout.addLayout(pagination_layout)

    # --- Logic การโหลดข้อมูล ---
    def load_data(self):
        """โหลดข้อมูลตามหน้า (Page) และคำค้นหา"""
        keyword = self.input_search.text()
        
        # 1. นับจำนวนข้อมูลทั้งหมดก่อน เพื่อคำนวณหน้า
        self.total_records = self.controller.get_total_count(keyword)
        
        # คำนวณจำนวนหน้าทั้งหมด
        self.total_pages = math.ceil(self.total_records / self.page_size)
        if self.total_pages < 1: self.total_pages = 1

        # เช็คว่าหน้าปัจจุบันเกินหน้าทั้งหมดไหม (เช่น ลบข้อมูลหน้าสุดท้ายจนหมด)
        if self.current_page > self.total_pages:
            self.current_page = self.total_pages

        # 2. คำนวณ Offset (ข้ามไปกี่แถว)
        # สูตร: (หน้าปัจจุบัน - 1) * จำนวนต่อหน้า
        offset = (self.current_page - 1) * self.page_size

        # 3. ดึงข้อมูลจาก Controller
        rows = self.controller.get_employees_paginated(self.page_size, offset, keyword)
        
        # 4. แสดงผล
        self.populate_table(rows)
        self.update_pagination_controls()

    def populate_table(self, rows):
        self.table.setRowCount(0)
        for row_idx, row_data in enumerate(rows):
            self.table.insertRow(row_idx)
            for col_idx, data in enumerate(row_data):
                item = QTableWidgetItem(str(data))
                item.setFlags(item.flags() ^ Qt.ItemFlag.ItemIsEditable)
                self.table.setItem(row_idx, col_idx, item)

    def update_pagination_controls(self):
        """อัปเดตสถานะปุ่มและป้ายบอกหน้า"""
        self.lbl_page_info.setText(f"หน้า {self.current_page} / {self.total_pages} (ทั้งหมด {self.total_records} รายการ)")
        
        # ปิดปุ่มย้อนกลับ ถ้าอยู่หน้า 1
        self.btn_prev.setEnabled(self.current_page > 1)
        
        # ปิดปุ่มถัดไป ถ้าอยู่หน้าสุดท้าย
        self.btn_next.setEnabled(self.current_page < self.total_pages)

    # --- Event Handlers ของ Pagination ---
    def on_page_size_changed(self, value):
        """เมื่อเปลี่ยนจำนวนแถวต่อหน้า"""
        self.page_size = int(value)
        self.current_page = 1 # รีเซ็ตกลับไปหน้าแรกเสมอ
        self.load_data()

    def prev_page(self):
        if self.current_page > 1:
            self.current_page -= 1
            self.load_data()

    def next_page(self):
        if self.current_page < self.total_pages:
            self.current_page += 1
            self.load_data()

    def on_search_changed(self):
        """เมื่อพิมพ์ค้นหา ให้รีเซ็ตไปหน้า 1"""
        self.current_page = 1
        self.load_data()

    def add_data(self):
        name = self.input_name.text()
        email = self.input_email.text()
        position = self.input_position.text()
        salary = self.input_salary.text()

        success, message = self.controller.add_employee(name, email, position, salary)

        if success:
            QMessageBox.information(self, "สำเร็จ", message)
            self.clear_form()
            self.load_data()
        else:
            QMessageBox.warning(self, "ข้อผิดพลาด", message)

    def on_table_click(self, row, column):
        """เมื่อคลิกที่ตาราง ให้ดึงข้อมูลมาใส่ในช่อง Input"""
        self.selected_id = self.table.item(row, 0).text()
        self.input_name.setText(self.table.item(row, 1).text())
        self.input_email.setText(self.table.item(row, 2).text())
        self.input_position.setText(self.table.item(row, 3).text())
        self.input_salary.setText(self.table.item(row, 4).text())

        # เปิดปุ่มแก้ไขและลบ
        self.btn_update.setEnabled(True)
        self.btn_delete.setEnabled(True)
        self.btn_add.setEnabled(False)

    def update_data(self):
        if not self.selected_id: return

        name = self.input_name.text()
        email = self.input_email.text()
        position = self.input_position.text()
        salary = self.input_salary.text()

        success, message = self.controller.update_employee(self.selected_id, name, email, position, salary)

        if success:
            QMessageBox.information(self, "สำเร็จ", message)
            self.clear_form()
            self.load_data()
        else:
            QMessageBox.warning(self, "ข้อผิดพลาด", message)

    def delete_data(self):
        if not self.selected_id: return

        confirm = QMessageBox.question(
            self, "ยืนยัน", "คุณแน่ใจหรือไม่ที่จะลบข้อมูลนี้?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        )

        if confirm == QMessageBox.StandardButton.Yes:
            success, message = self.controller.delete_employee(self.selected_id)
            if success:
                QMessageBox.information(self, "สำเร็จ", message)
                self.clear_form()
                self.load_data()
            else:
                QMessageBox.warning(self, "ข้อผิดพลาด", message)

    def clear_form(self):
        self.input_name.clear()
        self.input_email.clear()
        self.input_position.clear()
        self.input_salary.clear()
        self.selected_id = None

        self.btn_update.setEnabled(False)
        self.btn_delete.setEnabled(False)
        self.btn_add.setEnabled(True)