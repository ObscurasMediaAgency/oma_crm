"""
Management-Command für automatische PostgreSQL-Datenbank-Backups.

Nutzung:
    python manage.py db_backup
    python manage.py db_backup --output /pfad/zum/backup/
    python manage.py db_backup --retention 14
"""

import os
import subprocess
from datetime import datetime, timedelta
from pathlib import Path

from django.conf import settings
from django.core.management.base import BaseCommand


class Command(BaseCommand):
    help = "Erstellt ein PostgreSQL-Backup und entfernt alte Backups."

    def add_arguments(self, parser):
        parser.add_argument(
            "--output",
            type=str,
            default=None,
            help="Verzeichnis für Backup-Dateien (Standard: BASE_DIR/backups)",
        )
        parser.add_argument(
            "--retention",
            type=int,
            default=7,
            help="Anzahl Tage, die Backups aufbewahrt werden (Standard: 7)",
        )

    def handle(self, *args, **options):
        backup_dir = Path(options["output"] or os.path.join(settings.BASE_DIR, "backups"))
        backup_dir.mkdir(parents=True, exist_ok=True)
        retention_days = options["retention"]

        db = settings.DATABASES["default"]
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"oma_crm_{timestamp}.sql.gz"
        filepath = backup_dir / filename

        env = os.environ.copy()
        env["PGPASSWORD"] = db["PASSWORD"]

        cmd = [
            "pg_dump",
            "-h", db.get("HOST", "localhost"),
            "-p", str(db.get("PORT", "5432")),
            "-U", db["USER"],
            "-d", db["NAME"],
            "--no-owner",
            "--no-privileges",
        ]

        self.stdout.write(f"Starte Backup: {filepath}")

        try:
            with open(filepath, "wb") as f:
                dump = subprocess.Popen(cmd, stdout=subprocess.PIPE, env=env)
                gzip = subprocess.Popen(
                    ["gzip"], stdin=dump.stdout, stdout=f
                )
                if dump.stdout:
                    dump.stdout.close()
                gzip.communicate()

                if dump.wait() != 0:
                    self.stderr.write(self.style.ERROR("pg_dump fehlgeschlagen!"))
                    return

            size_mb = filepath.stat().st_size / (1024 * 1024)
            self.stdout.write(
                self.style.SUCCESS(f"Backup erstellt: {filepath} ({size_mb:.1f} MB)")
            )
        except FileNotFoundError:
            self.stderr.write(
                self.style.ERROR("pg_dump nicht gefunden. Ist PostgreSQL-Client installiert?")
            )
            return

        # Alte Backups aufräumen
        cutoff = datetime.now() - timedelta(days=retention_days)
        removed = 0
        for old_file in backup_dir.glob("oma_crm_*.sql.gz"):
            if old_file.stat().st_mtime < cutoff.timestamp():
                old_file.unlink()
                removed += 1

        if removed:
            self.stdout.write(f"{removed} alte Backup(s) entfernt (>{retention_days} Tage).")
