"""Entry point executed inside the isolated container."""

import copy
import contextlib
import json
import operator
import sys


def check(payload):
    rules = payload["check"]
    results = []
    operators = {"eq": operator.eq, "is": operator.is_, "is_not": operator.is_not}
    for index, case in enumerate(rules["cases"], 1):
        try:
            env = {"__name__": "submission"}
            with contextlib.redirect_stdout(sys.stderr):
                exec(compile(payload["source"], "submission.py", "exec"), env)
                function = env[rules["function"]]
                values = copy.deepcopy(case.get("bindings", {}))
                for call in case["calls"]:
                    args = [
                        values[arg["ref"]]
                        if isinstance(arg, dict)
                        else copy.deepcopy(arg)
                        for arg in call["args"]
                    ]
                    values[call["save"]] = function(*args)
                passed = all(
                    operators[test["op"]](
                        values[test["left"]],
                        test["value"] if test["op"] == "eq" else values[test["right"]],
                    )
                    for test in case["assertions"]
                )
            results.append({"case": index, "passed": passed})
        except Exception as error:
            results.append(
                {"case": index, "passed": False, "error": type(error).__name__}
            )
    return results


if __name__ == "__main__":
    print(json.dumps(check(json.load(sys.stdin))))
