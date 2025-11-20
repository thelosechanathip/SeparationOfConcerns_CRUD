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