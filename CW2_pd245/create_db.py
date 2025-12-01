import sqlite3

conn = sqlite3.connect('slpp.db')
cursor = conn.cursor()

cursor.execute('''
    CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        email TEXT UNIQUE NOT NULL,
        full_name TEXT NOT NULL,
        date_of_birth TEXT NOT NULL,
        password TEXT NOT NULL,
        bio_id TEXT UNIQUE NOT NULL
    )
''')

cursor.execute('''
    CREATE TABLE IF NOT EXISTS petitions (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        title TEXT NOT NULL,
        content TEXT NOT NULL,
        status TEXT DEFAULT 'open',
        created_by INTEGER NOT NULL,
        threshold INTEGER DEFAULT 100,  -- New column to store the threshold value
        FOREIGN KEY (created_by) REFERENCES users (id)
    )
''')

try:
    cursor.execute("SELECT threshold FROM petitions LIMIT 1;")
except sqlite3.OperationalError:
    cursor.execute('''
        ALTER TABLE petitions ADD COLUMN threshold INTEGER DEFAULT 100;
    ''')

cursor.execute('''
    CREATE TABLE IF NOT EXISTS admin_responses (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        petition_id INTEGER NOT NULL,
        response TEXT NOT NULL,
        responded_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (petition_id) REFERENCES petitions (id)
    )
''')

cursor.execute('''
    CREATE TABLE IF NOT EXISTS signatures (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        petition_id INTEGER NOT NULL,
        user_id INTEGER NOT NULL,
        UNIQUE (petition_id, user_id),
        FOREIGN KEY (petition_id) REFERENCES petitions (id),
        FOREIGN KEY (user_id) REFERENCES users (id)
    )
''')

cursor.execute('''
    CREATE TABLE IF NOT EXISTS valid_bio_ids (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        bio_id TEXT UNIQUE NOT NULL
    )
''')

cursor.execute('''
    CREATE TABLE IF NOT EXISTS settings (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        setting_name TEXT UNIQUE NOT NULL,
        setting_value TEXT NOT NULL
    )
''')

initial_settings = [
    ('max_petitions_per_user', '10'),
    ('bio_id_validation_enabled', 'true'),
    ('default_petition_status', 'open')
]

for setting_name, setting_value in initial_settings:
    cursor.execute('''
        INSERT OR IGNORE INTO settings (setting_name, setting_value) VALUES (?, ?)
    ''', (setting_name, setting_value))

bio_ids_to_add = [
    'K1YL8VA2HG', '7DMPYAZAP2', 'D05HPPQNJ4', '2WYIM3QCK9', 'DHKFIYHMAZ', 
    'LZK7P0X0LQ', 'H5C98XCENC', '6X6I6TSUFG', 'QTLCWUS8NB', 'Y4FC3F9ZGS', 
    'V30EPKZQI2', 'O3WJFGR5WE', 'SEIQTS1H16', 'X16V7LFHR2', 'TLFDFY7RDG', 
    'PGPVG5RF42', 'FPALKDEL5T', '2BIB99Z54V', 'ABQYUQCQS2', '9JSXWO4LGH', 
    'QJXQOUPTH9', 'GOYWJVDA8A', '6EBQ28A62V', '30MY51J1CJ', 'FH6260T08H', 
    'JHDCXB62SA', 'O0V55ENOT0', 'F3ATSRR5DQ', '1K3JTWHA05', 'FINNMWJY0G', 
    'CET8NUAE09', 'VQKBGSE3EA', 'E7D6YUPQ6J', 'BPX8O0YB5L', 'AT66BX2FXM', 
    '1PUQV970LA', 'CCU1D7QXDT', 'TTK74SYYAN', '4HTOAI9YKO', 'PD6XPNB80J', 
    'BZW5WWDMUY', '340B1EOCMG', 'CG1I9SABLL', '49YFTUA96K', 'V2JX0IC633', 
    'C7IFP4VWIL', 'RYU8VSS4N5', 'S22A588D75', '88V3GKIVSF', '8OLYIE2FRC'
]

for bio_id in bio_ids_to_add:
    cursor.execute('''
        INSERT OR IGNORE INTO valid_bio_ids (bio_id) VALUES (?)
    ''', (bio_id,))

conn.commit()
conn.close()

print("Database and tables created successfully, and initial data added!")
