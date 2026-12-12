#!/usr/bin/env python3
"""Read-only checks on a plan file before its issues are filed in Collab.

  preflight.py plan.json            every check; asks Collab (read-only) about blockers that already exist
  preflight.py plan.json --offline  skips the two checks that need Collab and says so
  preflight.py --pipeline plan.json [--offline]  JSON report; unresolved checks also fail
  preflight.py --self-test          proves each check on a small plan

Exit code 0 when nothing fails. Nothing is ever written to Collab.
"""
import json, re, subprocess, sys

MAX_POINTS = 5
PERSON_KINDS = {"release", "machine"}

def base(p):  # "a/b/**" and "a/b/" both mean the folder a/b
    return p[:-2].rstrip("/") if p.endswith("**") else p.rstrip("/")

def overlap(a, b):
    a, b = base(a), base(b)
    return a == b or a.startswith(b + "/") or b.startswith(a + "/")

def paths_of(issue, contexts):
    return issue.get("paths") or contexts.get(issue.get("context"), [])

def is_seat_card(issue):
    return issue.get("kind") not in PERSON_KINDS and not issue.get("personOnly")

def collab_issue(key, workspace, timeout=None):
    command = ["collab", "issues", "get", key] + (["--workspace", workspace] if workspace else [])
    r = subprocess.run(command, capture_output=True, text=True, timeout=timeout)
    return json.loads(r.stdout) if r.returncode == 0 else None

def check(plan, lookup=None):
    """Returns (fails, warns, notes). `lookup(key)` returns an existing Collab issue or None; None as lookup means offline."""
    fails, warns, notes = [], [], []
    issues = plan.get("issues", []); contexts = plan.get("contexts", {})
    ids = {i["id"] for i in issues}; by = {i["id"]: i for i in issues}

    # 0: the epic says who is waiting, what they do on the first day and the smallest version; "<...>" is still the example's placeholder
    epic = plan.get("epic") or {}
    for f, what in (("whoIsWaiting", "who is waiting (a person or system by name, never the builder)"),
                    ("firstDay", "what that person does with it on the first day"),
                    ("smallestVersion", "the smallest version that serves them")):
        v = str(epic.get(f) or "").strip()
        if not v or v.startswith("<"): fails.append(f"the epic does not say {what}: set epic.{f}")

    # 1 and 8: every issue has a complete card, is small, and names a test
    for i in issues:
        person = i.get("person")
        # a seat builds it unless a person does all of it; "A person merges" alone keeps it a seat card
        seat_card = is_seat_card(i)
        for f in ("title", "type", "context", "wave", "points"):
            if i.get(f) in (None, ""): fails.append(f"{i['id']}: the card has no {f}")
        if i.get("context") and i["context"] not in contexts: fails.append(f"{i['id']}: context '{i['context']}' is not in the plan's context table")
        if (i.get("points") or 0) > MAX_POINTS: fails.append(f"{i['id']}: {i['points']} points; split it ({MAX_POINTS} or less)")
        if not i.get("tests") and seat_card: fails.append(f"{i['id']}: names no test")
        for f in ("startHere", "checkWith"):
            vals = [str(v).strip() for v in i.get(f) or []]
            if seat_card and (not vals or any(not v or v.startswith("<") for v in vals)):
                fails.append(f"{i['id']}: the card has no {f}, or only a placeholder (see 'The Work card')")
        # 6: what only a person does is marked, with who and the reply word
        if i.get("kind") in PERSON_KINDS and not person: fails.append(f"{i['id']}: kind '{i['kind']}' is person-only but has no person")
        if i.get("migration") and not (person and i.get("security")): fails.append(f"{i['id']}: has a migration, so it needs a person who merges and applies it and a security review")
        if person and not all(person.get(k) for k in ("who", "word", "minutes")): fails.append(f"{i['id']}: the person line needs who, word and minutes")

    # 2: two issues of one wave never share a context or a file
    for n, a in enumerate(issues):
        for b in issues[n + 1:]:
            if a.get("wave") != b.get("wave"): continue
            if a.get("context") == b.get("context"): fails.append(f"{a['id']} and {b['id']}: same wave and same context '{a.get('context')}'")
            else:
                hit = [(x, y) for x in paths_of(a, contexts) for y in paths_of(b, contexts) if overlap(x, y)]
                if hit: fails.append(f"{a['id']} and {b['id']}: same wave and both change {hit[0][0]}; split the file first or put them in different waves")

    # 3: every need is a block and every block is a need
    needs = {(n, i["id"]) for i in issues for n in i.get("needs", [])}
    blocks = {tuple(b) for b in plan.get("blocks", [])}
    for n, w in sorted(needs - blocks): fails.append(f"{w} needs {n}, but no block is planned for it")
    for n, w in sorted(blocks - needs): fails.append(f"a block {n} -> {w} is planned, but {w}'s card does not say it needs {n}")

    # wave order: an issue is in a later wave than everything it needs (this also rules out a circle)
    for i in issues:
        for n in i.get("needs", []):
            if n in ids and by[n].get("wave", 0) >= i.get("wave", 0): fails.append(f"{i['id']} (wave {i.get('wave')}) needs {n} (wave {by[n].get('wave')}): it must be in a later wave")

    # 4: no block on something nobody will finish (needs Collab)
    outside = sorted({n for n, _ in needs if n not in ids})
    done_outside = set()
    if lookup is None:
        if outside: notes.append(f"not checked (offline): the blockers that already exist in Collab: {', '.join(outside)}")
    else:
        for key in outside:
            x = lookup(key)
            if x is None: fails.append(f"{key}: a blocker that Collab does not know"); continue
            status = str(x.get("status", "")).lower()
            if x.get("type") == "SUBTASK": fails.append(f"{key} is a sub-task: block on its parent")
            if status == "done": done_outside.add(key); fails.append(f"{key} is already done: drop it from the needs")
            elif not x.get("assignee"): warns.append(f"{key} has no assignee: nobody may ever finish it. Ask the person: '{key} covered' or '{key} hand out'")

    # 7: "Starts now" is the set that needs nothing unfinished
    ready = sorted(i["id"] for i in issues if all(n in done_outside for n in i.get("needs", [])))
    if sorted(plan.get("startsNow", [])) != ready: fails.append(f"'Starts now' says {sorted(plan.get('startsNow', []))}; the needs say {ready}")

    # 5: a twin already in Collab cannot be decided by a script
    notes.append("search Collab for an unstarted issue on the same screen or file before filing (collab issues list --project-id ID --search WORDS)")
    notes.append("check that the Go came from the person in epic.whoIsWaiting, not from whoever runs the seats")
    return fails, warns, notes


def unique_fields(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"duplicate JSON field: {key}")
        result[key] = value
    return result


def reject_constant(value):
    raise ValueError(f"invalid JSON constant: {value}")


def text(value):
    return (isinstance(value, str) and value == value.strip() and bool(value)
            and not value.startswith("<") and "\0" not in value)


def strings(values, field, allow_empty=True):
    if not isinstance(values, list) or not all(map(text, values)) or (not allow_empty and not values):
        raise ValueError(f"{field}: expected a list of nonblank strings")
    if len(values) != len(set(values)):
        raise ValueError(f"{field}: duplicate value")
    return values


def paths(values, field):
    for path in strings(values, field):
        # Only literal repository paths and directory prefixes are comparable.
        stem = re.sub(r"/(?:\*\*)?$", "", path)
        if re.search(r"[\\:*?\x00-\x1f]", stem) or any(part in ("", ".", "..") for part in stem.split("/")):
            raise ValueError(f"{field}: invalid relative path {path!r}")
    return values


def validate_input(plan):
    """Validate the fields used by check() before deriving any edges or calling Collab."""
    if not isinstance(plan, dict) or not isinstance(plan.get("issues"), list) or not plan["issues"]:
        raise ValueError("issues: expected a non-empty list")
    epic = plan.get("epic")
    for field in ("title", "whoIsWaiting", "firstDay", "smallestVersion"):
        if not isinstance(epic, dict) or not text(epic.get(field)):
            raise ValueError(f"epic.{field}: expected text")
    contexts = plan.get("contexts")
    if not isinstance(contexts, dict) or not all(map(text, contexts)):
        raise ValueError("contexts: expected a map of names to paths")
    for context, values in contexts.items():
        paths(values, f"contexts.{context}")

    ids = set()
    for card in plan["issues"]:
        if not isinstance(card, dict) or not text(card.get("id")) or card["id"] in ids:
            raise ValueError("id: every issue needs a unique nonblank id")
        key = card["id"]
        ids.add(key)
        if card.get("type") not in ("STORY", "TASK") or not text(card.get("title")):
            raise ValueError(f"{key}: expected a title and type STORY or TASK")
        if "kind" in card and not text(card["kind"]):
            raise ValueError(f"{key}.kind: expected text")
        if not text(card.get("context")) or card["context"] not in contexts:
            raise ValueError(f"{key}: unknown context")
        for field, minimum in (("wave", 0), ("points", 1)):
            if type(card.get(field)) is not int or card[field] < minimum:
                raise ValueError(f"{key}.{field}: expected an integer >= {minimum}")
        for field in ("personOnly", "security", "migration"):
            if field in card and type(card[field]) is not bool:
                raise ValueError(f"{key}.{field}: expected a boolean")
        for field in ("needs", "consumes", "produces"):
            strings(card.get(field), f"{key}.{field}")
        for path in paths(card.get("paths", []), f"{key}.paths"):
            if not any(base(path) == base(root) or base(path).startswith(base(root) + "/")
                       for root in contexts[card["context"]]):
                raise ValueError(f"{key}.paths: {path} is outside its context")
        by_seat = is_seat_card(card)
        for field in ("tests", "startHere", "checkWith"):
            if by_seat or field in card:
                strings(card.get(field), f"{key}.{field}", allow_empty=not by_seat)
        if by_seat and not paths_of(card, contexts):
            raise ValueError(f"{key}: no write paths in card or context")
        person = card.get("person")
        if not by_seat and person is None:
            raise ValueError(f"{key}.person: person-only work needs an owner, reply word and minutes")
        if person is not None and (not isinstance(person, dict) or not text(person.get("who"))
                                   or not text(person.get("word")) or type(person.get("minutes")) is not int
                                   or person["minutes"] <= 0):
            raise ValueError(f"{key}.person: expected who, word and positive minutes")

    edges = sorted([dep, card["id"]] for card in plan["issues"] for dep in card["needs"])
    starts = sorted(card["id"] for card in plan["issues"] if not card["needs"])
    plan.setdefault("blocks", edges)
    plan.setdefault("startsNow", starts)
    if not isinstance(plan["blocks"], list) or any(
        not isinstance(edge, list) or len(edge) != 2 or not all(map(text, edge)) for edge in plan["blocks"]
    ):
        raise ValueError("blocks: expected pairs of issue ids")
    if len(set(map(tuple, plan["blocks"]))) != len(plan["blocks"]):
        raise ValueError("blocks: duplicate dependency")
    strings(plan["startsNow"], "startsNow")
    return edges, starts


def parallel_checks(plan):
    """Wave numbers alone do not keep a Lead from dispatching independent tasks."""
    errors, ancestors, owners = [], {}, {}
    cards = sorted(plan["issues"], key=lambda card: (card["wave"], card["id"]))
    for card in cards:
        key = card["id"]
        # check() has proved that every local prerequisite is in an earlier wave.
        ancestors[key] = set(card["needs"])
        for dep in card["needs"]:
            ancestors[key].update(ancestors.get(dep, ()))
        for name in card["produces"]:
            if name in owners:
                errors.append(f"{name}: multiple producers {owners[name]} and {key}")
            owners[name] = key

    for index, card in enumerate(cards):
        key = card["id"]
        for name in card["consumes"]:
            if name not in owners:
                errors.append(f"{key} consumes {name} without a producer")
            elif owners[name] not in ancestors[key]:
                errors.append(f"{key} consumes {name} but does not depend on its producer {owners[name]}")
        for earlier in cards[:index]:
            if earlier["id"] in ancestors[key] or earlier["wave"] == card["wave"]:
                continue
            for left in paths_of(earlier, plan["contexts"]):
                for right in paths_of(card, plan["contexts"]):
                    if overlap(left, right):
                        errors.append(f"{earlier['id']} and {key} need a dependency for {left} and {right}")
    return errors


def pipeline(args):
    """One JSON document on stdout. Publish the graph only after every check passes."""
    errors, asks, notes = [], [], []
    try:
        offline = "--offline" in args
        files = [a for a in args if a != "--offline"]
        if len(files) != 1 or files[0].startswith("-"):
            raise ValueError("usage: preflight.py --pipeline plan.json [--offline]")
        with open(files[0], encoding="utf-8") as source:
            plan = json.load(source, object_pairs_hook=unique_fields, parse_constant=reject_constant)
        edges, starts = validate_input(plan)
        ids = {card["id"] for card in plan["issues"]}
        outside = sorted({key for key, _ in edges if key not in ids})
        workspace = plan.get("workspace")
        if outside:
            if offline or not text(workspace) or workspace.startswith("-"):
                raise ValueError(f"cannot verify {', '.join(outside)} without a workspace and online checks")
            for key in outside:
                if not re.fullmatch(r"[A-Za-z][A-Za-z0-9_]*-[0-9]+", key):
                    raise ValueError(f"unknown issue id {key}")

        def lookup(key):
            try:
                result = collab_issue(key, workspace, timeout=30)
            except (OSError, ValueError, subprocess.TimeoutExpired):
                result = None
            if (not isinstance(result, dict) or result.get("issueKey") != key or not text(result.get("status"))
                    or not text(result.get("type")) or "assignee" not in result):
                raise ValueError(f"could not verify Collab blocker {key}")
            owner = result["assignee"]
            if owner is not None and (not isinstance(owner, dict) or not text(owner.get("id"))):
                raise ValueError(f"could not verify the assignee of {key}")
            if result["status"].lower() in ("cancelled", "canceled"):
                raise ValueError(f"{key} is cancelled and cannot unblock this plan")
            return result

        errors, asks, notes = check(plan, lookup)
        if not errors:
            errors.extend(parallel_checks(plan))
    except json.JSONDecodeError as exc:
        errors.append(f"invalid JSON at line {exc.lineno}, column {exc.colno}")
    except (OSError, ValueError, RecursionError) as exc:
        errors.append(str(exc))
    ok = not errors and not asks
    report = {"ok": ok, "failures": sorted(errors), "asks": sorted(asks), "notes": sorted(notes)}
    if ok:
        report.update(blocks=edges, startsNow=starts)
    print(json.dumps(report, sort_keys=True))
    return 0 if ok else 1


def self_test():
    good = {"epic": {"title": "Rules", "whoIsWaiting": "Ada", "firstDay": "She turns on one rule for her own project.", "smallestVersion": "One rule, no screen."},
            "contexts": {"api": ["api/src/rules.ts"], "page": ["app/page/**"], "ops": []},
            "issues": [
                {"id": "T1", "type": "TASK", "kind": "schema", "title": "Schema", "context": "api", "wave": 0, "points": 2, "needs": [], "tests": ["a"], "migration": True, "security": True, "person": {"who": "Cem", "word": "1 applied", "minutes": 10}, "startHere": ["api/src/rules.ts"], "checkWith": ["bun test"]},
                {"id": "S1", "type": "STORY", "title": "Rules", "context": "api", "wave": 1, "points": 5, "needs": ["T1"], "tests": ["b"], "startHere": ["api/src/rules.ts"], "checkWith": ["bun test"]},
                {"id": "S2", "type": "STORY", "title": "Page", "context": "page", "wave": 1, "points": 3, "needs": ["T1"], "tests": ["c"], "startHere": ["app/page/index.tsx"], "checkWith": ["bun test"]},
                {"id": "R1", "type": "TASK", "kind": "release", "title": "Release", "context": "ops", "wave": 2, "points": 1, "needs": ["S1", "S2"], "person": {"who": "Cem", "word": "deployed", "minutes": 15}}],
            "blocks": [["T1", "S1"], ["T1", "S2"], ["S1", "R1"], ["S2", "R1"]], "startsNow": ["T1"]}
    def bad(change, expect, lookup=None):
        p = json.loads(json.dumps(good)); change(p); fails, warns, _ = check(p, lookup)
        assert any(expect in m for m in fails + warns), (expect, fails, warns)
    assert check(good)[0] == [], check(good)[0]
    bad(lambda p: p["issues"][1].update(tests=[]), "names no test")
    bad(lambda p: p["issues"][1].update(points=8), "8 points")
    bad(lambda p: p["issues"][1].pop("checkWith"), "has no checkWith")
    bad(lambda p: p["issues"][1].update(startHere=["<files to read>"]), "has no startHere")
    bad(lambda p: p["issues"][0].pop("startHere"), "has no startHere")
    bad(lambda p: p["issues"][2].update(context="api"), "same wave and same context")
    bad(lambda p: p["issues"][2].update(paths=["api/src/rules.ts"]), "both change api/src/rules.ts")
    bad(lambda p: p["contexts"].update(page=["api/**"]), "both change")
    bad(lambda p: p["blocks"].pop(0), "no block is planned")
    bad(lambda p: p["blocks"].append(["S1", "S2"]), "does not say it needs")
    bad(lambda p: p["issues"][1].update(wave=0), "later wave")
    bad(lambda p: p["issues"][0].update(person=None), "has a migration")
    bad(lambda p: p["issues"][3].update(person=None), "person-only")
    bad(lambda p: p.update(startsNow=["T1", "S1"]), "'Starts now' says")
    def with_outside(p): p["issues"][1]["needs"].append("X-9"); p["blocks"].append(["X-9", "S1"])
    bad(with_outside, "is a sub-task", lambda k: {"type": "SUBTASK", "status": "backlog"})
    bad(with_outside, "already done", lambda k: {"type": "TASK", "status": "done", "assignee": {"name": "a"}})
    bad(with_outside, "has no assignee", lambda k: {"type": "TASK", "status": "backlog", "assignee": None})
    bad(with_outside, "does not know", lambda k: None)
    bad(lambda p: p["epic"].pop("whoIsWaiting"), "who is waiting")
    bad(lambda p: p["epic"].update(firstDay="<what they do>"), "on the first day")
    print("self-test: 21 cases pass")

if __name__ == "__main__":
    args = sys.argv[1:]
    if "--pipeline" in args:
        args.remove("--pipeline")
        sys.exit(pipeline(args))
    if "--self-test" in args: self_test(); sys.exit(0)
    if not args: sys.exit(__doc__)
    plan = json.load(open(args[0]))
    fails, warns, notes = check(plan, None if "--offline" in args else (lambda key: collab_issue(key, plan.get("workspace"))))
    for m in fails: print("FAIL ", m)
    for m in warns: print("ASK  ", m)
    for m in notes: print("NOTE ", m)
    print(f"{len(plan.get('issues', []))} issues, {len(fails)} failing, {len(warns)} to ask")
    sys.exit(1 if fails else 0)
