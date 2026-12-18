#!/usr/bin/env python3
"""Write generated JSON records to a Kafka topic, driven by a small contract file.

Usage: datagen.py CONTRACT.json [--dry-run] [--count N] [--rate R]

Connection (environment): KAFKA_BOOTSTRAP (host:port,host:port), and for SASL
KAFKA_USERNAME, KAFKA_PASSWORD, KAFKA_SASL_MECHANISM (PLAIN, SCRAM-SHA-256,
SCRAM-SHA-512; default PLAIN), KAFKA_SECURITY (SASL_SSL default with credentials,
PLAINTEXT without). Needs `pip install kafka-python`; --dry-run prints records
and needs nothing.

Contract:
{
  "topic": "orders",
  "key": "order_id",              // field used as the Kafka message key (optional)
  "count": 200,                   // records to write; 0 runs until stopped
  "rate_per_second": 5,
  "fields": {
    "seq":           {"type": "counter"},
    "order_id":      {"type": "id", "prefix": "o-", "pool": 50},
    "customer_id":   {"type": "id", "prefix": "c-", "pool": 10},
    "status":        {"type": "choice", "values": ["new", "paid", "shipped"]},
    "amount":        {"type": "float", "min": 1, "max": 500, "decimals": 2},
    "quantity":      {"type": "int", "min": 1, "max": 9},
    "priority":      {"type": "bool"},
    "note":          {"type": "string", "prefix": "n-"},
    "event_time_ms": {"type": "now_ms"}
  }
}
`id` draws from `pool` repeating values (so updates hit the same key); omit `pool`
for a new value each record.
"""
import argparse
import json
import os
import random
import sys
import time


def make_value(spec, state, name):
    kind = spec["type"]
    if kind == "counter":
        state[name] = state.get(name, 0) + 1
        return state[name]
    if kind == "id":
        pool = spec.get("pool")
        if pool:
            return "%s%d" % (spec.get("prefix", ""), random.randint(1, pool))
        state[name] = state.get(name, 0) + 1
        return "%s%d" % (spec.get("prefix", ""), state[name])
    if kind == "choice":
        return random.choice(spec["values"])
    if kind == "float":
        return round(random.uniform(spec.get("min", 0), spec.get("max", 1)), spec.get("decimals", 2))
    if kind == "int":
        return random.randint(spec.get("min", 0), spec.get("max", 100))
    if kind == "bool":
        return random.random() < 0.5
    if kind == "string":
        state[name] = state.get(name, 0) + 1
        return "%s%d" % (spec.get("prefix", ""), state[name])
    if kind == "now_ms":
        return int(time.time() * 1000)
    raise SystemExit("unknown field type %r for %s" % (kind, name))


def make_record(fields, state):
    return {name: make_value(spec, state, name) for name, spec in fields.items()}


def producer():
    from kafka import KafkaProducer

    bootstrap = os.environ["KAFKA_BOOTSTRAP"].split(",")
    user = os.environ.get("KAFKA_USERNAME")
    options = {"bootstrap_servers": bootstrap}
    if user:
        options.update(
            security_protocol=os.environ.get("KAFKA_SECURITY", "SASL_SSL"),
            sasl_mechanism=os.environ.get("KAFKA_SASL_MECHANISM", "PLAIN"),
            sasl_plain_username=user,
            sasl_plain_password=os.environ["KAFKA_PASSWORD"],
        )
    return KafkaProducer(**options)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("contract")
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--count", type=int)
    parser.add_argument("--rate", type=float)
    args = parser.parse_args()

    with open(args.contract) as handle:
        contract = json.load(handle)
    fields = contract["fields"]
    key_field = contract.get("key")
    count = contract.get("count", 100) if args.count is None else args.count
    rate = contract.get("rate_per_second", 5) if args.rate is None else args.rate
    interval = 1.0 / rate if rate > 0 else 0

    sink = None if args.dry_run else producer()
    state = {}
    sent = 0
    try:
        while count == 0 or sent < count:
            record = make_record(fields, state)
            payload = json.dumps(record).encode()
            if args.dry_run:
                print(payload.decode())
            else:
                key = str(record[key_field]).encode() if key_field else None
                sink.send(contract["topic"], key=key, value=payload)
            sent += 1
            if interval:
                time.sleep(interval)
    except KeyboardInterrupt:
        pass
    finally:
        if sink is not None:
            sink.flush()
            sink.close()
    print("wrote %d records to %s" % (sent, contract["topic"]), file=sys.stderr)


if __name__ == "__main__":
    main()
