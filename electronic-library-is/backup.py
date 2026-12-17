import os
import shutil
from datetime import datetime


def backup_db(db_name="library.db", folder="backup"):
    if not os.path.exists(db_name):
        raise FileNotFoundError("Файл базы данных не найден")
    os.makedirs(folder, exist_ok=True)
    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    target = os.path.join(folder, f"library_{stamp}.db")
    shutil.copy2(db_name, target)
    return target
