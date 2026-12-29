import os

# Use PyMySQL as MySQLdb driver when DB_ENGINE=mysql (pure-Python, cross-platform)
if os.getenv('DB_ENGINE', 'sqlite').lower() == 'mysql':
    try:
        import pymysql

        pymysql.install_as_MySQLdb()
    except ImportError:
        pass
