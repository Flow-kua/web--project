# 浮光手记

Django 项目名为 Blog，应用名为 blogs。使用 SQLite，首页向所有人开放。压缩包内没有预设密码。

## 获取代码

```bash
git clone https://github.com/Flow-kua/web--project.git
cd web--project
```

## 快速启动

推荐 Python 3.12（最低 3.11）。在项目根目录打开终端，确认能看到 manage.py。

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python3 start.py
```

Windows 用户可用 `.venv\Scripts\activate` 激活虚拟环境。在 GitHub 源码版本中，依赖通过 pip 安装；如果使用带 offline 目录的完整离线压缩包，可直接运行 `python3 start.py`。

启动后浏览器会打开 http://127.0.0.1:8000/ 。若端口被占用，可以运行 `python3 start.py --port 8100` 。按 Ctrl+C 停止服务。

- 首次运行会创建本地演示库和六篇首批文章（两篇技术活动与四篇旅行手记）。再次启动保留数据。
- 终端显示三个随机生成的本地账号密码，保存在 .local/accounts.txt。flow 是六篇首批文章的作者，kai 用于检查跨作者权限，admin 可进入后台。文件只记录初始密码。
- 如果想用空白演示库，第一次启动时运行 `python3 start.py --accounts-only`。
- 近期文章支持点击箭头、键盘左右键、横向轻扫。按 / 搜索标题或作者，归档页可按学习、旅行、随记筛选。「虫洞」随机打开一篇文章。窄屏时菜单在右上角。
- 演示数据位于 .local/demo.sqlite3。下方常规启动方式使用独立的 db.sqlite3，初始为空。首批文章保存在 blogs/samples.json，导入时沿用原记录日期。需要保留演示数据时，请备份 .local 目录，切勿上传。

## 常规 Django 启动方式

在上述虚拟环境安装依赖后，也可以手动运行：

```bash
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver
```

第一次创建管理员时，用户名和密码自己设定。输入密码时终端不会显示字符。

- 首页为 http://127.0.0.1:8000/
- 管理后台为 http://127.0.0.1:8000/admin/
- 按 Ctrl+C 停止。下次进入同一目录，激活虚拟环境后执行 `python manage.py runserver` 即可。

## 先看哪些文件

| 想了解的内容 | 文件 |
| --- | --- |
| 修改昵称、简介和文章列表 | blogs/templates/blogs/home.html |
| 导航和关于 | blogs/templates/blogs/base.html |
| 星空背景与页面排版 | blogs/static/blogs/style.css 和 sky.webp |
| 搜索与文章切换 | blogs/static/blogs/blog.js |
| 网址对应哪个函数 | blogs/urls.py |
| 首页、阅读、新增和编辑的逻辑 | blogs/views.py |
| 数据库里的文章结构 | blogs/models.py |
| 表单允许填写的字段（标题、分类、正文） | blogs/forms.py |

可以先顺着首页读一遍。浏览器访问 / 时，Django 在 blogs/urls.py 找到 home 函数。它在 blogs/views.py 里查询文章，再交给 home.html 生成网页。

## 按课程要求演示

1. 用管理员登录后台，在「博客 → 文章」里添加两篇短文。再在「用户」里创建两个普通账号 A 和 B，不需要授予工作人员权限。
2. 退出登录。确认能在首页看到日期、点击标题阅读全文。访问 /posts/new/ 会要求登录。
3. 用 A 登录，点击「写文章」并发布。打开「编辑文章」，复制编辑页地址，改标题并保存。刷新后应保留新标题，文章总数不变。
4. 切换为 B，访问刚复制的地址。应显示「没有编辑权限」，原文章保持不变。

未登录的访客可点击右上角「注册」，填写用户名、密码、确认密码。注册信息会保存到 SQLite 的 Django 用户表，密码由 Django 哈希存储。注册成功后使用同一账号登录即可以发文，用户名会显示为作者名。管理员仍可在 Django 后台的「用户」中创建、管理、停用账号。

这个本地教学版本默认允许自助注册。若以后希望仅由管理员分配账号，可以用 `FLOW_ALLOW_REGISTRATION=0 python3 start.py` 启动，注册入口会隐藏，直接访问注册地址也会被拒绝。已有账号仍可正常登录。

运行 `python manage.py test` 可自动检查上述核心权限。测试使用临时数据库，不会在博客里添加示例文章。测试还会经由真实的后台新增用户表单创建两个普通账号，再用各自的用户名和密码登录，并验证带有效 CSRF 令牌的跨账号修改请求返回 HTTP 403。

开发服务器仅用于本地学习。db.sqlite3 是本地数据库，.django-key 是本地密钥，请勿提交到 GitHub。

GitHub 仓库不包含离线依赖包和本地运行数据；请勿提交 .local。
