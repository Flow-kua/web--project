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

