import sqlite3

from pathlib import Path

con = sqlite3.connect(Path('instance') / 'app.db')
cur = con.execute("SELECT name FROM sqlite_master WHERE type='table'")
for row in cur:
    print(row[0])
