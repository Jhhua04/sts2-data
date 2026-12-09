import json
import os
from config import PLAYER_ID, SAVE_FILE_PATH
import get_json

save_file_path = SAVE_FILE_PATH
test_file_path = os.path.join(SAVE_FILE_PATH, '1783906905.run') if SAVE_FILE_PATH else ''

encounter_dict = {}
monster_dict = {}
encounter_to_monster = {}
encounter_category = {}   # enc_id -> "boss" | "elite" | "normal" | "weak"
monster_category = {}     # mon_id -> "boss" | "elite" | "normal" | "weak"
encounter_killed = {}

encounter_dict_mp = {}
monster_dict_mp = {}
encounter_killed_mp = {}


_monster_json = get_json.get_json("monsters.json", "monsters", ["id", "name", "type", "image_url"])
_MONSTER_BY_ID = {r["id"]: r for r in _monster_json}
_COMPANION_MONSTERS = {"OSTY", "BYRDINE_MONSTER", "WUPPY", "BYRDPIP", "PAELS_LEGION"}
_CATEGORY_PRIORITY = {"weak": 0, "normal": 1, "elite": 2, "boss": 3}

def get_averages(dict):
    for key in dict:
        avg = sum(dict[key]) / len(dict[key])
        print(f"{key}: {round(avg)}") 

def _parse_player_id(player_id):
    try:
        return int(player_id)
    except (TypeError, ValueError):
        return None


def process_encounter(
    point,
    enc_dict,
    mon_dict,
    is_multiplayer,
    category="normal",
    player_id=PLAYER_ID,
    enc_to_mon=None,
    enc_cat=None,
    mon_cat=None,
):
    if enc_to_mon is None:
        enc_to_mon = encounter_to_monster
    if enc_cat is None:
        enc_cat = encounter_category
    if mon_cat is None:
        mon_cat = monster_category

    rooms = point.get('rooms', [{}])
    if not rooms:
        return
    encounter_type = rooms[0].get('model_id')
    monsters = rooms[0].get("monster_ids") or []
    if not encounter_type or not monsters:
        return

    monsters = ["MONSTER.DOORMAKER" if i == 0 and m == "MONSTER.DOOR" else m for i, m in enumerate(monsters)]

    if is_multiplayer:
        target_pid = _parse_player_id(player_id)
        if target_pid is None:
            return
        my_stats = next(
            (p for p in point.get('player_stats', []) if p.get('player_id') == target_pid),
            None,
        )
        if my_stats is None:
            return
        damage_taken = my_stats.get("damage_taken")
        potions_used = len(my_stats.get("potion_used") or [])
    else:
        player_stats = point.get('player_stats') or [{}]
        damage_taken = player_stats[0].get("damage_taken")
        potions_used = len(player_stats[0].get("potion_used") or [])

    if damage_taken is None:
        return

    turns_taken = rooms[0].get("turns_taken")
    fight_entry = {
        "dmg": damage_taken,
        "turns": turns_taken,
        "potions": potions_used,
    }

    encounter_type = encounter_type.split('.')[-1]
    if category == "normal" and encounter_type.upper().endswith("_WEAK"):
        category = "weak"
    if encounter_type not in enc_to_mon:
        enc_to_mon[encounter_type] = [
            m.split('.')[-1] for m in monsters if m.split('.')[-1] not in _COMPANION_MONSTERS
        ]
    enc_dict.setdefault(encounter_type, []).append(fight_entry)
    enc_cat[encounter_type] = category

    dupe = set()
    for monster in monsters:
        monster = monster.split('.')[-1]
        if monster in _COMPANION_MONSTERS or monster in dupe:
            continue
        mon_dict.setdefault(monster, []).append(fight_entry)
        dupe.add(monster)
        prev_cat = mon_cat.get(monster)
        if prev_cat is None or _CATEGORY_PRIORITY.get(category, 0) > _CATEGORY_PRIORITY.get(prev_cat, 0):
            mon_cat[monster] = category


def process_unknown_encounter(
    point,
    enc_dict,
    mon_dict,
    is_multiplayer: bool,
    player_id=PLAYER_ID,
    enc_to_mon=None,
    enc_cat=None,
    mon_cat=None,
):
    rooms = point.get('rooms', [{}])
    if rooms and rooms[0].get('room_type') == "monster":
        process_encounter(
            point,
            enc_dict,
            mon_dict,
            is_multiplayer,
            category="normal",
            player_id=player_id,
            enc_to_mon=enc_to_mon,
            enc_cat=enc_cat,
            mon_cat=mon_cat,
        )


def process_run_data(
    data: dict,
    enc_dict: dict,
    mon_dict: dict,
    killed_dict: dict,
    enc_to_mon: dict,
    enc_cat: dict,
    mon_cat: dict,
    is_multiplayer: bool,
    player_id=PLAYER_ID,
):
    map_data = data.get('map_point_history', [])
    if not map_data or not map_data[0]:
        return

    if data.get('was_abandoned') == True:
        return

    run_is_multiplayer = len(map_data[0][0].get('player_stats', [])) > 1
    if run_is_multiplayer != is_multiplayer:
        return

    if is_multiplayer:
        target_pid = _parse_player_id(player_id)
        if target_pid is None:
            return
        if not any(p.get('id') == target_pid for p in data.get('players', [])):
            return

    killed_by = data.get('killed_by_encounter', "")
    if killed_by and killed_by != "NONE.NONE":
        killed_key = killed_by.split('.')[-1]
        killed_dict[killed_key] = killed_dict.get(killed_key, 0) + 1

    for act in map_data:
        for point in act:
            point_type = point.get("map_point_type")
            if point_type in ("monster", "elite", "boss"):
                cat = "normal" if point_type == "monster" else point_type
                process_encounter(
                    point,
                    enc_dict,
                    mon_dict,
                    is_multiplayer,
                    category=cat,
                    player_id=player_id,
                    enc_to_mon=enc_to_mon,
                    enc_cat=enc_cat,
                    mon_cat=mon_cat,
                )
            elif point_type == "unknown":
                process_unknown_encounter(
                    point,
                    enc_dict,
                    mon_dict,
                    is_multiplayer,
                    player_id=player_id,
                    enc_to_mon=enc_to_mon,
                    enc_cat=enc_cat,
                    mon_cat=mon_cat,
                )


def read_file(file_path, enc_dict, mon_dict, is_multiplayer: bool, player_id=PLAYER_ID):
    try:
        with open(file_path, 'r', encoding='utf-8') as file:
            data = json.load(file)

        killed_dict = encounter_killed_mp if is_multiplayer else encounter_killed
        process_run_data(
            data,
            enc_dict,
            mon_dict,
            killed_dict,
            encounter_to_monster,
            encounter_category,
            monster_category,
            is_multiplayer,
            player_id,
        )
    except (FileNotFoundError, json.JSONDecodeError, Exception) as e:
        print(f"Error processing {os.path.basename(file_path)}: {e} on line {e.__traceback__.tb_lineno} in {os.path.basename(__file__)}")

def read_file_single_player(file_path):
    read_file(file_path, encounter_dict, monster_dict, is_multiplayer=False)

def read_file_multiplayer(file_path, player_id):
    is_multiplayer = True
    read_file(file_path, encounter_dict_mp, monster_dict_mp,is_multiplayer, player_id)

def read_all_files_in_folder(folder_path, player_id):
    if not os.path.exists(folder_path):
        print(f"Folder not found: {folder_path}")
        return
    for file_name in os.listdir(folder_path):
        if file_name.endswith('.run'):
            file_path = os.path.join(folder_path, file_name)
            read_file_single_player(file_path)
            read_file_multiplayer(file_path, player_id)

if __name__ == "__main__":
    print("HI")