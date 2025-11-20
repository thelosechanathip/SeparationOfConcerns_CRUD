# Separation Of Concerns

## Install Dependencies
```bash
pip install PyQt6 mysql-connector-python validator_collection
```

## คำสั่ง MySQL
```
CREATE DATABASE IF NOT EXISTS company_db;
USE company_db;

CREATE TABLE IF NOT EXISTS employees (
    id INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(100) NOT NULL,
    email VARCHAR(100) NOT NULL UNIQUE,
    position VARCHAR(50) NOT NULL,
    salary DECIMAL(10, 2) NOT NULL
);
```

🗂 โครงสร้างโปรเจกต์ (Project Structure)
เราจะจัดระเบียบไฟล์แบบ MVC (Model-View-Controller) ฉบับย่อ เพื่อความสะอาด:
```
my_crud_app/
│
├── main.py                # ไฟล์หลักสำหรับรันโปรแกรม
├── database/
│   └── db_manager.py      # ไฟล์จัดการการเชื่อมต่อ Database โดยเฉพาะ
├── controllers/
│   └── emp_controller.py  # ไฟล์ Logic (CRUD + Validation)
└── views/
    └── main_window.py     # ไฟล์หน้าตาโปรแกรม (GUI)
```

1. สร้างตัวจัดการ Database (database/db_manager.py)
ไฟล์นี้มีหน้าที่เดียวคือ "เชื่อมต่อ" และ "ตัดการเชื่อมต่อ" อย่างปลอดภัย
```
# database/db_manager.py
import mysql.connector
from mysql.connector import Error

class DatabaseManager:
    def __init__(self):
        self.host = "localhost"
        self.user = "root"      # เปลี่ยนเป็น user ของคุณ
        self.password = ""      # เปลี่ยนเป็น password ของคุณ
        self.database = "company_db"
        self.connection = None

    def connect(self):
        """สร้างการเชื่อมต่อฐานข้อมูล"""
        try:
            self.connection = mysql.connector.connect(
                host=self.host,
                user=self.user,
                password=self.password,
                database=self.database
            )
            return self.connection
        except Error as e:
            print(f"Error connecting to MariaDB: {e}")
            return None

    def close(self):
        """ปิดการเชื่อมต่อ"""
        if self.connection and self.connection.is_connected():
            self.connection.close()
```

2. สร้าง Logic ควบคุมข้อมูล (controllers/emp_controller.py)
นี่คือ "สมอง" ของระบบ เราจะเขียนคำสั่ง SQL ที่นี่ และใส่ Validation เพื่อตรวจสอบความถูกต้องก่อนบันทึก
```
# controllers/emp_controller.py
from database.db_manager import DatabaseManager
from validator_collection import validators, errors

class EmployeeController:
    def __init__(self):
        self.db = DatabaseManager()

    def get_all_employees(self):
        """ดึงข้อมูลพนักงานทั้งหมด (Read)"""
        conn = self.db.connect()
        if conn:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM employees ORDER BY id DESC")
            results = cursor.fetchall()
            self.db.close()
            return results
        return []

    def add_employee(self, name, email, position, salary):
        """เพิ่มพนักงาน (Create) พร้อมตรวจสอบความถูกต้อง"""
        # 1. Validation (ตรวจสอบค่าว่างและรูปแบบ)
        if not name or not email or not position or not salary:
            return False, "กรุณากรอกข้อมูลให้ครบทุกช่อง"
        
        try:
            validators.email(email) # ตรวจสอบรูปแบบอีเมล
        except errors.InvalidEmailError:
            return False, "รูปแบบอีเมลไม่ถูกต้อง"

        # 2. Database Operation
        conn = self.db.connect()
        if conn:
            try:
                cursor = conn.cursor()
                # ใช้ Parameterized Query (%s) เพื่อป้องกัน SQL Injection
                sql = "INSERT INTO employees (name, email, position, salary) VALUES (%s, %s, %s, %s)"
                cursor.execute(sql, (name, email, position, float(salary)))
                conn.commit()
                self.db.close()
                return True, "บันทึกข้อมูลสำเร็จ"
            except Exception as e:
                self.db.close()
                if "Duplicate entry" in str(e):
                    return False, "อีเมลนี้มีอยู่ในระบบแล้ว"
                return False, f"Database Error: {e}"
        return False, "ไม่สามารถเชื่อมต่อฐานข้อมูลได้"

    def update_employee(self, emp_id, name, email, position, salary):
        """แก้ไขข้อมูล (Update)"""
        if not emp_id: return False, "ไม่พบ ID ที่จะแก้ไข"
        
        # Validation ซ้ำเพื่อความชัวร์
        try:
            validators.email(email)
        except:
            return False, "รูปแบบอีเมลไม่ถูกต้อง"

        conn = self.db.connect()
        if conn:
            try:
                cursor = conn.cursor()
                sql = "UPDATE employees SET name=%s, email=%s, position=%s, salary=%s WHERE id=%s"
                cursor.execute(sql, (name, email, position, float(salary), emp_id))
                conn.commit()
                self.db.close()
                return True, "แก้ไขข้อมูลสำเร็จ"
            except Exception as e:
                self.db.close()
                return False, f"Error: {e}"
        return False, "Connection Error"

    def delete_employee(self, emp_id):
        """ลบข้อมูล (Delete)"""
        conn = self.db.connect()
        if conn:
            try:
                cursor = conn.cursor()
                sql = "DELETE FROM employees WHERE id=%s"
                cursor.execute(sql, (emp_id,))
                conn.commit()
                self.db.close()
                return True, "ลบข้อมูลสำเร็จ"
            except Exception as e:
                self.db.close()
                return False, f"Error: {e}"
        return False, "Connection Error"
```

3. สร้างหน้าต่าง GUI (views/main_window.py)
เราจะสร้างหน้าจอที่แยกส่วน Input และส่วนตารางแสดงผล และเชื่อมต่อกับ Controller
```
# views/main_window.py
from PyQt6.QtWidgets import (QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, 
                             QLabel, QLineEdit, QPushButton, QTableWidget, 
                             QTableWidgetItem, QMessageBox, QHeaderView, QFormLayout)
from PyQt6.QtCore import Qt
from controllers.emp_controller import EmployeeController

class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("ระบบจัดการพนักงาน (PyQt6 + MariaDB)")
        self.setGeometry(100, 100, 800, 600)
        
        self.controller = EmployeeController() # เรียกใช้ Controller
        self.selected_id = None # ตัวแปรเก็บ ID ที่กำลังเลือกในตาราง

        self.init_ui()
        self.load_data() # โหลดข้อมูลเมื่อเปิดโปรแกรม

    def init_ui(self):
        # Main Widget
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        main_layout = QVBoxLayout()
        central_widget.setLayout(main_layout)

        # --- ส่วนฟอร์มกรอกข้อมูล (Form Section) ---
        form_layout = QFormLayout()
        
        self.input_name = QLineEdit()
        self.input_email = QLineEdit()
        self.input_position = QLineEdit()
        self.input_salary = QLineEdit()
        
        form_layout.addRow("ชื่อ-นามสกุล:", self.input_name)
        form_layout.addRow("อีเมล:", self.input_email)
        form_layout.addRow("ตำแหน่ง:", self.input_position)
        form_layout.addRow("เงินเดือน:", self.input_salary)
        
        main_layout.addLayout(form_layout)

        # --- ส่วนปุ่มกด (Buttons) ---
        btn_layout = QHBoxLayout()
        
        self.btn_add = QPushButton("เพิ่มข้อมูล (Add)")
        self.btn_add.setStyleSheet("background-color: #4CAF50; color: white;")
        self.btn_add.clicked.connect(self.add_data)
        
        self.btn_update = QPushButton("แก้ไข (Update)")
        self.btn_update.setStyleSheet("background-color: #2196F3; color: white;")
        self.btn_update.clicked.connect(self.update_data)
        self.btn_update.setEnabled(False) # ปิดไว้ก่อนจนกว่าจะเลือกตาราง

        self.btn_delete = QPushButton("ลบ (Delete)")
        self.btn_delete.setStyleSheet("background-color: #f44336; color: white;")
        self.btn_delete.clicked.connect(self.delete_data)
        self.btn_delete.setEnabled(False)

        self.btn_clear = QPushButton("ล้างฟอร์ม")
        self.btn_clear.clicked.connect(self.clear_form)

        btn_layout.addWidget(self.btn_add)
        btn_layout.addWidget(self.btn_update)
        btn_layout.addWidget(self.btn_delete)
        btn_layout.addWidget(self.btn_clear)
        
        main_layout.addLayout(btn_layout)

        # --- ส่วนตารางแสดงผล (Table) ---
        self.table = QTableWidget()
        self.table.setColumnCount(5)
        self.table.setHorizontalHeaderLabels(["ID", "ชื่อ", "อีเมล", "ตำแหน่ง", "เงินเดือน"])
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows) # เลือกทั้งแถว
        self.table.cellClicked.connect(self.on_table_click) # เมื่อคลิกที่ตาราง
        
        main_layout.addWidget(self.table)

    def load_data(self):
        """ดึงข้อมูลจาก DB มาแสดงในตาราง"""
        rows = self.controller.get_all_employees()
        self.table.setRowCount(0) # ล้างตารางเก่า
        
        for row_idx, row_data in enumerate(rows):
            self.table.insertRow(row_idx)
            for col_idx, data in enumerate(row_data):
                self.table.setItem(row_idx, col_idx, QTableWidgetItem(str(data)))

    def add_data(self):
        name = self.input_name.text()
        email = self.input_email.text()
        pos = self.input_position.text()
        salary = self.input_salary.text()

        success, message = self.controller.add_employee(name, email, pos, salary)
        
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
        pos = self.input_position.text()
        salary = self.input_salary.text()

        success, message = self.controller.update_employee(self.selected_id, name, email, pos, salary)
        
        if success:
            QMessageBox.information(self, "สำเร็จ", message)
            self.clear_form()
            self.load_data()
        else:
            QMessageBox.warning(self, "ข้อผิดพลาด", message)

    def delete_data(self):
        if not self.selected_id: return
        
        confirm = QMessageBox.question(self, "ยืนยัน", "คุณแน่ใจหรือไม่ที่จะลบข้อมูลนี้?", 
                                       QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No)
        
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
```

4. สร้างไฟล์รันหลัก (main.py)
ไฟล์นี้สั้นที่สุด มีหน้าที่แค่ปลุกโปรแกรมให้ตื่น
```
# main.py
import sys
from PyQt6.QtWidgets import QApplication
from views.main_window import MainWindow

if __name__ == "__main__":
    app = QApplication(sys.argv)
    
    # ตกแต่ง Style (Optional: เพื่อความสวยงามแบบ Modern)
    app.setStyle("Fusion") 
    
    window = MainWindow()
    window.show()
    
    sys.exit(app.exec())
```

## โหมด Debug
```
import sys
import traceback  # เพิ่มตัวนี้เพื่อดู error

try:
    from PyQt6.QtWidgets import QApplication
    # ใส่ print เพื่อเช็คว่า Import ผ่านไหม
    print("1. Import PyQt6 สำเร็จ")
    
    from views.main_window import MainWindow
    print("2. Import MainWindow สำเร็จ")

    if __name__ == "__main__":
        print("3. กำลังเริ่มโปรแกรม...")
        app = QApplication(sys.argv)
        app.setStyle("Fusion")
        
        print("4. กำลังสร้างหน้าต่าง...")
        window = MainWindow()
        
        print("5. แสดงหน้าต่าง")
        window.show()
        
        sys.exit(app.exec())

except Exception as e:
    # ถ้ามี Error อะไรก็ตาม มันจะโชว์ตรงนี้ครับ
    print("\n!!! เกิดข้อผิดพลาด !!!")
    print("-----------------------")
    traceback.print_exc()
    print("-----------------------")
    input("กด Enter เพื่อปิดโปรแกรม...") # หยุดหน้าจอไว้ให้อ่าน
```