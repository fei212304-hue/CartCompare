# Windows 本地启动（PowerShell）

请使用 Python 3.13。

```powershell
cd cartcompare-backend
py -3.13 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python manage.py migrate
python manage.py runserver
```

打开 `http://127.0.0.1:8000/api/` 即可访问 API 路径（根路径没有单独首页，具体调用见 `API_EXAMPLES.md`）。

运行纯业务测试：

```powershell
python -m unittest tests.test_link_parser tests.test_price_engine -v
```

运行 Django 测试（依赖安装完成后）：

```powershell
python manage.py check
python manage.py test
```

若 PowerShell 禁止激活虚拟环境，可在当前用户范围内按学校或设备安全策略调整执行策略；也可以直接使用 `.venv\Scripts\python.exe -m pip ...` 和 `.venv\Scripts\python.exe manage.py ...`，无需激活环境。
