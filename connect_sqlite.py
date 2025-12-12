import sqlite3
import pandas as pd

# ---------------------------------------------
# Connect to SQLite
# ---------------------------------------------
conn = sqlite3.connect("supermaids.db")
cur = conn.cursor()

def show_all(label):
    print(f"\n========== {label} ==========")
    for table in ["Client", "Employee", "Requirement",
                  "Equipment", "Req_Equip", "Req_Emp"]:
        print(f"\nTable: {table}")
        try:
            df = pd.read_sql_query(f"SELECT * FROM {table};", conn)
            print(df if not df.empty else "(empty)")
        except Exception:
            print("(table does not exist)")

# ---------------------------------------------
# Drop existing tables (if re-running)
# ---------------------------------------------
cur.executescript("""
DROP TABLE IF EXISTS Req_Emp;
DROP TABLE IF EXISTS Req_Equip;
DROP TABLE IF EXISTS Requirement;
DROP TABLE IF EXISTS Equipment;
DROP TABLE IF EXISTS Employee;
DROP TABLE IF EXISTS Client;
""")
conn.commit()
show_all("After dropping all tables")

# ---------------------------------------------
# Create schema
# ---------------------------------------------
cur.executescript("""
CREATE TABLE Client(
  ClientNo      INTEGER PRIMARY KEY,
  FirstName     TEXT NOT NULL,
  LastName      TEXT NOT NULL,
  Address       TEXT NOT NULL,
  Phone         TEXT NOT NULL UNIQUE
);

CREATE TABLE Employee(
  StaffNo       INTEGER PRIMARY KEY,
  FirstName     TEXT NOT NULL,
  LastName      TEXT NOT NULL,
  Address       TEXT NOT NULL,
  Salary        REAL  NOT NULL CHECK (Salary > 0),
  Phone         TEXT NOT NULL UNIQUE
);

CREATE TABLE Requirement(
  RequirementID INTEGER PRIMARY KEY,
  ClientNo      INTEGER NOT NULL,
  StartDate     TEXT NOT NULL,        -- ISO date 'YYYY-MM-DD'
  StartTime     TEXT NOT NULL,        -- 'HH:MM'
  Duration      INTEGER NOT NULL CHECK (Duration > 0),  -- minutes
  Comments      TEXT,
  FOREIGN KEY (ClientNo) REFERENCES Client(ClientNo)
);

CREATE TABLE Equipment(
  EquipmentID   INTEGER PRIMARY KEY,
  Description   TEXT NOT NULL,
  Usage         TEXT,
  Cost          REAL NOT NULL CHECK (Cost >= 0)
);

CREATE TABLE Req_Equip(
  RequirementID  INTEGER NOT NULL,
  EquipmentID    INTEGER NOT NULL,
  OccasionDate   TEXT    NOT NULL,
  QuantityNeeded INTEGER NOT NULL CHECK (QuantityNeeded > 0),
  PRIMARY KEY (RequirementID, EquipmentID, OccasionDate),
  FOREIGN KEY (RequirementID) REFERENCES Requirement(RequirementID),
  FOREIGN KEY (EquipmentID)   REFERENCES Equipment(EquipmentID)
);

CREATE TABLE Req_Emp(
  RequirementID INTEGER NOT NULL,
  StaffNo       INTEGER NOT NULL,
  PRIMARY KEY (RequirementID, StaffNo),
  FOREIGN KEY (RequirementID) REFERENCES Requirement(RequirementID),
  FOREIGN KEY (StaffNo)       REFERENCES Employee(StaffNo)
);
""")
conn.commit()
show_all("After creating schema")

# ---------------------------------------------
# Insert sample data into each table
# ---------------------------------------------
cur.executescript("""
INSERT INTO Client VALUES
 (1,'Alice','Brown','123 Main St','3051110001'),
 (2,'Bob','Cruz','200 Oak Ave','3051110002'),
 (3,'Carla','Diaz','55 Pine Rd','3051110003'),
 (4,'Daniel','Evans','77 Cedar Ln','3051110004'),
 (5,'Ella','Ford','90 Palm Dr','3051110005');
""")
conn.commit()
show_all("After inserting into Client")

cur.executescript("""
INSERT INTO Employee VALUES
 (10,'Maria','Lopez','12 Staff Way',18.5,'7862001001'),
 (11,'John','Nguyen','34 Staff Way',20.0,'7862001002'),
 (12,'Sara','Kim','56 Staff Way',19.0,'7862001003'),
 (13,'Liam','Patel','78 Staff Way',22.0,'7862001004'),
 (14,'Noah','Rossi','90 Staff Way',21.0,'7862001005');
""")
conn.commit()
show_all("After inserting into Employee")

cur.executescript("""
INSERT INTO Requirement VALUES
 (100,1,'2025-12-01','07:00',120,'Weekday morning clean'),
 (101,1,'2025-12-01','17:00',120,'Weekday evening clean'),
 (102,2,'2025-12-03','10:00',180,'Wednesday deep clean'),
 (103,3,'2025-12-05','09:00',90,'Office clean'),
 (104,4,'2025-12-07','08:00',60,'Quick visit');
""")
conn.commit()
show_all("After inserting into Requirement")

cur.executescript("""
INSERT INTO Equipment VALUES
 (1000,'Industrial floor cleaner','Floors',50.0),
 (1001,'Vacuum','Carpets',15.0),
 (1002,'Steam cleaner','Bathrooms',25.0),
 (1003,'Glass cleaner kit','Windows',10.0),
 (1004,'Disinfection sprayer','Surfaces',30.0);
""")
conn.commit()
show_all("After inserting into Equipment")

cur.executescript("""
INSERT INTO Req_Equip VALUES
 (100,1000,'2025-12-01',2),
 (100,1001,'2025-12-01',1),
 (101,1000,'2025-12-01',1),
 (102,1002,'2025-12-03',2),
 (103,1004,'2025-12-05',1);
""")
conn.commit()
show_all("After inserting into Req_Equip")

cur.executescript("""
INSERT INTO Req_Emp VALUES
 (100,10),
 (100,11),
 (101,11),
 (102,12),
 (103,13);
""")
conn.commit()
show_all("After inserting into Req_Emp")

# ---------------------------------------------
# Step c – 5 transactions as embedded SQL
# ---------------------------------------------

# 1) Add a new client and their cleaning requirement
cur.execute("""
    INSERT INTO Client (ClientNo, FirstName, LastName, Address, Phone)
    VALUES (?, ?, ?, ?, ?);
""", (6, "Grace", "Hill", "500 Sunset Blvd", "3051110006"))

cur.execute("""
    INSERT INTO Requirement
      (RequirementID, ClientNo, StartDate, StartTime, Duration, Comments)
    VALUES (?, ?, ?, ?, ?, ?);
""", (105, 6, "2025-12-10", "18:00", 120, "Evening clean for Grace"))

conn.commit()
print("\n--- Transaction 1: New client and requirement ---")
df = pd.read_sql_query("""
    SELECT c.ClientNo, c.FirstName, c.LastName,
           r.RequirementID, r.StartDate, r.StartTime
    FROM Client c
    JOIN Requirement r ON c.ClientNo = r.ClientNo
    WHERE c.ClientNo = 6;
""", conn)
print(df)

# 2) Remove equipment for an existing requirement
cur.execute("""
    DELETE FROM Req_Equip
    WHERE RequirementID = ?
      AND EquipmentID   = ?
      AND OccasionDate  = ?;
""", (100, 1001, "2025-12-01"))
conn.commit()

print("\n--- Transaction 2: Req_Equip after removing one equipment from requirement 100 ---")
df = pd.read_sql_query("SELECT * FROM Req_Equip WHERE RequirementID = 100;", conn)
print(df)

# 3) Assign one or more employees to a specific requirement
assignments = [
    (104, 13),
    (104, 14)
]
cur.executemany("""
    INSERT INTO Req_Emp (RequirementID, StaffNo)
    VALUES (?, ?);
""", assignments)
conn.commit()

print("\n--- Transaction 3: Req_Emp for requirement 104 ---")
df = pd.read_sql_query("""
    SELECT re.RequirementID, e.StaffNo, e.FirstName, e.LastName
    FROM Req_Emp re
    JOIN Employee e ON re.StaffNo = e.StaffNo
    WHERE re.RequirementID = 104;
""", conn)
print(df)

# 4) Retrieve schedule for a client, including equipment and staff
client_id = 1
sql_schedule = """
SELECT
    c.ClientNo,
    c.FirstName || ' ' || c.LastName AS ClientName,
    r.RequirementID,
    r.StartDate,
    r.StartTime,
    r.Duration,
    e.Description AS Equipment,
    re.OccasionDate,
    emp.FirstName || ' ' || emp.LastName AS EmployeeName
FROM Client c
JOIN Requirement r
  ON c.ClientNo = r.ClientNo
LEFT JOIN Req_Equip re
  ON r.RequirementID = re.RequirementID
LEFT JOIN Equipment e
  ON re.EquipmentID = e.EquipmentID
LEFT JOIN Req_Emp remp
  ON r.RequirementID = remp.RequirementID
LEFT JOIN Employee emp
  ON remp.StaffNo = emp.StaffNo
WHERE c.ClientNo = ?
ORDER BY r.RequirementID, re.OccasionDate, EmployeeName;
"""
print("\n--- Transaction 4: Full schedule (requirements, equipment, staff) for client 1 ---")
df = pd.read_sql_query(sql_schedule, conn, params=(client_id,))
print(df)

# 5) Change time, duration, comments for an existing requirement
cur.execute("""
    UPDATE Requirement
    SET StartTime = ?,
        Duration  = ?,
        Comments  = ?
    WHERE RequirementID = ?;
""", ("11:00", 150, "Updated Wednesday clean window", 102))
conn.commit()

print("\n--- Transaction 5: Requirement 102 after update ---")
df = pd.read_sql_query("""
    SELECT RequirementID, StartDate, StartTime, Duration, Comments
    FROM Requirement
    WHERE RequirementID = 102;
""", conn)
print(df)

# Final snapshot of all tables
show_all("Final contents after all transactions")

conn.close()
import sqlite3
import pandas as pd

# ---------------------------------------------
# Connect to SQLite
# ---------------------------------------------
conn = sqlite3.connect("supermaids.db")
cur = conn.cursor()

def show_all(label):
    print(f"\n========== {label} ==========")
    for table in ["Client", "Employee", "Requirement",
                  "Equipment", "Req_Equip", "Req_Emp"]:
        print(f"\nTable: {table}")
        try:
            df = pd.read_sql_query(f"SELECT * FROM {table};", conn)
            print(df if not df.empty else "(empty)")
        except Exception:
            print("(table does not exist)")

# ---------------------------------------------
# Drop existing tables (if re-running)
# ---------------------------------------------
cur.executescript("""
DROP TABLE IF EXISTS Req_Emp;
DROP TABLE IF EXISTS Req_Equip;
DROP TABLE IF EXISTS Requirement;
DROP TABLE IF EXISTS Equipment;
DROP TABLE IF EXISTS Employee;
DROP TABLE IF EXISTS Client;
""")
conn.commit()
show_all("After dropping all tables")

# ---------------------------------------------
# Create schema
# ---------------------------------------------
cur.executescript("""
CREATE TABLE Client(
  ClientNo      INTEGER PRIMARY KEY,
  FirstName     TEXT NOT NULL,
  LastName      TEXT NOT NULL,
  Address       TEXT NOT NULL,
  Phone         TEXT NOT NULL UNIQUE
);

CREATE TABLE Employee(
  StaffNo       INTEGER PRIMARY KEY,
  FirstName     TEXT NOT NULL,
  LastName      TEXT NOT NULL,
  Address       TEXT NOT NULL,
  Salary        REAL  NOT NULL CHECK (Salary > 0),
  Phone         TEXT NOT NULL UNIQUE
);

CREATE TABLE Requirement(
  RequirementID INTEGER PRIMARY KEY,
  ClientNo      INTEGER NOT NULL,
  StartDate     TEXT NOT NULL,        -- ISO date 'YYYY-MM-DD'
  StartTime     TEXT NOT NULL,        -- 'HH:MM'
  Duration      INTEGER NOT NULL CHECK (Duration > 0),  -- minutes
  Comments      TEXT,
  FOREIGN KEY (ClientNo) REFERENCES Client(ClientNo)
);

CREATE TABLE Equipment(
  EquipmentID   INTEGER PRIMARY KEY,
  Description   TEXT NOT NULL,
  Usage         TEXT,
  Cost          REAL NOT NULL CHECK (Cost >= 0)
);

CREATE TABLE Req_Equip(
  RequirementID  INTEGER NOT NULL,
  EquipmentID    INTEGER NOT NULL,
  OccasionDate   TEXT    NOT NULL,
  QuantityNeeded INTEGER NOT NULL CHECK (QuantityNeeded > 0),
  PRIMARY KEY (RequirementID, EquipmentID, OccasionDate),
  FOREIGN KEY (RequirementID) REFERENCES Requirement(RequirementID),
  FOREIGN KEY (EquipmentID)   REFERENCES Equipment(EquipmentID)
);

CREATE TABLE Req_Emp(
  RequirementID INTEGER NOT NULL,
  StaffNo       INTEGER NOT NULL,
  PRIMARY KEY (RequirementID, StaffNo),
  FOREIGN KEY (RequirementID) REFERENCES Requirement(RequirementID),
  FOREIGN KEY (StaffNo)       REFERENCES Employee(StaffNo)
);
""")
conn.commit()
show_all("After creating schema")

# ---------------------------------------------
# Insert sample data into each table
# ---------------------------------------------
cur.executescript("""
INSERT INTO Client VALUES
 (1,'Alice','Brown','123 Main St','3051110001'),
 (2,'Bob','Cruz','200 Oak Ave','3051110002'),
 (3,'Carla','Diaz','55 Pine Rd','3051110003'),
 (4,'Daniel','Evans','77 Cedar Ln','3051110004'),
 (5,'Ella','Ford','90 Palm Dr','3051110005');
""")
conn.commit()
show_all("After inserting into Client")

cur.executescript("""
INSERT INTO Employee VALUES
 (10,'Maria','Lopez','12 Staff Way',18.5,'7862001001'),
 (11,'John','Nguyen','34 Staff Way',20.0,'7862001002'),
 (12,'Sara','Kim','56 Staff Way',19.0,'7862001003'),
 (13,'Liam','Patel','78 Staff Way',22.0,'7862001004'),
 (14,'Noah','Rossi','90 Staff Way',21.0,'7862001005');
""")
conn.commit()
show_all("After inserting into Employee")

cur.executescript("""
INSERT INTO Requirement VALUES
 (100,1,'2025-12-01','07:00',120,'Weekday morning clean'),
 (101,1,'2025-12-01','17:00',120,'Weekday evening clean'),
 (102,2,'2025-12-03','10:00',180,'Wednesday deep clean'),
 (103,3,'2025-12-05','09:00',90,'Office clean'),
 (104,4,'2025-12-07','08:00',60,'Quick visit');
""")
conn.commit()
show_all("After inserting into Requirement")

cur.executescript("""
INSERT INTO Equipment VALUES
 (1000,'Industrial floor cleaner','Floors',50.0),
 (1001,'Vacuum','Carpets',15.0),
 (1002,'Steam cleaner','Bathrooms',25.0),
 (1003,'Glass cleaner kit','Windows',10.0),
 (1004,'Disinfection sprayer','Surfaces',30.0);
""")
conn.commit()
show_all("After inserting into Equipment")

cur.executescript("""
INSERT INTO Req_Equip VALUES
 (100,1000,'2025-12-01',2),
 (100,1001,'2025-12-01',1),
 (101,1000,'2025-12-01',1),
 (102,1002,'2025-12-03',2),
 (103,1004,'2025-12-05',1);
""")
conn.commit()
show_all("After inserting into Req_Equip")

cur.executescript("""
INSERT INTO Req_Emp VALUES
 (100,10),
 (100,11),
 (101,11),
 (102,12),
 (103,13);
""")
conn.commit()
show_all("After inserting into Req_Emp")

# ---------------------------------------------
# Step c – 5 transactions as embedded SQL
# ---------------------------------------------

# 1) Add a new client and their cleaning requirement
cur.execute("""
    INSERT INTO Client (ClientNo, FirstName, LastName, Address, Phone)
    VALUES (?, ?, ?, ?, ?);
""", (6, "Grace", "Hill", "500 Sunset Blvd", "3051110006"))

cur.execute("""
    INSERT INTO Requirement
      (RequirementID, ClientNo, StartDate, StartTime, Duration, Comments)
    VALUES (?, ?, ?, ?, ?, ?);
""", (105, 6, "2025-12-10", "18:00", 120, "Evening clean for Grace"))

conn.commit()
print("\n--- Transaction 1: New client and requirement ---")
df = pd.read_sql_query("""
    SELECT c.ClientNo, c.FirstName, c.LastName,
           r.RequirementID, r.StartDate, r.StartTime
    FROM Client c
    JOIN Requirement r ON c.ClientNo = r.ClientNo
    WHERE c.ClientNo = 6;
""", conn)
print(df)

# 2) Remove equipment for an existing requirement
cur.execute("""
    DELETE FROM Req_Equip
    WHERE RequirementID = ?
      AND EquipmentID   = ?
      AND OccasionDate  = ?;
""", (100, 1001, "2025-12-01"))
conn.commit()

print("\n--- Transaction 2: Req_Equip after removing one equipment from requirement 100 ---")
df = pd.read_sql_query("SELECT * FROM Req_Equip WHERE RequirementID = 100;", conn)
print(df)

# 3) Assign one or more employees to a specific requirement
assignments = [
    (104, 13),
    (104, 14)
]
cur.executemany("""
    INSERT INTO Req_Emp (RequirementID, StaffNo)
    VALUES (?, ?);
""", assignments)
conn.commit()

print("\n--- Transaction 3: Req_Emp for requirement 104 ---")
df = pd.read_sql_query("""
    SELECT re.RequirementID, e.StaffNo, e.FirstName, e.LastName
    FROM Req_Emp re
    JOIN Employee e ON re.StaffNo = e.StaffNo
    WHERE re.RequirementID = 104;
""", conn)
print(df)

# 4) Retrieve schedule for a client, including equipment and staff
client_id = 1
sql_schedule = """
SELECT
    c.ClientNo,
    c.FirstName || ' ' || c.LastName AS ClientName,
    r.RequirementID,
    r.StartDate,
    r.StartTime,
    r.Duration,
    e.Description AS Equipment,
    re.OccasionDate,
    emp.FirstName || ' ' || emp.LastName AS EmployeeName
FROM Client c
JOIN Requirement r
  ON c.ClientNo = r.ClientNo
LEFT JOIN Req_Equip re
  ON r.RequirementID = re.RequirementID
LEFT JOIN Equipment e
  ON re.EquipmentID = e.EquipmentID
LEFT JOIN Req_Emp remp
  ON r.RequirementID = remp.RequirementID
LEFT JOIN Employee emp
  ON remp.StaffNo = emp.StaffNo
WHERE c.ClientNo = ?
ORDER BY r.RequirementID, re.OccasionDate, EmployeeName;
"""
print("\n--- Transaction 4: Full schedule (requirements, equipment, staff) for client 1 ---")
df = pd.read_sql_query(sql_schedule, conn, params=(client_id,))
print(df)

# 5) Change time, duration, comments for an existing requirement
cur.execute("""
    UPDATE Requirement
    SET StartTime = ?,
        Duration  = ?,
        Comments  = ?
    WHERE RequirementID = ?;
""", ("11:00", 150, "Updated Wednesday clean window", 102))
conn.commit()

print("\n--- Transaction 5: Requirement 102 after update ---")
df = pd.read_sql_query("""
    SELECT RequirementID, StartDate, StartTime, Duration, Comments
    FROM Requirement
    WHERE RequirementID = 102;
""", conn)
print(df)

# Final snapshot of all tables
show_all("Final contents after all transactions")

conn.close()
