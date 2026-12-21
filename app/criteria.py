"""Critical checks are tracked inside a skill revision and replayed in submission order."""


def key(kind, rule):
    # Local labels may coincide across formats. Only explicit shared ids cross that boundary.
    return (
        "shared:" + rule["criterion_id"]
        if rule.get("criterion_id")
        else kind + ":" + str(rule["id"])
    )


def validate(kind, rules):
    seen = set()
    for r in rules:
        if "criterion_id" in r and (
            not isinstance(r["criterion_id"], str)
            or not r["criterion_id"].strip()
            or len(r["criterion_id"]) > 100
        ):
            raise ValueError("criterion_id — требуется непустая строка до 100 символов")
        if type(r.get("critical", False)) is not bool:
            raise ValueError("critical должен быть логическим")
        if r.get("critical"):
            identifier = key(kind, r)
            if identifier in seen:
                raise ValueError("Повторный идентификатор критического критерия")
            seen.add(identifier)


def project(task, verdict):
    checks = task.get("project", {}).get("checks", [])
    cases = verdict.get("cases", [])
    if len(cases) != len(checks):
        return {}
    return {
        key(task["type"], rule): case.get("passed") is True
        for rule, case in zip(checks, cases)
        if rule.get("critical")
    }


def recover(task, row, stored):
    """Use frozen written rubrics or the exact verdict captured for a project."""
    if stored:
        return stored
    if row.get("review"):
        scores = {
            r["id"]: r["fraction"]
            for r in row["review"].get("items", [])
            if "id" in r and "fraction" in r
        }
        return {
            key(task["type"], r): scores[r["id"]] == 1
            for r in task.get("rubric", [])
            if r.get("critical") and r["id"] in scores
        }
    # Before Step 9 only the aggregate flag survived. Do not invent a passing check.
    if task.get("project") and not row["skipped"] and not row["pending"]:
        rules = [r for r in task["project"]["checks"] if r.get("critical")]
        if not row["critical"] or len(rules) == 1:
            return {key(task["type"], r): not row["critical"] for r in rules}
        # A legacy aggregate failure can be cleared by retesting every possible criterion.
        return {key(task["type"], r): None for r in rules}
    return {}


def outstanding(rows):
    open_checks = set()
    families = set()
    for r in rows:
        new = r["family"] not in families
        families.add(r["family"])
        checks = r.get("critical_checks", {})
        if r.get("critical") and not any(v is not True for v in checks.values()):
            open_checks.add("unknown:" + r["family"])
        for criterion, passed in checks.items():
            if passed is not True:
                open_checks.add(criterion)
            elif (
                passed is True
                and new
                and r["mode"] == "control"
                and r.get("clean")
                and r.get("factor") == 1
                and not r["pending"]
                and not r.get("skipped")
            ):
                open_checks.discard(criterion)
    return open_checks
