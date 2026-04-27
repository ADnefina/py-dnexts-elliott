#!/usr/bin/env python
from __future__ import annotations

import argparse
import ast
import importlib
import json
import sys
from pathlib import Path
from typing import Any


PROJECT_ROOT = Path(__file__).resolve().parents[1]
SRC_DIR = PROJECT_ROOT / "src"
CONDITIONS_DIR = SRC_DIR / "rules" / "conditions"
DEFAULT_OUTPUT = PROJECT_ROOT / "scripts" / "wave_rule_condition_messages.json"

BASE_RULES_BY_WAVE_TYPE = {
    "DIAGONAL_ENDING": "rules.conditions.diagonal_base_rule.DiagonalBaseRule",
    "DIAGONAL_LEADING": "rules.conditions.diagonal_base_rule.DiagonalBaseRule",
    "TRIANGLE_CONTRACTING": "rules.conditions.triangle_base_rule.TriangleBaseRule",
    "TRIANGLE_EXPANDING": "rules.conditions.triangle_base_rule.TriangleBaseRule",
}

MESSAGE_CHS_BY_MESSAGE = {
    "End of Wave2 is lower than Start of Wave1.": "第 2 浪的终点低于第 1 浪的起点。",
    "The duration of Wave 4 does not fall within 10% to 10 times the duration of Wave 2": "第 4 浪的持续时间不在第 2 浪持续时间的 10% 到 10 倍之间",
    "The duration of Wave 4 is more than 2 times that of Wave 3": "第 4 浪的持续时间超过第 3 浪的 2 倍",
    "The duration of Wave B is more than 10 times that of Wave A": "B 浪的持续时间超过 A 浪的 10 倍",
    "The duration of Wave C is more than 10 times that of either waves A or B": "C 浪的持续时间超过 A 浪或 B 浪任一者的 10 倍",
    "The duration of Wave C is more than 10 times that of Wave A": "C 浪的持续时间超过 A 浪的 10 倍",
    "The duration of Wave C is more than 10 times that of Wave B": "C 浪的持续时间超过 B 浪的 10 倍",
    "The duration of Wave E is more than 4 times that of Wave C": "E 浪的持续时间超过 C 浪的 4 倍",
    "The duration of Wave X is more than 10 times that of Wave W": "X 浪的持续时间超过 W 浪的 10 倍",
    "The duration of Wave X is more than 5 times that of Wave W": "X 浪的持续时间超过 W 浪的 5 倍",
    "The duration of Wave 5 is more than six times that of Wave 3": "第 5 浪的持续时间超过第 3 浪的 6 倍",
    "The duration of Wave 3 is more than 7 times that of Wave 1": "第 3 浪的持续时间超过第 1 浪的 7 倍",
    "The gross percentage movement of Wave 3 is shorter than that of both Wave 1 and Wave 5": "第 3 浪的总百分比涨跌幅同时短于第 1 浪和第 5 浪",
    "The gross percentage movement of Wave 4 is more than 3 times that of Wave 2": "第 4 浪的总百分比涨跌幅超过第 2 浪的 3 倍",
    "The gross percentage movement of Wave 4 is shorter than 1/3 that of Wave 2": "第 4 浪的总百分比涨跌幅短于第 2 浪的三分之一",
    "The gross price movement of Wave 2 is longer than that of Wave 1": "第 2 浪的结构运行总量大于第 1 浪",
    "The gross price movement of Wave 3 is shorter than 1/3 that of Wave 1": "第 3 浪的结构运行总量短于第 1 浪的三分之一",
    "The gross price movement of Wave 3 is more than 7 times that of Wave 1": "第 3 浪的结构运行总量超过第 1 浪的 7 倍",
    "The gross price movement of Wave 3 is shorter than that of both Wave 1 and Wave 5": "第 3 浪的结构运行总量同时短于第 1 浪和第 5 浪",
    "The gross price movement of Wave 3 is shorter than that of Wave 2": "第 3 浪的结构运行总量短于第 2 浪",
    "The gross price movement of Wave 4 is more than 3 times that of Wave 2": "第 4 浪的结构运行总量超过第 2 浪的 3 倍",
    "The gross price movement of Wave 4 is shorter than 1/3 that of Wave 2": "第 4 浪的结构运行总量短于第 2 浪的三分之一",
    "The gross price movement of Wave 5 did not reach 80% of Wave 4": "第 5 浪的结构运行总量未达到第 4 浪的 80%",
    "The gross price movement of Wave 5 is the longest when compared to Waves 1 and 3": "与第 1 浪和第 3 浪相比，第 5 浪的结构运行总量最长",
    "The gross price movement of Wave 5 was not less than that of Wave 3": "第 5 浪的结构运行总量未小于第 3 浪",
    "The gross price movement of Wave A or Wave B is not the largest": "A 浪或 B 浪的结构运行总量不是整个形态中最大的",
    "The gross price movement of Wave A or Wave B is not the shortest": "A 浪或 B 浪的结构运行总量不是整个形态中最短的",
    "The gross price movement of Wave B is not less than that of Wave C, or it exceeds 50% of Wave C's": "B 浪的结构运行总量未小于 C 浪，或超过 C 浪的 50%",
    "The gross price movement of Wave B is shorter than 20% that of Wave A": "B 浪的结构运行总量短于 A 浪的 20%",
    "The gross price movement of Wave C is more than 10 times that of Wave A": "C 浪的结构运行总量超过 A 浪的 10 倍",
    "The gross price movement of Wave C is more than 10 times that of Wave B": "C 浪的结构运行总量超过 B 浪的 10 倍",
    "The gross price movement of Wave C is more than 3 times that of Wave A": "C 浪的结构运行总量超过 A 浪的 3 倍",
    "The gross price movement of Wave C is more than 5 times that of Wave B": "C 浪的结构运行总量超过 B 浪的 5 倍",
    "The gross price movement of Wave C is more than 10 times that of either waves A or B": "C 浪的结构运行总量超过 A 浪或 B 浪任一者的 10 倍",
    "The gross price movement of Wave C is more than twice that of the longer of waves A and B": "C 浪的结构运行总量超过 A 浪和 B 浪中较长者的 2 倍",
    "The gross price movement of Wave C is not less than that of Wave B, or it exceeds 50% of Wave B's": "C 浪的结构运行总量未小于 B 浪，或超过 B 浪的 50%",
    "The gross price movement of Wave C is not less than that of Wave D, or it exceeds 50% of Wave D's": "C 浪的结构运行总量未小于 D 浪，或超过 D 浪的 50%",
    "The gross price movement of Wave C is shorter than 90% that of Wave B": "C 浪的结构运行总量短于 B 浪的 90%",
    "The gross price movement of Wave D is not less than that of Wave C, or it exceeds 50% of Wave C's": "D 浪的结构运行总量未小于 C 浪，或超过 C 浪的 50%",
    "The gross price movement of Wave E is less than 25% of Wave D, or it is not less than Wave D": "E 浪的结构运行总量小于 D 浪的 25%，或未小于 D 浪",
    "The gross price movement of wave E does not exceed that of wave D, or wave D's is less than 50% of wave E's": "E 浪的结构运行总量未超过 D 浪，或 D 浪的结构运行总量小于 E 浪的 50%",
    "The gross price movement of Wave X is longer than that of Wave W": "X 浪的结构运行总量大于 W 浪",
    "The gross price movement of wave X exceeded or equaled three times that of wave W": "X 浪的结构运行总量大于或等于 W 浪的 3 倍",
    "The gross price movement of Wave XX is longer than that of Wave Y": "XX 浪的结构运行总量大于 Y 浪",
    "The gross price movement of Wave Y did not exceed 90% of Wave W, or it exceeded 5 times that of Wave W": "Y 浪的结构运行总量未超过 W 浪的 90%，或超过 W 浪的 5 倍",
    "The gross price movement of Wave Y is shorter than that of Wave X": "Y 浪的结构运行总量短于 X 浪",
    "The gross price movement of Wave Z is not less than 5 times that of Wave Y, or not less than 5 times that of Wave W": "Z 浪的结构运行总量不小于 Y 浪的 5 倍，或不小于 W 浪的 5 倍",
    "The gross price movement of Wave Z is shorter than that of Wave XX": "Z 浪的结构运行总量短于 XX 浪",
    "The gross price movement or duration of Wave Y exceeds 5 times that of either Wave X or Wave W": "Y 浪的结构运行总量或持续时间超过 X 浪或 W 浪任一者的 5 倍",
    "The length of Wave B is more than twice the gross price movement of Wave A": "B 浪的长度超过 A 浪结构运行总量的 2 倍",
    "The minimum duration of Wave 5 is less than 10% of Wave 4, or the maximum duration exceeds 5 times that of Wave 3": "第 5 浪的最短持续时间少于第 4 浪的 10%，或最长持续时间超过第 3 浪的 5 倍",
    "The price movement of Wave B is longer than that of Wave A": "B 浪的价格运行幅度大于 A 浪",
    "The price movement of Wave 5 is less than 70% that of Wave 4": "第 5 浪的价格运行幅度小于第 4 浪的 70%",
    "The price movement of Wave 5 is more than six times that of Wave 3": "第 5 浪的价格运行幅度超过第 3 浪的 6 倍",
    "The price range of Wave X exceeds 150% of that of either Wave W or Wave Y": "X 浪的价格区间超过 W 浪或 Y 浪任一者的 150%",
    "The price range of Wave XX exceeds 150% of that of either Wave Y or Wave Z": "XX 浪的价格区间超过 Y 浪或 Z 浪任一者的 150%",
    "The price territory of Wave 4 overlaps with that of Wave 1 or Wave 2": "第 4 浪的价格区间与第 1 浪或第 2 浪重叠",
    "The X wave failed to retrace at least 20% of the W wave’s gross price movement": "X 浪未能至少回撤 W 浪结构运行总量的 20%",
    "The X wave failed to retrace at least 70% of the W wave’s gross price movement": "X 浪未能至少回撤 W 浪结构运行总量的 70%",
    "The XX wave failed to retrace at least 20% of the Y wave’s gross price movement": "XX 浪未能至少回撤 Y 浪结构运行总量的 20%",
    "The XX wave failed to retrace at least 70% of the Y wave’s gross price movement": "XX 浪未能至少回撤 Y 浪结构运行总量的 70%",
    "Wave B did not retrace more than 70% of Wave A": "B 浪未回撤超过 A 浪的 70%",
    "Wave B exceeds 105% of the gross price movement of Wave A": "B 浪超过 A 浪结构运行总量的 105%",
    "Wave B has not retraced at least 50% of Wave A's gross price movement": "B 浪未能至少回撤 A 浪结构运行总量的 50%",
    "Wave C did not overlap with Wave A": "C 浪未与 A 浪重叠",
    "Wave C exceeds 105% of the gross price movement of Wave B": "C 浪超过 B 浪结构运行总量的 105%",
    "Wave D exceeds 105% of the gross price movement of Wave C": "D 浪超过 C 浪结构运行总量的 105%",
    "Wave E did not retrace at least 25% of the gross price movement of Wave D, or after retracement, it did not enter the price territory of Wave A": "E 浪未能至少回撤 D 浪结构运行总量的 25%，或回撤后未进入 A 浪的价格区间",
    "Wave E does not end in the price territory of Wave A": "E 浪没有结束在 A 浪的价格区间内",
    "Wave Z exceeds 5 times the gross price movement and duration of one or more of the preceding waves — XX, Y, X, or W": "Z 浪的结构运行总量和持续时间超过前序浪 XX、Y、X 或 W 中一个或多个的 5 倍",
    "Wave Y is more than 5 times either Wave X or W in price or time": "Y 浪在价格或时间上超过 X 浪或 W 浪任一者的 5 倍",
    "Wave 2 is longer than 9x Wave1": "第 2 浪的持续时间超过第 1 浪的 9 倍",
    "Wave 2 is not allowed to retrace beyond the beginning of Wave 1": "第 2 浪不允许回撤超过第 1 浪的起点",
    "Wave2 is longer than 9x Wave1": "第 2 浪的持续时间超过第 1 浪的 9 倍",
    "Wave2 is shorten than 20% of Wave1.": "第 2 浪短于第 1 浪的 20%。",
    "Wave 3 is shorter than both Wave 1 and Wave 5": "第 3 浪同时短于第 1 浪和第 5 浪",
    "Wave 4 did not overlap with Wave 2, or the distance between them was no less than 10% of the length of Wave 3": "第 4 浪未与第 2 浪重叠，或两者之间的距离不小于第 3 浪长度的 10%",
    "Wave 4 is not allowed to go beyond the beginning of Wave 1": "第 4 浪不允许越过第 1 浪的起点",
    "When the gross price movement of Wave Y exceeds that of Wave W, Wave Z’s gross price movement exceeds twice that of Wave W": "当 Y 浪的结构运行总量超过 W 浪时，Z 浪的结构运行总量又超过 W 浪的 2 倍",
}


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Generate a JSON file containing condition messages for DNextsEnumWaveType rules."
    )
    parser.add_argument(
        "-o",
        "--output",
        type=Path,
        default=DEFAULT_OUTPUT,
        help=f"Output JSON file path. Defaults to {DEFAULT_OUTPUT.relative_to(PROJECT_ROOT)}.",
    )
    return parser.parse_args()


def ensure_import_path() -> None:
    src_path = str(SRC_DIR)
    if src_path not in sys.path:
        sys.path.insert(0, src_path)


def find_enum_wave_type_rules() -> list[tuple[str, str]]:
    rules: list[tuple[str, str]] = []

    for rule_file in sorted(CONDITIONS_DIR.glob("*_rule.py")):
        tree = ast.parse(rule_file.read_text(encoding="utf-8"), filename=str(rule_file))
        module_name = f"rules.conditions.{rule_file.stem}"

        for node in tree.body:
            if not isinstance(node, ast.ClassDef):
                continue

            wave_type = find_super_enum_wave_type(node)
            if wave_type is not None:
                rules.append((wave_type, f"{module_name}.{node.name}"))

    return rules


def find_super_enum_wave_type(class_node: ast.ClassDef) -> str | None:
    for node in ast.walk(class_node):
        if not isinstance(node, ast.Call):
            continue
        if not is_super_init_call(node):
            continue
        wave_type_arg = None
        if node.args:
            wave_type_arg = node.args[0]
        else:
            for keyword in node.keywords:
                if keyword.arg == "wave_type":
                    wave_type_arg = keyword.value
                    break
        if wave_type_arg is None:
            continue

        wave_type = parse_enum_wave_type_value(wave_type_arg)
        if wave_type is not None:
            return wave_type

    return None


def is_super_init_call(node: ast.Call) -> bool:
    func = node.func
    if not isinstance(func, ast.Attribute) or func.attr != "__init__":
        return False

    value = func.value
    return isinstance(value, ast.Call) and isinstance(value.func, ast.Name) and value.func.id == "super"


def parse_enum_wave_type_value(node: ast.AST) -> str | None:
    if not isinstance(node, ast.Attribute) or node.attr != "value":
        return None

    member_node = node.value
    if not isinstance(member_node, ast.Attribute):
        return None

    enum_node = member_node.value
    if not isinstance(enum_node, ast.Name) or enum_node.id not in {"DNextsEnumWaveType", "EnumWaveType"}:
        return None

    return member_node.attr


def load_class(dotted_path: str) -> type:
    module_name, class_name = dotted_path.rsplit(".", 1)
    module = importlib.import_module(module_name)
    return getattr(module, class_name)


def get_conditions(dotted_class_path: str) -> dict[str, dict[str, Any]]:
    rule_cls = load_class(dotted_class_path)
    return rule_cls().conditions


def condition_messages_only(conditions: dict[str, dict[str, Any]]) -> dict[str, dict[str, str]]:
    result: dict[str, dict[str, str]] = {}

    for key, condition in conditions.items():
        message = condition.get("message")
        if message is None:
            message = condition.get("message_up") or condition.get("message_down")
        if message is None:
            raise ValueError(f"Condition {key} has no message")

        message = str(message)
        message_chs = MESSAGE_CHS_BY_MESSAGE.get(message)
        if message_chs is None:
            raise ValueError(f"Condition {key} has no Chinese translation for message: {message}")

        result[key] = {"message": message, "message_chs": message_chs}

    return result


def build_payload() -> dict[str, dict[str, dict[str, str]]]:
    from dnextsutils.enums import DNextsEnumWaveType

    payload: dict[str, dict[str, dict[str, str]]] = {}

    for wave_type_member, rule_path in find_enum_wave_type_rules():
        wave_type = DNextsEnumWaveType[wave_type_member].value
        merged_conditions: dict[str, dict[str, Any]] = {}

        base_rule_path = BASE_RULES_BY_WAVE_TYPE.get(wave_type)
        if base_rule_path is not None:
            merged_conditions.update(get_conditions(base_rule_path))

        merged_conditions.update(get_conditions(rule_path))
        payload[wave_type] = condition_messages_only(merged_conditions)

    return payload


def main() -> None:
    args = parse_args()
    ensure_import_path()

    output_path = args.output
    if not output_path.is_absolute():
        output_path = PROJECT_ROOT / output_path

    output_path.parent.mkdir(parents=True, exist_ok=True)
    payload = build_payload()
    output_path.write_text(
        json.dumps(payload, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    print(f"Generated {output_path}")


if __name__ == "__main__":
    main()
