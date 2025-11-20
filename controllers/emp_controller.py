from database.db_manager import DatabaseManager
from validator_collection import validators, errors

class EmployeeController:
    def __init__(self):
        self.db = DatabaseManager()

    def get_employees_paginated(self, limit, offset, keyword=""):
        """ดึงข้อมูลแบบแบ่งหน้า และรองรับการค้นหาด้วย"""
        conn = self.db.connect()
        if conn:
            try:
                cursor = conn.cursor()

                # ❌ บรรทัดเดิมที่ผิด: cursor.execute("SELECT * FROM employees")
                # ✅ แก้เป็น: สร้างตัวแปร sql เก็บไว้ก่อน (ยังไม่ execute)
                sql = "SELECT * FROM employees" 
                params = []

                # ถ้ามีคำค้นหา ให้เติม WHERE
                if keyword:
                    sql += " WHERE name LIKE %s OR email LIKE %s OR position LIKE %s"
                    search_val = f"%{keyword}%"
                    
                    # ❌ บรรทัดเดิมที่ผิด: params.extend({search_val...}) -> ปีกกาคือ Set มันจะตัดคำซ้ำออก ทำให้ parameter ไม่ครบ 3 ตัว
                    # ✅ แก้เป็น: ใช้ [] (List) เพื่อรักษาจำนวน parameter ให้ครบ 3 ตัว
                    params.extend([search_val, search_val, search_val])

                # เติม Order และ Limit/Offset เสมอ
                sql += " ORDER BY id DESC LIMIT %s OFFSET %s"
                
                # แปลง limit, offset เป็น int เพื่อความชัวร์
                params.extend([int(limit), int(offset)])

                # สั่งรันคำสั่ง SQL ที่ประกอบร่างเสร็จแล้วตรงนี้ทีเดียว
                cursor.execute(sql, tuple(params))
                results = cursor.fetchall()
                self.db.close()
                return results
            except Exception as e:
                self.db.close()
                print(f"Error getting paginated data: {e}")
                return []
        return []
    
    # เพิ่มฟังก์ชันนับจำนวนข้อมูลทั้งหมด (เพื่อคำนวณจำนวนหน้า)
    def get_total_count(self, keyword=""):
        """นับจำนวนแถวทั้งหมดตามเงื่อนไข"""
        conn = self.db.connect()
        if conn:
            try:
                cursor = conn.cursor()
                sql = "SELECT COUNT(*) FROM employees"
                params = []

                if keyword:
                    sql += " WHERE name LIKE %s OR email LIKE %s OR position LIKE %s"
                    search_val = f"%{keyword}%"
                    params.extend([search_val, search_val, search_val])
                    cursor.execute(sql, tuple(params))
                else:
                    cursor.execute(sql)

                count = cursor.fetchone()[0] # ดึงตัวเลขออกมา
                self.db.close()
                return count
            except Exception as e:
                self.db.close()
                return 0
        return 0
    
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

        #  Validation ซ้ำเพื่อความชัวร์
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
                sql = "DELETE FROM employees WHERE id =%s"
                cursor.execute(sql, (emp_id,))
                conn.commit()
                self.db.close()
                return True, "ลบข้อมูลสำเร็จ"
            except Exception as e:
                self.db.close()
                return False, f"Error: {e}"
        return False, "Connection Error"
    
    def search_employees(self, keyword):
        """ค้นหาข้อมูลตามคำหลัก (Search)"""
        conn = self.db.connect()
        if conn:
            try:
                cursor = conn.cursor()
                # ใช้ LIKE และ % เพื่อค้นหาคำที่มีส่วนประกอบ (เช่น พิมพ์ "Som" เจอ "Somsri")
                # ค้นหาทั้งจาก ชื่อ, อีเมล หรือ ตำแหน่ง
                sql = """
                    SELECT * FROM employees
                    WHERE name LIKE %s OR email LIKE %s OR position LIKE %s
                    ORDER BY id DESC
                """
                search_val = f"%{keyword}%" # ใส่ % หน้าหลังเพื่อให้หาตรงกลางคำได้
                cursor.execute(sql, (search_val, search_val, search_val))

                results = cursor.fetchall()
                self.db.close()
                return results
            except Exception as e:
                self.db.close()
                print(f"Search Error: {e}")
                return []
            
        return []