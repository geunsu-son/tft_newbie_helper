from __future__ import annotations

import datetime as dt
import json
import os
from pathlib import Path
from typing import Any

import httpx

from .db import init_db, transaction


CDRAGON_URL = "https://raw.communitydragon.org/latest/cdragon/tft/ko_kr.json"


def _units(payload: dict[str, Any]) -> list[dict[str, Any]]:
    units = list(payload.get("champions", []))
    for set_data in payload.get("setData", []):
        if isinstance(set_data, dict):
            units.extend(set_data.get("champions", []))
    return units


def load_units(path: str | None = None, client: httpx.Client | None = None) -> int:
    source = path or CDRAGON_URL
    fallback_path = Path(__file__).resolve().parents[1] / "data" / "cdragon_set19.json"
    local_path = Path(path) if path and not path.lower().startswith(("http://", "https://")) else None
    if local_path:
        payload = json.loads(local_path.read_text(encoding="utf-8"))
        using_local_fallback = local_path.resolve() == fallback_path.resolve()
    else:
        http = client or httpx.Client(timeout=30)
        response = http.get(source)
        response.raise_for_status()
        payload = response.json()
        using_local_fallback = False

    set_number = int(os.getenv("CURRENT_SET_NUMBER", "19"))
    current = next((s for s in payload.get("setData", [])
                    if s.get("mutator") == f"TFTSet{set_number}"), None)
    if current is None and local_path is None and set_number == 19:
        try:
            payload = json.loads(fallback_path.read_text(encoding="utf-8"))
        except FileNotFoundError as error:
            raise RuntimeError(f"CDragon\uC5D0\uC11C \uC138\uD2B8 {set_number}\uB97C \uCC3E\uC9C0 \uBABB\uD588\uC2B5\uB2C8\uB2E4.") from error
        current = next((s for s in payload.get("setData", [])
                        if s.get("mutator") == f"TFTSet{set_number}"), None)
        using_local_fallback = True
    if current is None:
        raise RuntimeError(f"CDragon\uC5D0\uC11C \uC138\uD2B8 {set_number}\uB97C \uCC3E\uC9C0 \uBABB\uD588\uC2B5\uB2C8\uB2E4.")

    count = 0
    now = dt.datetime.now(dt.UTC).isoformat()
    init_db()
    with transaction() as db:
        db.execute("DELETE FROM units")
        db.execute("DELETE FROM items")
        for item in current.get("champions", []):
            unit_id = item.get("apiName") or item.get("id")
            cost = item.get("cost", 0)
            if not unit_id or not (unit_id.startswith(("DA_", "TFT19_"))
                                   and ((1 <= cost <= 7) or (unit_id.startswith("TFT19_") and cost == 0))):
                continue
            name = item.get("name") or item.get("displayName") or unit_id
            db.execute(
                """INSERT INTO units(unit_id,name_ko,name_en,icon,set_number,updated_at,cost,traits_json)
                   VALUES(?,?,?,?,?,?,?,?)
                   ON CONFLICT(unit_id) DO UPDATE SET name_ko=excluded.name_ko,
                   name_en=excluded.name_en, icon=excluded.icon,
                   set_number=excluded.set_number, updated_at=excluded.updated_at,
                   cost=excluded.cost, traits_json=excluded.traits_json""",
                (unit_id, name, item.get("nameEn") or name, item.get("icon"), set_number, now,
                 cost, json.dumps(item.get("traits", []), ensure_ascii=False)),
            )
            count += 1

        items = payload.get("items", [])
        accepted_prefixes = ("DA_", "TFT_Item_", "TFT_")
        recipes = [item for item in items
                   if (item.get("apiName") or "").startswith(accepted_prefixes)
                   and len(item.get("composition") or []) == 2
                   and all(part.startswith(accepted_prefixes) for part in item["composition"])]
        component_ids = {part for item in recipes for part in item["composition"]}
        for item in items:
            item_id = item.get("apiName")
            if not item_id or (not using_local_fallback and item_id not in component_ids and item not in recipes):
                continue
            db.execute("INSERT OR REPLACE INTO items VALUES(?,?,?,?)",
                       (item_id, item.get("name") or item_id, item.get("icon"),
                        json.dumps(item.get("composition") or [])))
    return count
