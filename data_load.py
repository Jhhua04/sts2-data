import json
import os
import time
import streamlit as st
import parse_card_info
import parse_enemy_info
import parse_run_history


def detect_player_ids(folder_path: str) -> set:
    all_player_ids = set()
    if not os.path.exists(folder_path):
        print(f"Folder not found: {folder_path}")
        return all_player_ids

    for file_name in os.listdir(folder_path):
        if not file_name.endswith(".run"):
            continue
        file_path = os.path.join(folder_path, file_name)
        try:
            with open(file_path, "r", encoding="utf-8") as file:
                data = json.load(file)
            for p in data.get("players", [{}]):
                pid = p.get("id")
                if pid is not None:
                    all_player_ids.add(pid)
        except Exception as e:
            print(
                f"Error processing {os.path.basename(file_path)}: {e} "
                f"on line {e.__traceback__.tb_lineno} in {os.path.basename(__file__)}"
            )
    return all_player_ids


@st.cache_data
def detect_player_ids_from_bytes(uploaded_payload: tuple[tuple[str, bytes], ...]) -> set:
    all_player_ids = set()
    for file_name, raw_bytes in uploaded_payload:
        if not file_name.endswith(".run"):
            continue
        try:
            data = json.loads(raw_bytes.decode("utf-8"))
            for p in data.get("players", [{}]):
                pid = p.get("id")
                if pid is not None:
                    all_player_ids.add(pid)
        except Exception as e:
            print(
                f"Error processing {file_name}: {e} "
                f"on line {e.__traceback__.tb_lineno} in {os.path.basename(__file__)}"
            )
    return all_player_ids


def _parse_run_entries(run_entries, player_id, asc10_only: bool = False):
    """Parse an iterable of (run_id, fallback_ts, data_dict) in a single stateless pass."""
    cards = {}
    mp_cards = {}
    relics = {}
    mp_relics = {}
    total_solo_runs = 0
    total_mp_runs = 0

    encounter_dict = {}
    monster_dict = {}
    encounter_to_monster = {}
    encounter_dict_mp = {}
    monster_dict_mp = {}
    encounter_killed_mp = {}
    encounter_category = {}
    monster_category = {}
    encounter_killed = {}

    solo_runs = []
    mp_runs = []

    for run_id, fallback_ts, data in run_entries:
        try:
            if asc10_only and data.get("ascension", 0) != 10:
                continue
            if parse_card_info.process_run_data(data, cards, relics, is_multiplayer=False, player_id=player_id):
                total_solo_runs += 1
            if parse_card_info.process_run_data(data, mp_cards, mp_relics, is_multiplayer=True, player_id=player_id):
                total_mp_runs += 1

            parse_enemy_info.process_run_data(
                data,
                encounter_dict,
                monster_dict,
                encounter_killed,
                encounter_to_monster,
                encounter_category,
                monster_category,
                is_multiplayer=False,
                player_id=player_id,
            )
            parse_enemy_info.process_run_data(
                data,
                encounter_dict_mp,
                monster_dict_mp,
                encounter_killed_mp,
                encounter_to_monster,
                encounter_category,
                monster_category,
                is_multiplayer=True,
                player_id=player_id,
            )

            parse_run_history.process_run_data(
                data, run_id, fallback_ts, solo_runs, mp_runs, player_id=player_id
            )
        except Exception as e:
            print(
                f"Error processing {run_id}.run: {e} "
                f"on line {e.__traceback__.tb_lineno} in {os.path.basename(__file__)}"
            )

    solo_runs.sort(key=lambda r: r["timestamp"], reverse=True)
    mp_runs.sort(key=lambda r: r["timestamp"], reverse=True)

    return (
        cards,
        mp_cards,
        relics,
        mp_relics,
        total_solo_runs,
        total_mp_runs,
        encounter_dict,
        monster_dict,
        encounter_to_monster,
        encounter_dict_mp,
        monster_dict_mp,
        encounter_killed_mp,
        encounter_category,
        monster_category,
        encounter_killed,
        solo_runs,
        mp_runs,
    )


def _iter_folder_runs(folder_path: str):
    if not os.path.exists(folder_path):
        print(f"Folder not found: {folder_path}")
        return
    for file_name in os.listdir(folder_path):
        if not file_name.endswith(".run"):
            continue
        file_path = os.path.join(folder_path, file_name)
        try:
            with open(file_path, "r", encoding="utf-8") as f:
                data = json.load(f)
            run_id = os.path.splitext(file_name)[0]
            fallback_ts = int(os.path.getmtime(file_path))
            yield run_id, fallback_ts, data
        except Exception as e:
            print(f"Error reading {file_name}: {e}")


def _iter_uploaded_runs(uploaded_payload: tuple[tuple[str, bytes], ...]):
    now_ts = int(time.time())
    for file_name, raw_bytes in uploaded_payload:
        if not file_name.endswith(".run"):
            continue
        try:
            data = json.loads(raw_bytes.decode("utf-8"))
            run_id = os.path.splitext(os.path.basename(file_name))[0]
            yield run_id, now_ts, data
        except Exception as e:
            print(f"Error reading {file_name}: {e}")


CACHE_VERSION = 4


@st.cache_data
def load_all_run_data(
    folder_path: str,
    player_id,
    asc10_only: bool = False,
    cache_version: int = CACHE_VERSION,
):
    return _parse_run_entries(_iter_folder_runs(folder_path), player_id, asc10_only=asc10_only)


@st.cache_data
def load_uploaded_run_data(
    uploaded_payload: tuple[tuple[str, bytes], ...],
    player_id,
    asc10_only: bool = False,
    cache_version: int = CACHE_VERSION,
):
    return _parse_run_entries(_iter_uploaded_runs(uploaded_payload), player_id, asc10_only=asc10_only)
