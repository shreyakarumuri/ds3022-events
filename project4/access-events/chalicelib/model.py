"""Your key design: how one event becomes DynamoDB item(s), and the keys each route queries.

The three access patterns (BRIEF.md) must each be answered by a Query or a GetItem,
never a Scan:
  P1  every access to building B on UTC day D, oldest first
  P2  the latest N accesses of user U, newest first
  P3  one event by its event_id

Write your design here first (it becomes "Data model" in your README):
+---------+--------------+--------------------------------------+-------------------------------+---------------------------------------------+
| Pattern | Table        | Partition Key                        | Sort Key                      | Operation / Parameters                      |
+---------+--------------+--------------------------------------+-------------------------------+---------------------------------------------+
| P1      | Access table | BLDDG#<building_code>#<YYY-MM-DD>    | <access_time>#<event_id>      | Query (oldest first)                        |
+---------+--------------+--------------------------------------+-------------------------------+---------------------------------------------+
| P2      | Access table | USER#<user_identity>                 | <access_time>#<event_id>      | Query (ScanIndexForward=False, Limit=N)     |
+---------+--------------+--------------------------------------+-------------------------------+---------------------------------------------+
| P3      | Access table | EVENT#<event_id>                     | EVENT                         | GetItem                                     |
+---------+--------------+--------------------------------------+-------------------------------+---------------------------------------------+

"""
FIELDS = ["event_id", "building_code", "building_door_id", "user_identity", "access_time", "result"]


def items_for(event):
    """ A2: the item(s) to write for one valid, normalised event.
    Writing the same event again must produce exactly the same keys (idempotent)."""
    event_id = event["event_id"]
    building_code = event["building_code"]
    user_identity = event["user_identity"]
    access_time = event["access_time"]

    day = access_time[:10]
    sort_key = f"{access_time}#{event_id}"
    base = {f: event[f] for f in FIELDS}

    p1 = {
        **base,
        "PK": f"BLDG#{building_code}#{day}",
        "SK": sort_key
    }

    p2 = {
        **base,
        "PK": f"USER#{user_identity}",
        "SK": sort_key
    }

    p3 = {
        **base,
        "PK": f"EVENT#{event_id}",
        "SK": "EVENT"
    }

    return [p1, p2, p3]




def public(item):
    """The event as the API returns it: the six FIELDS only, without your key attributes."""
    return {f: item[f] for f in FIELDS if f in item}
