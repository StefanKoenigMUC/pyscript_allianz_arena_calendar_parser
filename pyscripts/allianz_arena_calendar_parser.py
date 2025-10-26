import json
import pytz

import httpx
import logging
from typing import List, Dict, Any
from datetime import datetime
from dateutil.parser import isoparse

logger = logging.getLogger("allianz_arena")
logger.setLevel(logging.INFO)
if not logger.handlers:
    ch = logging.StreamHandler()
    formatter = logging.Formatter("[%(levelname)s] %(message)s")
    ch.setFormatter(formatter)
    logger.addHandler(ch)


ENTITY_ID = "sensor.next_allianz_arena_matches"

class MatchEvent:
    """Match event class"""
    def __init__(self, date: datetime, opponent: str, title: str):
        self.date = date
        self.opponent = opponent
        self.title = title

def load_data_from_source(source: str) -> Dict[str, Any]:
    data: Dict[str, Any] = {}
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                      "AppleWebKit/537.36 (KHTML, like Gecko) "
                      "Chrome/141.0.0.0 Safari/537.36",
        "Accept": "application/json,text/javascript,*/*;q=0.01",
        "Accept-Language": "de-DE,de;q=0.9,en-US;q=0.8,en;q=0.7",
        "Connection": "keep-alive",
        "Cache-Control": "max-age=0",
    }
    try:
        if source.startswith("http://") or source.startswith("https://"):
            with httpx.Client(http2=True, headers=headers, timeout=30) as client:
                response = client.get(source)
                response.raise_for_status()
                data = response.json()
            logger.info(f"Loaded JSON from URL: {source}")
        else:
            with open(source, "r", encoding="utf-8") as f:
                data: Dict[str, Any] = json.load(f)
            logger.info(f"Loaded JSON from file: {source}")

        if len(data) == 0:
            raise IOError(f"Could not find any data for source '{source}'")

        return data

    except Exception as e:
        logger.error(f"Error loading/parsing JSON: {e}")
        raise e


def parse_match_events(data: Dict[str, Any]) -> list[MatchEvent]:
    nodes: List[Dict[str, Any]] = data["result"]["data"]["allFcbMatch"]["nodes"]

    logger.info(f"{len(nodes)} events loaded.")

    if not nodes or len(nodes) == 0:
        raise Exception("Could not find any events!")

    matches: list[MatchEvent] = []

    for node in nodes:
        kickoff = node["kickoff"]["startDate"]
        kickoff_datetime: datetime = isoparse(kickoff)
        berlin_tz = pytz.timezone("Europe/Berlin")
        kickoff_berlin: datetime = kickoff_datetime.astimezone(berlin_tz)
        opponent: str = node["away"]["name"]
        title = f"Match day: {opponent}"
        match_event = MatchEvent(date = kickoff_berlin, opponent=opponent, title=title)
        matches.append(match_event)

    return matches

@time_trigger("startup", "cron(0 6 * * *)")
def update_next_matches():
    log.info(f"allianz_arena_calendar_parser: update_next_matches")

    url = "https://allianz-arena.com/allianzarena-assets/page-data/de/events/page-data.json"
    data = load_data_from_source(url)
    next_matches = parse_match_events(data)

    # Build state string oder JSON
    match_list = []
    for m in next_matches:
        if m.date:
            match_list.append({
                "date": m.date.isoformat(),
                "opponent": m.opponent,
                "title": m.title
            })

    # berlin_tz = pytz.timezone("Europe/Berlin")
    # now = datetime.now(berlin_tz)
    #
    # kickoff = now.replace(hour=19, minute=0, second=0, microsecond=0)
    #
    # match_list = [
    #     {
    #         "date": kickoff.isoformat(),
    #         "opponent": "FC Bayern",
    #         "title": "vs FC Bayern"
    #     }
    # ]

    # Set sensor state in Home Assistant
    state.set(ENTITY_ID, value=len(match_list), matches=match_list)
    log.info(f"Updated {len(match_list)} next matches for {ENTITY_ID}") # type: ignore

def main():
    # Local test file
    #full_data_source = load_data_from_source("test/sample_events.json")

    full_data_source = load_data_from_source("https://allianz-arena.com/allianzarena-assets/page-data/de/events/page-data.json")

    match_events = parse_match_events(full_data_source)

    for match in match_events:
        logger.info(f"{match.date}: {match.title}")


if __name__ == "__main__":
    main()