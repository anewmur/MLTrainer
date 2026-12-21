"""Validate the checking contract. Execution requires an isolated runtime."""

def require_items(value, field):
    if not isinstance(value, list) or not value:
        raise ValueError(f"{field} должен быть непустым списком")
    return value


def valid_name(value):
    return isinstance(value, str) and value.isidentifier()


def require_ref(value, names, field):
    if not valid_name(value) or value not in names:
        raise ValueError(f"{field} — неизвестная ссылка {value!r}")


def validate_case(case, field):
    if not isinstance(case, dict):
        raise ValueError(f"{field} должен быть объектом")
    bindings = case.get("bindings", {})
    if not isinstance(bindings, dict) or not all(map(valid_name, bindings)):
        raise ValueError(
            f"{field}.bindings должен быть объектом с именованными значениями"
        )
    names = set(bindings)
    for index, call in enumerate(require_items(case.get("calls"), f"{field}.calls"), 1):
        call_field = f"{field}.calls[{index}]"
        if not isinstance(call, dict) or set(call) != {"args", "save"}:
            raise ValueError(f"{call_field} должен содержать args и save")
        args, saved = call["args"], call["save"]
        if not isinstance(args, list):
            raise ValueError(f"{call_field}.args должен быть списком")
        if not valid_name(saved) or saved in names:
            raise ValueError(f"{call_field}.save должен быть новым именем результата")
        for arg in args:
            if isinstance(arg, dict):
                if set(arg) != {"ref"}:
                    raise ValueError(
                        f"{call_field}.args — ожидается объект с единственным полем ref"
                    )
                require_ref(arg["ref"], names, f"{call_field}.args.ref")
        names.add(saved)
    for index, assertion in enumerate(
        require_items(case.get("assertions"), f"{field}.assertions"), 1
    ):
        assertion_field = f"{field}.assertions[{index}]"
        if not isinstance(assertion, dict) or assertion.get("op") not in (
            "eq",
            "is",
            "is_not",
        ):
            raise ValueError(f"{assertion_field}.op должен быть eq, is или is_not")
        require_ref(assertion.get("left"), names, f"{assertion_field}.left")
        if assertion["op"] == "eq":
            if "value" not in assertion:
                raise ValueError(f"{assertion_field}.value обязателен для eq")
        else:
            require_ref(assertion.get("right"), names, f"{assertion_field}.right")


def validate_check(check):
    if not isinstance(check, dict) or check.get("kind") != "calls":
        raise ValueError("check.kind должен быть calls")
    if not valid_name(check.get("function")):
        raise ValueError("check.function должен быть именем функции")
    for index, case in enumerate(require_items(check.get("cases"), "check.cases"), 1):
        validate_case(case, f"check.cases[{index}]")


