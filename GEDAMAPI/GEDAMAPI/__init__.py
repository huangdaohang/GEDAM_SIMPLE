# MySQL 驱动补丁：使用 PyMySQL 替代 mysqlclient
import pymysql

pymysql.install_as_MySQLdb()
