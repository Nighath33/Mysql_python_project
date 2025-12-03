"""
Student Management System — Upgraded
Features included:
- Admin login (username: admin, password: admin123)
- Pretty table display (no external libs)
- Sorting options (by marks desc, name asc, course)
- Export all students to CSV
- Duplicate roll protection (checks before insert)
- Full CRUD + search
"""

import mysql.connector
from mysql.connector import Error
import csv
import getpass

# ---------- CONFIG ----------
DB_CONFIG = {
    "host": "localhost",
    "user": "root",
    "password": "Mysql@2003",   # <-- replace with your MySQL password
    "database": "student_db",
    "port": 3306
}

ADMIN_USER = "admin"
ADMIN_PASS = "admin123"
# ----------------------------

def connect():
    try:
        conn = mysql.connector.connect(**DB_CONFIG)
        return conn
    except Error as e:
        print("Error connecting to MySQL:", e)
        return None

# ---------- Utility: Pretty table (no external lib) ----------
def print_table(rows, headers):
    """rows: list of tuples, headers: list of str"""
    if not rows:
        print("\nNo records to show.\n")
        return

    # Convert all items to str and compute column widths
    table = [[str(item) for item in row] for row in rows]
    cols = len(headers)
    widths = [len(headers[i]) for i in range(cols)]
    for r in table:
        for i in range(cols):
            widths[i] = max(widths[i], len(r[i]))

    # build separator and format strings
    sep = "+ " + " + ".join("-" * w for w in widths) + " +"
    header_line = "| " + " | ".join(headers[i].ljust(widths[i]) for i in range(cols)) + " |"

    print()
    print(sep)
    print(header_line)
    print(sep)
    for r in table:
        print("| " + " | ".join(r[i].ljust(widths[i]) for i in range(cols)) + " |")
    print(sep)
    print()

# ---------- CRUD & helpers ----------
def add_student():
    name = input("Enter Name: ").strip()
    roll = input("Enter Roll No: ").strip()
    course = input("Enter Course: ").strip()
    marks_text = input("Enter Marks: ").strip()
    try:
        marks = int(marks_text)
    except ValueError:
        print("Marks must be an integer.")
        return

    conn = connect()
    if conn is None:
        return
    try:
        cur = conn.cursor()
        # check duplicate roll first
        cur.execute("SELECT COUNT(*) FROM students WHERE roll=%s", (roll,))
        (count,) = cur.fetchone()
        if count:
            print(f"✘ Roll '{roll}' already exists. Use another roll number or update the student.")
            return

        cur.execute(
            "INSERT INTO students (name, roll, course, marks) VALUES (%s, %s, %s, %s)",
            (name, roll, course, marks)
        )
        conn.commit()
        print("✔ Student added successfully!")
    except Error as e:
        print("Database error:", e)
    finally:
        cur.close()
        conn.close()

def fetch_all(order_by=None):
    """
    order_by: None | "marks_desc" | "name_asc" | "course_asc"
    returns list of tuples
    """
    conn = connect()
    if conn is None:
        return []
    try:
        cur = conn.cursor()
        sql = "SELECT id, name, roll, course, marks FROM students"
        if order_by == "marks_desc":
            sql += " ORDER BY marks DESC"
        elif order_by == "name_asc":
            sql += " ORDER BY name ASC"
        elif order_by == "course_asc":
            sql += " ORDER BY course ASC"
        cur.execute(sql)
        rows = cur.fetchall()
        return rows
    except Error as e:
        print("Database error:", e)
        return []
    finally:
        cur.close()
        conn.close()

def view_students():
    print("Choose display option:")
    print("1. Default order (by id)")
    print("2. Sort by highest marks (descending)")
    print("3. Sort by name (A → Z)")
    print("4. Sort by course (A → Z)")
    choice = input("Choice (1-4): ").strip()
    order = None
    if choice == "2":
        order = "marks_desc"
    elif choice == "3":
        order = "name_asc"
    elif choice == "4":
        order = "course_asc"
    rows = fetch_all(order_by=order)
    print_table(rows, ["ID", "Name", "Roll", "Course", "Marks"])

def search_student():
    print("Search by:")
    print("1. Roll")
    print("2. Name (partial match)")
    print("3. Course")
    choice = input("Choice (1-3): ").strip()
    conn = connect()
    if conn is None:
        return
    try:
        cur = conn.cursor()
        if choice == "1":
            roll = input("Enter roll: ").strip()
            cur.execute("SELECT id, name, roll, course, marks FROM students WHERE roll=%s", (roll,))
        elif choice == "2":
            name = input("Enter name or partial name: ").strip()
            cur.execute("SELECT id, name, roll, course, marks FROM students WHERE name LIKE %s", (f"%{name}%",))
        elif choice == "3":
            course = input("Enter course: ").strip()
            cur.execute("SELECT id, name, roll, course, marks FROM students WHERE course=%s", (course,))
        else:
            print("Invalid choice.")
            return
        rows = cur.fetchall()
        print_table(rows, ["ID", "Name", "Roll", "Course", "Marks"])
    except Error as e:
        print("Database error:", e)
    finally:
        cur.close()
        conn.close()

def update_marks():
    roll = input("Enter roll to update marks: ").strip()
    new_marks_text = input("Enter new marks: ").strip()
    try:
        new_marks = int(new_marks_text)
    except ValueError:
        print("Marks must be an integer.")
        return
    conn = connect()
    if conn is None:
        return
    try:
        cur = conn.cursor()
        cur.execute("UPDATE students SET marks=%s WHERE roll=%s", (new_marks, roll))
        conn.commit()
        if cur.rowcount:
            print("✔ Marks updated.")
        else:
            print("✘ No student found with that roll.")
    except Error as e:
        print("Database error:", e)
    finally:
        cur.close()
        conn.close()

def delete_student():
    roll = input("Enter roll to delete: ").strip()
    conn = connect()
    if conn is None:
        return
    try:
        cur = conn.cursor()
        cur.execute("DELETE FROM students WHERE roll=%s", (roll,))
        conn.commit()
        if cur.rowcount:
            print("✔ Student deleted.")
        else:
            print("✘ No student found with that roll.")
    except Error as e:
        print("Database error:", e)
    finally:
        cur.close()
        conn.close()

def export_csv():
    rows = fetch_all()
    if not rows:
        print("No students to export.")
        return
    filename = input("Enter CSV filename (default students_export.csv): ").strip() or "students_export.csv"
    try:
        with open(filename, mode="w", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerow(["id", "name", "roll", "course", "marks"])
            for r in rows:
                writer.writerow(r)
        print(f"✔ Exported {len(rows)} records to '{filename}'")
    except Exception as e:
        print("Error writing CSV:", e)

# ---------- Login ----------
def login():
    print("=== Admin Login Required ===")
    # use getpass so password is not shown
    username = input("Username: ").strip()
    password = getpass.getpass("Password: ").strip()
    if username == ADMIN_USER and password == ADMIN_PASS:
        print("✔ Login successful.\n")
        return True
    else:
        print("✘ Login failed. Correct credentials: admin / admin123\n")
        return False

# ---------- Main menu ----------
def main_menu():
    while True:
        print("=== Student Management System ===")
        print("1. Add Student")
        print("2. View Students (with sorting)")
        print("3. Search Student")
        print("4. Update Marks")
        print("5. Delete Student")
        print("6. Export all to CSV")
        print("7. Exit")
        choice = input("Enter choice: ").strip()
        if choice == "1":
            add_student()
        elif choice == "2":
            view_students()
        elif choice == "3":
            search_student()
        elif choice == "4":
            update_marks()
        elif choice == "5":
            delete_student()
        elif choice == "6":
            export_csv()
        elif choice == "7":
            print("Goodbye!")
            break
        else:
            print("Invalid choice. Try again.")

# ---------- Program start ----------
if __name__ == "__main__":
    # require login first
    if login():
        main_menu()
    else:
        print("Exiting program.")
