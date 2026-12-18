# Generated data

A real feed is the proof of the pipeline. Generated records only exercise it, for a user who has no feed yet or wants a controlled input. Records go to a **Kafka** topic that a source Relation already reads (create the Relation first: the DDL creates the topic).

## Write the contract

A small JSON file describing one topic. Build it from the table designs: every column the question needs, an `event_time_ms` field of type `now_ms`, ids drawn from a `pool` so upsert tables see repeated keys, and a `count` and `rate_per_second` that finish in under a minute or two. The field types and an example are in the docstring of `scripts/datagen.py`.

Check it before it touches Kafka:

```bash
python3 scripts/datagen.py contract.json --dry-run --count 5
```

The five printed records match the Relation's columns in names and types.

## Run the script

Read the bootstrap list from the Store's `uris`:

```sql
SELECT uris FROM deltastream.sys."stores" WHERE name = '<store>';
```

Present these commands for the user to run locally so credential values stay with the user:

```bash
pip install kafka-python
export KAFKA_BOOTSTRAP="<uris>"
export KAFKA_USERNAME="<username>"
read -rs -p "Kafka password: " KAFKA_PASSWORD && echo
export KAFKA_PASSWORD
export KAFKA_SASL_MECHANISM="<PLAIN | SCRAM-SHA-256 | SCRAM-SHA-512>"
python3 scripts/datagen.py contract.json
```

## Bounded by default

The contract sets `count`, so the run ends on its own. Continuous generation (`"count": 0`) is for a freshness test the user asks for; stop it with `Ctrl-C`.

## Confirm

Call `print_entity`:

```json
{"store": "<store>", "entityPath": ["<topic>"], "fromBeginning": true, "limit": 10}
```

Done when the printed records show the generated fields. Then continue at the validation step; the expected answers for check 4 come from the contract's values.
