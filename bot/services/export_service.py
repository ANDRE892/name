import csv
import io
import os
import json
from datetime import datetime
from openpyxl import Workbook
from services.redis import redis_client

class ExportService:
    @staticmethod
    async def get_bot_names_map():
        """Returns a dict mapping token to First Name (username)"""
        bots_metadata = await redis_client.hgetall("bots_metadata")
        mapping = {}
        for token, metadata_json in bots_metadata.items():
            try:
                m = json.loads(metadata_json)
                name = m.get('first_name', 'Unknown')
                username = m.get('username', '')
                mapping[token] = f"{name} (@{username})" if username else name
            except:
                mapping[token] = token[:10]
        return mapping

    @staticmethod
    async def generate_export(users, fmt="CSV", bot_token=None):
        """
        users: list of Record objects from asyncpg
        fmt: CSV or Excel
        bot_token: Optional specific token filter
        """
        bot_map = await ExportService.get_bot_names_map()
        
        headers = ["User ID", "Username", "First Name", "Last Name", "Language", "Premium", "First Seen", "Last Active"]
        if not bot_token:
            headers.append("Active in Bots")

        data_rows = []
        for u in users:
            row = [
                u['user_id'],
                u['username'] or "",
                u['first_name'] or "",
                u['last_name'] or "",
                u['language_code'] or "",
                "Yes" if u['is_premium'] else "No",
                u['first_seen'].strftime("%Y-%m-%d %H:%M:%S") if u['first_seen'] else "",
                u['last_active'].strftime("%Y-%m-%d %H:%M:%S") if u['last_active'] else ""
            ]
            
            if not bot_token:
                # Resolve bot names from tokens
                tokens = u.get('joined_bots', [])
                if tokens:
                    names = [bot_map.get(t, t[:10]) for t in tokens if t]
                    row.append(", ".join(names))
                else:
                    row.append("")
            
            data_rows.append(row)

        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"export_users_{timestamp}.{fmt.lower() if fmt == 'CSV' else 'xlsx'}"
        filepath = os.path.abspath(filename)

        if fmt == "CSV":
            with open(filepath, 'w', newline='', encoding='utf-8-sig') as f:
                writer = csv.writer(f)
                writer.writerow(headers)
                writer.writerows(data_rows)
        else:
            wb = Workbook()
            ws = wb.active
            ws.title = "Users"
            ws.append(headers)
            for row in data_rows:
                ws.append(row)
            wb.save(filepath)

        return filepath
