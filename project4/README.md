# TODO: your project title

**Author:** TODO
**DS 3022 Data Project 4, Fall 2026**

> There is no interview for this project: this README is where you explain and defend your pipeline. Fill in the title, your name and every italic placeholder, then delete this note. Keep the headings: `kit/check_project.py` looks for them.

## How to run

_(replace: the exact commands, in order, from a fresh clone of your repository. A classmate will follow them on Thu 03 Dec without asking you. Include the virtual environment, the four terminals (emulator, `kit/stack.py create`, `kit/local_lambda.py`, `chalice local`), uploading files with `kit/doors.py`, the check and the tests:)_

```bash
cd project4
python kit/check_project.py
```

## Architecture

_(replace: a diagram (an image in docs/ or a text diagram) of reader files → bucket → trigger → `on_file` → your table(s) → routes, plus the error path (retries, dead-letter queue, redrive). Use your own names.)_

## Data model

| Pattern | Table | Partition key | Sort key | Operation |
|---|---|---|---|---|
| P1 building + day | Access | `BLDG#<building_code>#<YYY-MM-DD>` | `<access_time>#<event_id>` | Query, oldest first |
| P2 user, newest first | Access | `USER#<user_identity>` | `<access_time>#<event_id>` | Query, `ScanIndexForward=False`, `Limit=N` |
| P3 one event | Access | `EVENT#<event_id>` | `EVENT` | GetItem |

## Design decisions

Answer each in 2-4 sentences, in your own words, with your own numbers.

1. **Keys.** _(replace: why these keys answer P1, P2 and P3 without a Scan. What does a write cost (how many items per event), and why is that worth it? Why was the starting key (event_key + access_time) not enough?)_
2. **Hot partitions.** _(replace: which partition gets the most writes at 08:30 on a Monday? What would you change if the university had 100 times more readers?)_
3. **Idempotency.** _(replace: what makes two events "the same"? What happens, item by item, on a re-uploaded file, a reader retry and an event repeated inside one file?) Two events are the same if they are the same building, time, and door (the same partition key, sort key, and event ID). On a re-uloaded file the access table replaces the entry and the log file replecaes the log entry for that event id. 
4. **Data errors vs infrastructure errors.** _(replace: which problems you record and return, which you let raise, and why. Give one example of each from your chaos round.)_
5. **Time.** _(replace: why you store UTC, what happens to an event at 00:30+01:00, and how late events (card C6) end up on the right day.)_
6. **Cost and limits.** _(replace: at 1 million events a day in files of 50 events, about how many Lambda invocations a month, and what they cost (use the AWS pricing page; cite it). How many DynamoDB writes does your design make, and what do they cost on demand? When would you stop using Lambda for this?)_

## Chaos round

| Card | Prediction | What I did | Numbers before → after | Explanation |
|---|---|---|---|---|
| C1 Same file twice | Count unchanged <br>Number of rows unchanges  | key:uploads/F06-11/20261201T223525-309e.json <br>Building: F06<br>Date 2026-12-01 <br>I uploaded the same file twice | Count 23->23 <br>/files 8->8 | In app.py we use batch_writer(overwrite_by_pkeys=["PK", "SK"]) so a an event with the same PK and SK will overwrite the previous event with those same keys so the count stays the same.  In the file logging code, file_key identifies the uploaded file, so processing the same S3 key updates its existing log row. This is why the event count stayed at 23 and /files stayed at 8 rows. |
| C4 Broken config, DLQ, redrive | 3 tries <br>Events end up in the dead letter queue | keys: uploads/J10-62/20261202T110359-f598.json,  uploads/B02-49/20261202T110359-c837.json<br>Buildings: J10, B02 <br>Date: 2026-12-02 <br> I attempted to upload two files to a table that does not exist by misspelling access and then I fixed the spelling and succesfully uploaded them.  | Before: 6 ResourceNotFoundException: Requested resource not found errors. 0 events stored <br>After: 0 errors, Both files processed successfully; 19 events stored total, 0 rejected | In .chalice/config.json, the ACCESS_TABLE setting was changed to an incorrect table name. In app.py, dynamodb.Table(ACCESS_TABLE).batch_writer() tried to write to that nonexistent table, causing ResourceNotFoundException. In local_lambda.py, the retry logic attempted each file three times before sending the failed S3 notification message to the dead-letter queue. After restoring the correct table name and restarting Lambda, both files were successfully processed. |

![Lambda terminal during card C4](docs/lambda_c4.png)

## API

_(replace: one example call and a shortened response for each of the five routes, taken from your own running API.)_

## Tests

_(replace: how to run them, how many there are, what they cover (one line per test or group), and one test you made fail on purpose to prove it can fail.)

 I removed the followig 2 lines:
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

## Acknowledgements

_(replace: everyone who helped you and how (classmates, instructor, online sources), code you reused (for example from s3_lambda/ in this repository), and any AI assistance: what for, and how you checked the result. Write "None" if there is nothing to declare.)_
