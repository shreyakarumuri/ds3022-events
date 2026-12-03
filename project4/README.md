# Access Events

**Author:** Shreya Karumuri
**DS 3022 Data Project 4, Fall 2026**

## How to run

Fork and clone the repository. 
Open 4 terminals and start a virtual environment in all of them.

```bash
git clone https://github.com/shreyakarumuri/ds3022-events.git
cd ds3022-events
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

T1 Emulator: In the ds3022-events ternimal run  
```bash
moto_server -p 9324
```
T3: Work terminal, in project4: create your stack.
```bash
cd project4
python kit/stack.py create
```
T2: Lambda terminal, in project4, after the stack is created start lambda
```bash
cd project4
python kit/local_lambda.py
```
T4: API termibal, inside project4/access-events connect to the API
```bash
cd project4/access-events
chalice local --stage local --port 8000
```
In the Work terminal in project 4 run the following to generate a few files, so the cards have data.
```bash
python kit/doors.py normal
```

Then open http://127.0.0.1:8000/files
Run the check in the work terminal inside project4

```bash
python kit/check_project.py 
```
Run the tests inside of access-events.

```bash
cd access-events
pytest -q
```

## Architecture


![File Diagram](docs/architecture.png)



## Data model

| Pattern | Table | Partition key | Sort key | Operation |
|---|---|---|---|---|
| P1 building + day | Access | `BLDG#<building_code>#<YYY-MM-DD>` | `<access_time>#<event_id>` | Query, oldest first |
| P2 user, newest first | Access | `USER#<user_identity>` | `<access_time>#<event_id>` | Query, `ScanIndexForward=False`, `Limit=N` |
| P3 one event | Access | `EVENT#<event_id>` | `EVENT` | GetItem |

## Design decisions

Answer each in 2-4 sentences, in your own words, with your own numbers.

1. **Keys.** 

    P1: The building-date key answers the question of "Who went into building B on day D, in time order?" without a scan because we can query / read just one partition since that is one building on one day (we look for buillding B on day D). The access time and event id sorting mean the events are unique and in chronilogical order which is what the question requests.
P2: The User key answers "What are the latest N accesses of person U?" without a scan because we can query / read just one partition since that is one user (we look for user U). The access time and event id sorting mean the events are unique and in chronological order which allows us to find a range of the most recent N accesses.
P3: The event ID partition key answers "What exactly happened in event E?" without a scan because we can GetItem within one partition for one event (just event E) and that gives us the information about that event.  
A write costs 3 DynamoDB items per event and it is worth it because it makes retrieving information much faster. 
The starting key of event_key + access_time was not enough because you would need a scan to get all of the accesses of one building or the most recent accesses by one user because those events would be spread out over different events and times and therefore different partititons. 

3. **Idempotency.**  
Two events are the same if they are the same event id (and building, user, and time). 
On a re-uploaded file, the access table replaces the entry for that partition, sort key, combination and the log file replaces the log entry for that event id. No new rows are added.
For a reader retry, the same occurs - an overwrite.
For an event repeated inside one file, the events generate the same partition and sort keys as the original event and only one event is kept.

4. **Data errors vs infrastructure errors.** 
Data errors are problems with the contents of a file, such as an event with an invalid building code (R2). A data error is recorded in file_log with a rejection reason. The function continues processing other valid events without retrying. An infrastructure error is raised because the system cannot complete the processing operation. During the C4 chaos round, I changed the ACCESS_TABLE setting from "access" to "acess", causing a ResourceNotFoundException. The error was allowed to raise so the system could retry processing the file and then eventually give up.

5. **Time.** 
We store UTC so time-zone. does not matter and times are standardized. This allows use to make comparisons regardsing "before" and "after" accurately.  An event at 00:30+1 becomes an event at 23:30Z the previous day in UTC.
The date used to organize access records is based on the converted UTC access time, not the file's upload date. This means that even if an event arrives late, it is stored under the correct UTC day.



## Chaos round

| Card | Prediction | What I did | Numbers before → after | Explanation |
|---|---|---|---|---|
| C1 Same file twice | Count unchanged <br>Number of rows unchanges  | key:uploads/F06-11/20261201T223525-309e.json <br>Building: F06<br>Date 2026-12-01 <br>I uploaded the same file twice | Count 23->23 <br>/files 8->8 | In app.py we use batch_writer(overwrite_by_pkeys=["PK", "SK"]) so a an event with the same PK and SK will overwrite the previous event with those same keys so the count stays the same.  In the file logging code, file_key identifies the uploaded file, so processing the same S3 key updates its existing log row. This is why the event count stayed at 23 and /files stayed at 8 rows. |
| C4 Broken config, DLQ, redrive | 3 tries <br>Events end up in the dead letter queue | keys: uploads/J10-62/20261202T110359-f598.json,  uploads/B02-49/20261202T110359-c837.json<br>Buildings: J10, B02 <br>Date: 2026-12-02 <br> I attempted to upload two files to a table that does not exist by misspelling access and then I fixed the spelling and succesfully uploaded them.  | Before: 6 ResourceNotFoundException: Requested resource not found errors. 0 events stored <br>After: 0 errors, Both files processed successfully; 19 events stored total, 0 rejected | In .chalice/config.json, the ACCESS_TABLE setting was changed to an incorrect table name. In app.py, dynamodb.Table(ACCESS_TABLE).batch_writer() tried to write to that nonexistent table, causing ResourceNotFoundException. In local_lambda.py, the retry logic attempted each file three times before sending the failed S3 notification message to the dead-letter queue. After restoring the correct table name and restarting Lambda, both files were successfully processed. |

![Lambda terminal during card C4](docs/lambda_c4.png)

## API


One event P3: http://127.0.0.1:8000/events/A01-23-20261102003000-c020
{
  "event_id": "A01-23-20261102003000-c020",
  "building_code": "A01",
  "building_door_id": "23",
  "user_identity": "chk1a",
  "access_time": "2026-11-01T23:30:00Z",
  "result": "granted"
}

Building access P1: http://127.0.0.1:8000/buildings/A01/access?date=2026-12-03
{
  "building_code": "A01",
  "date": "2026-12-03",
  "count": 18,
  "events": [
    {
      "event_id": "A01-28-20261203123718-27c9",
      "building_code": "A01",
      "building_door_id": "28",
      "user_identity": "rz0p",
      "access_time": "2026-12-03T12:37:18Z",
      "result": "granted"
    },
    {...

After-hours access: http://127.0.0.1:8000/buildings/A01/after-hours?date=2026-12-03
{
  "building_code": "A01",
  "date": "2026-12-03",
  "count": 0,
  "events": []
}

User P2: http://127.0.0.1:8000/users/chk1a/access?limit=3 
{
  "user_identity": "chk1a",
  "count": 3,
  "events": [
    {
      "event_id": "J10-11-20261102231000-c009",
      "building_code": "J10",
      "building_door_id": "11",
      "user_identity": "chk1a",
      "access_time": "2026-11-02T23:10:00Z",
      "result": "granted"
    },...

Files: http://127.0.0.1:8000/files 
[
  {
    "file_key": "uploads/A01-28/20261203T133429-a79f.json",
    "processed_at": "2026-12-03T13:34:29+00:00",
    "status": "ok",
    "valid": 11,
    "rejected": 0,
    "reasons": []
  },...





## Tests
How to run: From the project folder, run cd access-events and then pytest -q. There are 14 tests.

What the tests cover: The tests cover validation rules R1–R6, with R5 tested twice (a future access time and a missing time zone). They also test idempotency, every API route, and invalid JSON.

The experiment:

I removed the following 2 R3 validation lines:
if not door.isdigit() or not 10 <= int(door) <= 69:                     
    return None, "R3 door not 10-69"

This is the error I receieved:
AttributeError: 'NoneType' object has no attribute 'startswith'

This is the message I got:
FAILED tests/test_app.py::test_rules[change2-R3] - AttributeError: 'NoneType' object has no attribute 'startswith'
1 failed, 13 passed in 1.01s

![check_project.py output](docs/check_project.png)

## Reflection

_(replace: about 150 words, first person. What did you learn about event-driven and serverless systems that you did not know before Thu 19 Nov? Compare this pipeline with Project 2 or Project 3: when would you choose each style?)_

I learned that event driven systems rely on triggers to save data rather than running on a schedule. I learned that keys should be designed around questions rather than data. For example, one question may be better answered by partitioning on people and one might be better answered by partitioning on the day. I also learned that these services have different responsibilities: S3 stores the original files, SQS holds notifications, and DynamoDB stores the processed records. Another important lesson was how retries and dead-letter queues help handle failures without requiring the original file to be uploaded again. Project 3 was a constant stream of information whereas this is data arriving in irregular chunks. I would choose the style of project 3 when there is a consist constant flow of information and the style of project 4 when the time of information arrival is more sporadic and unknown. 

## Acknowledgements

I used the code from the session slides and the code pack, compared work with my classmates, and utilized ChatGPT to help explain concepts and troubleshoot errors with terminal commands.