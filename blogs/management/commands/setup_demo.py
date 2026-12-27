"""Populate only a fresh database. Never reset passwords or existing posts."""
import json
from datetime import datetime
from pathlib import Path
from secrets import token_urlsafe

from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from blogs.models import BlogPost


class Command(BaseCommand):
    help = "为全新的本地数据库创建演示账号和文章"

    def add_arguments(self, parser):
        parser.add_argument("--accounts-only", action="store_true", help="不导入示例文章")

    @transaction.atomic
    def handle(self, *args, **options):
        if not settings.DEMO:
            raise CommandError('请用 start.py 创建独立的演示数据库。')
        User = get_user_model()
        if User.objects.exists() or BlogPost.objects.exists():
            self.stdout.write("沿用已有账号和文章。")
            return
        accounts = {}
        records = []
        for name, display in [("admin", "Flow"), ("flow", "Flow"), ("kai", "Kai")]:
            password = token_urlsafe(10)
            create = User.objects.create_superuser if name == "admin" else User.objects.create_user
            accounts[name] = create(username=name, password=password, first_name=display)
            records.append(f"{name}  {password}")
        if not options["accounts_only"]:
            source = Path(settings.BASE_DIR) / "blogs" / "samples.json"
            for row in json.loads(source.read_text(encoding="utf-8")):
                row["owner"] = accounts[row["owner"]]
                published = datetime.fromisoformat(row.pop("date_added"))
                post = BlogPost(**row)
                post.full_clean()
                post.save()
                BlogPost.objects.filter(pk=post.pk).update(date_added=published)
        path = settings.BASE_DIR / ".local" / "accounts.txt"
        path.write_text("\n".join(records) + "\n", encoding="utf-8")
        path.chmod(0o600)
        self.stdout.write("本地账号已生成。请妥善保管 .local/accounts.txt。")
