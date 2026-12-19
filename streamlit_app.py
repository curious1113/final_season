import random
import uuid

import plotly.graph_objects as go
import streamlit as st


DIFFICULTIES = {
    "하": {
        "description": "쌓기나무의 모양을 차근차근 살펴보며 시작해요.",
        "size": 3,
        "height": 2,
        "condition_range": (2, 3),
        "complexity": "단순",
    },
    "중": {
        "description": "보이는 모습을 바탕으로 전체 모양을 생각해 봐요.",
        "size": 4,
        "height": 3,
        "condition_range": (4, 5),
        "complexity": "응용",
    },
    "상": {
        "description": "더 많은 단서를 모아 숨은 공간까지 추리해 봐요.",
        "size": 5,
        "height": 4,
        "condition_range": (6, 9),
        "complexity": "복합",
    },
}

CLIENT_NAMES = ["김하늘", "이도윤", "박서윤", "최지호", "정다은", "윤시우", "한유진", "오민준"]
BUILDING_PLACES = [
    "동네 도서관 앞에 둘 작은 쉼터",
    "학교 화단 곁에 세울 안내 조형물",
    "공원 산책길에 놓을 재미있는 조형물",
    "어린이 문화센터 입구를 꾸밀 장식 건축물",
    "동네 광장에 세울 만남의 표시탑",
    "놀이터 옆에 놓을 작은 전망대",
]
MODE_FREE = "free"
MODE_UNIQUE = "unique"
STAGE_FREE_BUILD = "1"
STAGE_UNIQUE_BUILD = "2"
STAGE_COMPLETE_FREE = "3"
SEARCH_NODE_LIMIT = 500000

STAGE1_DIFFICULTIES = {
    "하": {"size": 4, "height": 2, "occupied_height": None},
    "중": {"size": 5, "height": 3, "occupied_height": None},
    "상": {"size": 6, "height": 4, "occupied_height": None},
}


def create_structure(level, previous_structure=None):
    """난이도에 맞는 쌓기나무 구조를 만들고 관찰 정보를 계산한다."""
    settings = DIFFICULTIES[level]
    size = settings["size"]
    height_limit = settings["height"]
    if level == "하":
        while True:
            structure = [
                [random.randint(0, 2) for _ in range(size)]
                for _ in range(size)
            ]
            has_two_level = any(height == 2 for row in structure for height in row)
            is_new_structure = (
                not previous_structure
                or structure != previous_structure["heights"]
            )
            if has_two_level and is_new_structure:
                break
        return {
            "level": level,
            "size": size,
            "height_limit": height_limit,
            "actual_height": 2,
            "heights": structure,
            "observations": calculate_observations(structure),
        }

    minimum_actual_height = 1 if level == "하" else 2
    possible_heights = list(range(minimum_actual_height, height_limit + 1))
    if previous_structure and previous_structure["level"] == level:
        previous_height = previous_structure["actual_height"]
        if len(possible_heights) > 1:
            possible_heights.remove(previous_height)
    actual_height = random.choice(possible_heights)

    while True:
        structure = [
            [random.randint(0, actual_height) for _ in range(size)]
            for _ in range(size)
        ]
        has_requested_height = max(map(max, structure)) == actual_height
        is_new_structure = not previous_structure or structure != previous_structure["heights"]
        if has_requested_height and is_new_structure:
            break

    return {
        "level": level,
        "size": size,
        "height_limit": height_limit,
        "actual_height": actual_height,
        "heights": structure,
        "observations": calculate_observations(structure),
    }


def calculate_observations(structure):
    """구조물의 정면·측면·위쪽 관찰 정보와 블록 개수를 계산한다."""
    size = len(structure)
    return {
        "front": [max(structure[row][column] for row in range(size)) for column in range(size)],
        "side": [max(row) for row in structure],
        "top": [[int(height > 0) for height in row] for row in structure],
        "block_count": sum(sum(row) for row in structure),
    }


def meets_height_rule(building, level):
    """하 난이도는 최소 2층 1칸, 중·상도 적어도 2층 이상을 요구한다."""
    return max(map(max, building)) >= 2


def with_object_particle(noun):
    """명사의 마지막 글자에 맞는 목적격 조사를 붙인다."""
    last_character = ord(noun[-1]) - 0xAC00
    has_final_consonant = 0 <= last_character <= 11171 and last_character % 28 != 0
    return noun + ("을" if has_final_consonant else "를")


def create_issue(level, structure, previous_issue=None):
    """구조물과 모순되지 않는 의뢰 내용을 구성한다."""
    previous_name = previous_issue["client"] if previous_issue else None
    previous_place = previous_issue["place"] if previous_issue else None
    names = [name for name in CLIENT_NAMES if name != previous_name]
    places = [place for place in BUILDING_PLACES if place != previous_place]

    return {
        "client": random.choice(names),
        "place": random.choice(places),
        "level": level,
        "size": structure["size"],
        "height_limit": structure["height_limit"],
        "actual_height": structure["actual_height"],
        "observations": structure["observations"],
    }


def make_sum_condition(axis, index, total):
    if axis == "row":
        line_name = f"앞에서 {index + 1}번째 줄"
    else:
        line_name = f"왼쪽에서 {index + 1}번째 칸"
    return {
        "kind": f"{axis}_sum",
        "index": index,
        "value": total,
        "text": f"{line_name}에 쌓인 블록은 모두 {total}개입니다.",
    }


def make_cell_height_condition(row, column, height):
    return {
        "kind": "cell_height",
        "row": row,
        "column": column,
        "value": height,
        "text": (
            f"앞에서 {row + 1}번째 줄, 왼쪽에서 {column + 1}번째 칸은 "
            f"{height}층입니다."
        ),
    }


def make_empty_cell_condition(row, column):
    return {
        "kind": "cell_empty",
        "row": row,
        "column": column,
        "value": 0,
        "text": (
            f"앞에서 {row + 1}번째 줄, 왼쪽에서 {column + 1}번째 칸은 "
            "비어 있어야 해요."
        ),
    }


def make_occupied_cell_condition(row, column):
    return {
        "kind": "cell_occupied",
        "row": row,
        "column": column,
        "value": 1,
        "text": (
            f"앞에서 {row + 1}번째 줄, 왼쪽에서 {column + 1}번째 칸에는 "
            "블록이 있어야 해요."
        ),
    }


def make_row_no_height_condition(row, height):
    return {
        "kind": "row_no_height",
        "row": row,
        "value": height,
        "text": f"앞에서 {row + 1}번째 줄에는 {height}층짜리 블록이 없어야 해요.",
    }


def make_row_maximum_condition(row, height):
    return {
        "kind": "row_max_at_most",
        "index": row,
        "value": height,
        "text": f"앞에서 {row + 1}번째 줄의 높이는 최대 {height}층이에요.",
    }


def make_row_ends_equal_condition(row):
    return {
        "kind": "row_ends_equal",
        "index": row,
        "text": f"앞에서 {row + 1}번째 줄의 양쪽 끝 높이는 같아요.",
    }


def make_left_right_symmetric_condition():
    return {
        "kind": "left_right_symmetric",
        "text": "건축물의 왼쪽과 오른쪽 높이가 좌우로 거울처럼 같아요.",
    }


def make_highest_location_condition(location):
    labels = {
        "front": "가장 앞쪽 줄",
        "back": "가장 뒤쪽 줄",
    }
    return {
        "kind": "highest_location",
        "location": location,
        "text": f"가장 높은 블록은 {labels[location]}에 있어야 해요.",
    }


def make_block_count_condition(total):
    return {
        "kind": "block_count",
        "value": total,
        "text": f"전체 쌓기나무는 모두 {total}개를 사용해요.",
    }


def make_maximum_height_condition(height):
    return {
        "kind": "maximum_height",
        "value": height,
        "text": f"가장 높은 곳은 {height}층이에요.",
    }


def make_empty_area_condition():
    return {
        "kind": "has_empty",
        "text": (
            "위에서 보았을 때, 건축물 내부에 쌓기나무가 없는 칸이 하나 이상 있어야 "
            "해요. 그 칸의 앞, 뒤, 왼쪽, 오른쪽에는 쌓기나무가 있어야 해요."
        ),
    }


def evaluate_condition(building, condition):
    """언어 조건 하나를 건축물 배열에 대해 독립적으로 판정한다."""
    kind = condition["kind"]
    if kind == "row_sum":
        return sum(building[condition["index"]]) == condition["value"]
    if kind == "column_sum":
        column = condition["index"]
        return sum(row[column] for row in building) == condition["value"]
    if kind == "cell_height":
        return building[condition["row"]][condition["column"]] == condition["value"]
    if kind == "row_max_at_most":
        return max(building[condition["index"]]) <= condition["value"]
    if kind == "row_ends_equal":
        row = building[condition["index"]]
        return row[0] == row[-1]
    if kind == "cell_empty":
        return building[condition["row"]][condition["column"]] == 0
    if kind == "cell_occupied":
        return building[condition["row"]][condition["column"]] > 0
    if kind == "row_no_height":
        return condition["value"] not in building[condition["row"]]
    if kind == "left_right_symmetric":
        size = len(building)
        return all(
            building[row][column] == building[row][size - 1 - column]
            for row in range(size)
            for column in range(size)
        )
    if kind == "highest_location":
        highest = max(map(max, building))
        locations = [
            (row, column)
            for row in range(len(building))
            for column in range(len(building[row]))
            if building[row][column] == highest
        ]
        if condition["location"] == "front":
            return all(row == 0 for row, _ in locations)
        if condition["location"] == "back":
            return all(row == len(building) - 1 for row, _ in locations)
    if kind == "block_count":
        return sum(sum(row) for row in building) == condition["value"]
    if kind == "maximum_height":
        return max(map(max, building)) == condition["value"]
    if kind == "has_empty":
        size = len(building)
        for row in range(1, size - 1):
            for column in range(1, size - 1):
                if building[row][column] != 0:
                    continue
                if (
                    building[row - 1][column] > 0
                    and building[row + 1][column] > 0
                    and building[row][column - 1] > 0
                    and building[row][column + 1] > 0
                ):
                    return True
        return False
    raise ValueError(f"알 수 없는 건축 조건입니다: {kind}")


def count_matching_buildings(structure, conditions, node_limit=SEARCH_NODE_LIMIT):
    """관찰 도면과 조건을 만족하는 배열을 2개까지 탐색해 유일성을 판정한다."""
    size = structure["size"]
    height_limit = structure["height_limit"]
    observations = structure["observations"]
    top = observations["top"]
    row_sums = {}
    column_sums = {}
    fixed_cells = {}
    occupied_cells = set()

    for condition in conditions:
        if condition["kind"] == "row_sum":
            row_sums[condition["index"]] = condition["value"]
        elif condition["kind"] == "column_sum":
            column_sums[condition["index"]] = condition["value"]
        elif condition["kind"] == "cell_height":
            fixed_cells[(condition["row"], condition["column"])] = condition["value"]
        elif condition["kind"] == "cell_empty":
            fixed_cells[(condition["row"], condition["column"])] = 0
        elif condition["kind"] == "cell_occupied":
            occupied_cells.add((condition["row"], condition["column"]))

    building = [
        [0 if not top[row][column] else None for column in range(size)]
        for row in range(size)
    ]
    cells = []
    for row in range(size):
        for column in range(size):
            if not top[row][column]:
                continue
            maximum = min(
                height_limit,
                observations["front"][column],
                observations["side"][row],
            )
            if maximum < 1:
                return {"count": 0, "solutions": [], "complete": True, "nodes": 0}
            fixed = fixed_cells.get((row, column))
            if fixed is not None:
                if fixed < 0 or fixed > maximum:
                    return {"count": 0, "solutions": [], "complete": True, "nodes": 0}
                if fixed == 0:
                    building[row][column] = 0
                else:
                    building[row][column] = fixed
            else:
                cells.append((row, column, maximum))

    cells.sort(key=lambda cell: cell[2])
    solutions = []
    nodes = 0
    complete = True

    def constraints_can_still_match():
        for row in range(size):
            values = [building[row][column] for column in range(size)]
            target_max = observations["side"][row]
            assigned = [value for value in values if value is not None]
            open_cells = [
                (row, column, maximum)
                for cell_row, column, maximum in cells
                if cell_row == row and building[row][column] is None
            ]
            if assigned and max(assigned) > target_max:
                return False
            if not any(value == target_max for value in assigned) and not any(
                maximum >= target_max for _, _, maximum in open_cells
            ):
                return False
            if row in row_sums:
                current = sum(value for value in values if value is not None)
                if current > row_sums[row] or current + sum(
                    maximum for _, _, maximum in open_cells
                ) < row_sums[row]:
                    return False

        for column in range(size):
            values = [building[row][column] for row in range(size)]
            target_max = observations["front"][column]
            assigned = [value for value in values if value is not None]
            open_cells = [
                (row, column, maximum)
                for row, cell_column, maximum in cells
                if cell_column == column and building[row][column] is None
            ]
            if assigned and max(assigned) > target_max:
                return False
            if not any(value == target_max for value in assigned) and not any(
                maximum >= target_max for _, _, maximum in open_cells
            ):
                return False
            if column in column_sums:
                current = sum(value for value in values if value is not None)
                if current > column_sums[column] or current + sum(
                    maximum for _, _, maximum in open_cells
                ) < column_sums[column]:
                    return False

        unassigned = [
            maximum
            for row, column, maximum in cells
            if building[row][column] is None
        ]
        current_total = sum(
            height for row in building for height in row if height is not None
        )
        target_total = observations["block_count"]
        if (
            current_total > target_total
            or current_total + len(unassigned) > target_total
            or current_total + sum(unassigned) < target_total
        ):
            return False
        return True

    def search(cell_index):
        nonlocal nodes, complete
        if len(solutions) >= 2 or not complete:
            return
        nodes += 1
        if nodes > node_limit:
            complete = False
            return
        if not constraints_can_still_match():
            return
        if cell_index == len(cells):
            candidate = [row[:] for row in building]
            if (
                sum(map(sum, candidate)) == observations["block_count"]
                and calculate_observations(candidate) == observations
                and meets_height_rule(candidate, structure["level"])
                and all(
                    evaluate_condition(candidate, condition)
                    for condition in conditions
                )
            ):
                solutions.append(candidate)
            return

        row, column, maximum = cells[cell_index]
        for height in range(1, maximum + 1):
            building[row][column] = height
            search(cell_index + 1)
            if len(solutions) >= 2 or not complete:
                break
        building[row][column] = None

    search(0)
    return {
        "count": len(solutions),
        "solutions": solutions,
        "complete": complete,
        "nodes": nodes,
    }


def create_unique_conditions(structure):
    """생성된 도면과 조건으로 실제 유일해가 될 때까지 탐색해 확인한다."""
    building = structure["heights"]
    size = structure["size"]
    level = structure["level"]
    minimum, maximum = DIFFICULTIES[level]["condition_range"]
    conditions = []

    if level == "하":
        empty_cells = [
            (row, column)
            for row in range(size)
            for column in range(size)
            if building[row][column] == 0
        ]
        occupied_cells = [
            (row, column)
            for row in range(size)
            for column in range(size)
            if building[row][column] > 0
        ]
        if empty_cells:
            row, column = random.choice(empty_cells)
            conditions.append(make_empty_cell_condition(row, column))
        if occupied_cells:
            row, column = random.choice(occupied_cells)
            conditions.append(make_occupied_cell_condition(row, column))
        if len(occupied_cells) and len(conditions) < minimum:
            row, column = random.choice(occupied_cells)
            conditions.append(make_cell_height_condition(row, column, building[row][column]))

    elif level == "중":
        selected_rows = random.sample(range(size), k=min(2, size))
        selected_columns = random.sample(range(size), k=min(2, size))
        conditions.extend(
            make_sum_condition("row", row, sum(building[row]))
            for row in selected_rows
        )
        conditions.extend(
            make_sum_condition(
                "column", column, sum(building[row][column] for row in range(size))
            )
            for column in selected_columns
        )
        occupied_cells = [
            (row, column)
            for row in range(size)
            for column in range(size)
            if building[row][column] > 0
        ]
        if occupied_cells:
            row, column = random.choice(occupied_cells)
            conditions.append(make_cell_height_condition(row, column, building[row][column]))
        empty_cells = [
            (row, column)
            for row in range(size)
            for column in range(size)
            if building[row][column] == 0
        ]
        if empty_cells and len(conditions) < minimum:
            row, column = random.choice(empty_cells)
            conditions.append(make_empty_cell_condition(row, column))

    else:
        conditions.extend(
            make_sum_condition("row", row, sum(building[row]))
            for row in range(size)
        )
        conditions.extend(
            make_sum_condition(
                "column", column, sum(building[row][column] for row in range(size))
            )
            for column in range(size - 1)
        )

    # 관찰 도면과 조건이 여러 해를 만들면, 해당 해가 다른 위치를 설명하는 조건을 추가한다.
    fixed_conditions = set()
    all_cells = [
        (row, column)
        for row in range(size)
        for column in range(size)
    ]
    while len(conditions) < maximum:
        result = count_matching_buildings(structure, conditions)
        if result["complete"] and result["count"] == 1:
            break
        if not result["complete"]:
            raise RuntimeError("유일해 후보 탐색을 완료하지 못했습니다.")
        if result["count"] == 0:
            raise RuntimeError("생성한 조건과 관찰 도면이 서로 맞지 않습니다.")

        differing_cells = [
            cell
            for cell in all_cells
            if result["solutions"][0][cell[0]][cell[1]]
            != result["solutions"][1][cell[0]][cell[1]]
            and cell not in fixed_conditions
        ]
        if differing_cells:
            row, column = random.choice(differing_cells)
            fixed_conditions.add((row, column))
            conditions.append(
                make_cell_height_condition(row, column, building[row][column])
            )
        else:
            break

    result = count_matching_buildings(structure, conditions)
    if not result["complete"] or result["count"] != 1:
        raise RuntimeError("정확히 하나의 정답을 만들 수 있는 조건이 부족합니다.")

    # 최소화: 목표 범위의 최소 개수 이하로 줄이지 않으면서 불필요한 조건을 제거한다.
    remove_order = list(range(len(conditions)))
    random.shuffle(remove_order)
    for index in remove_order:
        if len(conditions) <= minimum:
            break
        candidate = [condition for i, condition in enumerate(conditions) if i != index]
        candidate_result = count_matching_buildings(structure, candidate)
        if candidate_result["complete"] and candidate_result["count"] == 1:
            conditions = candidate

    final_result = count_matching_buildings(structure, conditions)
    if not final_result["complete"] or final_result["count"] != 1:
        raise RuntimeError("조건 최소화 후 유일해 검증에 실패했습니다.")
    return conditions


def create_free_conditions(structure):
    building = structure["heights"]
    size = structure["size"]
    candidates = [
        make_sum_condition("row", row, sum(building[row]))
        for row in range(size)
    ] + [
        make_sum_condition(
            "column", column, sum(building[row][column] for row in range(size))
        )
        for column in range(size)
    ]
    for row in range(size):
        if building[row][0] == building[row][-1]:
            candidates.append(
                {
                    "kind": "row_ends_equal",
                    "index": row,
                    "text": f"앞에서 {row + 1}번째 줄의 양쪽 끝 높이는 같습니다.",
                }
            )
    random.shuffle(candidates)
    return candidates[: min(3, len(candidates))]


def create_stage_free_request(structure):
    """1단계 자유 건축: 필수 조건과 선택 보너스 조건을 분리해 만든다."""
    level = structure["level"]
    building = structure["heights"]
    size = structure["size"]
    observations = structure["observations"]
    required_count = 3 if level == "하" else 4 if level == "중" else 4

    required = [
        make_block_count_condition(observations["block_count"]),
        make_maximum_height_condition(structure["actual_height"]),
    ]

    occupied = [
        (row, column)
        for row in range(size)
        for column in range(size)
        if building[row][column] > 0
    ]
    empty = [
        (row, column)
        for row in range(size)
        for column in range(size)
        if building[row][column] == 0
    ]
    if empty:
        row, column = random.choice(empty)
        required.append(make_empty_cell_condition(row, column))
    elif occupied:
        row, column = random.choice(occupied)
        required.append(make_cell_height_condition(row, column, building[row][column]))

    if len(required) < required_count:
        selected_rows = random.sample(range(size), k=min(size, required_count - len(required)))
        for row in selected_rows:
            required.append(make_sum_condition("row", row, sum(building[row])))

    required = required[:required_count]
    bonus_candidates = []
    if empty:
        bonus_candidates.append(make_empty_area_condition())
    if level != "하" or size >= 3:
        row = random.randrange(size)
        bonus_candidates.append(make_row_ends_equal_condition(row))
    if occupied:
        row, column = random.choice(occupied)
        bonus_candidates.append(make_cell_height_condition(row, column, building[row][column]))

    random.shuffle(bonus_candidates)
    bonus = bonus_candidates[: (1 if level == "하" else 2)]
    return {"required": required, "bonus": bonus}


def validate_submission(building, issue):
    """도면 세 종류와 각 언어 조건을 숨은 정답 비교 없이 확인한다."""
    size = issue["size"]
    height_limit = issue["height_limit"]
    valid_shape = len(building) == size and all(len(row) == size for row in building)
    valid_heights = valid_shape and all(
        isinstance(height, int) and 0 <= height <= height_limit
        for row in building
        for height in row
    )
    if not valid_heights:
        return {
            "valid": False,
            "views": {
                "정면도": False,
                "측면도": False,
                "평면도": False,
                "전체 블록 수": False,
            },
            "conditions": [(condition["text"], False) for condition in issue["conditions"]],
            "height_rule": False,
            "message": f"각 칸에는 0부터 {height_limit}까지의 정수를 입력해 주세요.",
        }

    actual = calculate_observations(building)
    expected = issue["observations"]
    height_rule = meets_height_rule(building, issue["level"])
    view_results = {
        "정면도": actual["front"] == expected["front"],
        "측면도": actual["side"] == expected["side"],
        "평면도": actual["top"] == expected["top"],
        "전체 블록 수": actual["block_count"] == expected["block_count"],
    }
    condition_results = [
        (condition["text"], evaluate_condition(building, condition))
        for condition in issue["conditions"]
    ]
    passed = height_rule and all(view_results.values()) and all(
        result for _, result in condition_results
    )
    return {
        "valid": passed,
        "views": view_results,
        "height_rule": height_rule,
        "conditions": condition_results,
        "message": (
            "모든 도면, 높이 조건, 의뢰 조건을 만족했어요!"
            if passed
            else "아직 맞지 않는 도면이나 조건이 있어요."
        ),
    }


def validate_free_stage_submission(building, issue):
    """1단계 자유 건축: 기준 배열이 아니라 필수 조건만으로 성공을 판정한다."""
    size = issue["size"]
    height_limit = issue["height_limit"]
    valid_shape = len(building) == size and all(len(row) == size for row in building)
    valid_heights = valid_shape and all(
        isinstance(height, int) and 0 <= height <= height_limit
        for row in building
        for height in row
    )
    if not valid_heights:
        return {
            "valid": False,
            "required": [(condition["text"], False) for condition in issue["required_conditions"]],
            "bonus": [(condition["text"], False) for condition in issue["bonus_conditions"]],
            "height_rule": False,
            "message": f"각 칸에는 0부터 {height_limit}까지의 정수를 입력해 주세요.",
        }

    height_rule = meets_height_rule(building, issue["level"])
    required_results = [
        (condition["text"], evaluate_condition(building, condition))
        for condition in issue["required_conditions"]
    ]
    bonus_results = [
        (condition["text"], evaluate_condition(building, condition))
        for condition in issue["bonus_conditions"]
    ]
    passed = height_rule and all(result for _, result in required_results)
    return {
        "valid": passed,
        "required": required_results,
        "bonus": bonus_results,
        "height_rule": height_rule,
        "message": (
            "모든 필수 조건을 만족했어요!"
            if passed
            else "아직 맞지 않는 필수 조건이 있어요."
        ),
    }


def isometric_projection_signature(building):
    """사선 관찰에서 드러나는 앞면·오른쪽면·윗면 정보만으로 그림을 비교한다."""
    size = len(building)
    front = [max(building[row][column] for row in range(size)) for column in range(size)]
    right = [max(building[row][column] for column in range(size)) for row in range(size)]
    top = [[int(height > 0) for height in row] for row in building]
    visible_top = [
        (row, column, building[row][column])
        for row in range(size)
        for column in range(size)
        if building[row][column] > 0
        and (
            row == size - 1
            or column == size - 1
            or building[row + 1][column] < building[row][column]
            or building[row][column + 1] < building[row][column]
        )
    ]
    return {
        "front": tuple(front),
        "right": tuple(right),
        "top": tuple(tuple(row) for row in top),
        "visible_top": tuple(visible_top),
    }


def count_stage1_drawing_alternatives(answer, node_limit=200000):
    """사선 그림과 같은 시각 정보를 만드는 다른 높이 배열을 찾는다."""
    size = len(answer)
    maximum = max(map(max, answer))
    target_signature = isometric_projection_signature(answer)
    alternatives = []
    nodes = 0
    complete = True

    if size == 4:
        import itertools
        for heights in itertools.product((0, 2), repeat=size * size):
            candidate = [
                list(heights[row * size:(row + 1) * size])
                for row in range(size)
            ]
            if max(map(max, candidate)) == 2 and candidate != answer:
                if isometric_projection_signature(candidate) == target_signature:
                    alternatives.append(candidate)
                    break
            nodes += 1
            if nodes >= node_limit:
                complete = False
                break
    else:
        rng = random.Random(100000 + size * 1000)
        for _ in range(node_limit):
            candidate = [
                [
                    0 if rng.random() < 0.12 else rng.randint(1, maximum)
                    for _ in range(size)
                ]
                for _ in range(size)
            ]
            if candidate != answer and max(map(max, candidate)) == maximum:
                if isometric_projection_signature(candidate) == target_signature:
                    alternatives.append(candidate)
                    break
            nodes += 1

    return {
        "count": len(alternatives),
        "alternatives": alternatives,
        "complete": complete,
        "nodes": nodes,
    }


def create_stage1_drawing_issue(level, previous_issue=None):
    """도면 연습하기 전용 정답 구조와 유일한 사선 그림을 생성한다."""
    settings = STAGE1_DIFFICULTIES[level]
    size = settings["size"]
    maximum = settings["height"]

    for attempt in range(120):
        building = [[0 for _ in range(size)] for _ in range(size)]
        if level == "하":
            for row in range(size):
                for column in range(size):
                    if random.random() < 0.68:
                        building[row][column] = random.choice((1, 2))
            occupied = [
                value
                for row in building
                for value in row
                if value > 0
            ]
            if len(occupied) < 4:
                continue
            if set(occupied) != {1, 2}:
                continue
        elif level == "중":
            for row in range(size):
                for column in range(size):
                    building[row][column] = random.randint(1, 3)
                    if random.random() < 0.12:
                        building[row][column] = 0
            if set(value for row in building for value in row) - {0} != {1, 2, 3}:
                continue
            if max(map(max, building)) != 3:
                continue
        else:
            for row in range(size):
                for column in range(size):
                    building[row][column] = random.randint(1, 4)
                    if random.random() < 0.10:
                        building[row][column] = 0
            used = set(value for row in building for value in row) - {0}
            if not used or 4 not in used:
                continue
            if 1 not in used or 2 not in used or 3 not in used:
                continue

        if previous_issue and building == previous_issue.get("answer"):
            continue

        structure = {
            "level": level,
            "size": size,
            "height_limit": maximum,
            "actual_height": maximum,
            "heights": building,
            "observations": calculate_observations(building),
        }
        alternatives = count_stage1_drawing_alternatives(
            building,
            node_limit=65536 if level == "하" else 500,
        )
        if alternatives["count"] == 0:
            return {
                "activity_type": "drawing",
                "level": level,
                "size": size,
                "height_limit": maximum,
                "answer": building,
                "answer_observations": structure["observations"],
                "drawing_signature": isometric_projection_signature(building),
                "observations": structure["observations"],
            }

    raise RuntimeError("유일한 사선 도면 문제를 생성하지 못했습니다.")


def validate_stage1_drawing(building, issue):
    """도면 연습하기는 모든 칸의 높이가 정답 배열과 정확히 같은지만 검증한다."""
    answer = issue["answer"]
    size = issue["size"]
    mismatches = []
    if len(building) != size or any(len(row) != size for row in building):
        return {
            "valid": False,
            "mismatches": [],
            "message": "격자 크기가 의뢰와 같지 않아요.",
        }
    for row in range(size):
        for column in range(size):
            if building[row][column] != answer[row][column]:
                mismatches.append((row, column, answer[row][column], building[row][column]))
    return {
        "valid": len(mismatches) == 0,
        "mismatches": mismatches,
        "message": "모든 칸의 높이를 정확히 맞혔어요!" if not mismatches else "빨간 칸의 높이를 다시 확인해 주세요.",
    }


def receive_new_issue(level):
    """새 의뢰 버튼을 누른 경우에만 새 구조물과 의뢰를 저장한다."""
    previous_issue = st.session_state.get("current_issue")
    previous_structure = st.session_state.get("answer_structure")
    mode = st.session_state.get("selected_mode", MODE_FREE)
    structure = None
    issue = None

    for attempt in range(40):
        if mode == MODE_UNIQUE:
            structure = create_structure(level, previous_structure)
            issue = create_issue(level, structure, previous_issue)
            issue["mode"] = mode
            try:
                issue["conditions"] = create_unique_conditions(structure)
                break
            except RuntimeError:
                previous_structure = structure
                continue
        else:
            try:
                issue = create_stage1_drawing_issue(level, previous_issue)
                issue["mode"] = mode
                issue["client"] = random.choice(CLIENT_NAMES)
                issue["place"] = random.choice(BUILDING_PLACES)
                issue["required_conditions"] = []
                issue["bonus_conditions"] = []
                issue["conditions"] = []
                structure = {
                    "level": level,
                    "size": issue["size"],
                    "height_limit": issue["height_limit"],
                    "actual_height": issue["actual_height"] if "actual_height" in issue else max(map(max, issue["answer"])),
                    "heights": issue["answer"],
                    "observations": issue["observations"],
                }
                break
            except RuntimeError:
                continue
    else:
        raise RuntimeError("유일한 정답을 가진 의뢰를 생성하지 못했습니다.")

    issue["mode"] = mode
    issue["request_id"] = uuid.uuid4().hex
    st.session_state.answer_structure = structure
    st.session_state.current_issue = issue
    st.session_state.user_building = [
        [0 for _ in range(structure["size"])]
        for _ in range(structure["size"])
    ]
    st.session_state.user_building_request_id = issue["request_id"]
    st.session_state.validation_result = None
    st.session_state.request_panel_open = False
    st.session_state.request_popup_open = False
    st.session_state.request_checklist = {}


def choose_mode(mode):
    if mode == MODE_UNIQUE and STAGE_FREE_BUILD not in st.session_state.get("completed_stages", []):
        st.session_state.stage_access_message = "도면 연습하기에서 한 문제 이상 성공하면 2단계에 들어갈 수 있어요."
        st.session_state.screen = "home"
        return
    st.session_state.selected_mode = mode
    st.session_state.current_stage = (
        STAGE_FREE_BUILD if mode == MODE_FREE else STAGE_UNIQUE_BUILD
    )
    st.session_state.stage_access_message = None
    st.session_state.screen = "difficulty"


def enter_stage_three():
    completed = set(st.session_state.get("completed_stages", []))
    if not st.session_state.get("admin_authenticated", False):
        if STAGE_FREE_BUILD not in completed or STAGE_UNIQUE_BUILD not in completed:
            st.session_state.stage_access_message = "1단계와 2단계를 각각 한 문제 이상 성공해야 3단계에 들어갈 수 있어요."
            st.session_state.screen = "home"
            return
    st.session_state.current_stage = STAGE_COMPLETE_FREE
    st.session_state.stage_access_message = None
    st.session_state.screen = "stage3"


def verify_admin_password(password):
    """secrets에 설정된 비밀번호와만 비교하고 기본 비밀번호를 두지 않는다."""
    try:
        if "admin" in st.secrets:
            configured = st.secrets["admin"].get("password")
        else:
            configured = st.secrets.get("admin_password")
    except Exception:
        configured = None
    if not isinstance(configured, str) or not configured:
        st.session_state.admin_error = "관리자 비밀번호가 설정되지 않았어요."
        return
    if password == configured:
        st.session_state.admin_authenticated = True
        st.session_state.admin_error = None
        enter_stage_three()
    else:
        st.session_state.admin_authenticated = False
        st.session_state.admin_error = "비밀번호가 올바르지 않아요."


def toggle_admin_login():
    st.session_state.admin_login_open = not st.session_state.get("admin_login_open", False)


def logout_admin():
    st.session_state.admin_authenticated = False
    st.session_state.admin_login_open = False
    st.session_state.admin_error = None
    st.session_state.screen = "home"


def submit_stage3_artwork():
    st.session_state.stage3_submitted = True


def open_stage3_reset_dialog():
    st.session_state.stage3_reset_confirm_open = True


def close_stage3_reset_dialog():
    st.session_state.stage3_reset_confirm_open = False


def confirm_stage3_reset():
    st.session_state.stage3_building = [[0] * 8 for _ in range(8)]
    st.session_state.stage3_submitted = False
    st.session_state.stage3_reset_confirm_open = False
    st.session_state.reset_3d_camera = uuid.uuid4().hex


@st.dialog("블록 초기화", width="small", dismissible=True)
def render_stage3_reset_dialog():
    st.markdown(
        '<div style="font-size:1.08rem;font-weight:700;color:#20332a;">'
        '정말 모든 블록을 삭제하고 격자와 3D 미리 보기의 숫자를 0으로 초기화할까요?'
        '</div>',
        unsafe_allow_html=True,
    )
    yes_column, no_column = st.columns(2)
    with yes_column:
        st.button(
            "예",
            type="primary",
            use_container_width=True,
            on_click=confirm_stage3_reset,
            key="confirm_stage3_reset",
        )
    with no_column:
        st.button(
            "아니오",
            use_container_width=True,
            on_click=close_stage3_reset_dialog,
            key="cancel_stage3_reset",
        )


def choose_difficulty():
    st.session_state.selected_difficulty = st.session_state.difficulty_choice
    receive_new_issue(st.session_state.selected_difficulty)
    st.session_state.screen = "request"


def increment_building_cell(request_id, row, column, height_limit):
    if st.session_state.get("user_building_request_id") != request_id:
        return
    building = [values[:] for values in st.session_state.user_building]
    building[row][column] = (building[row][column] + 1) % (height_limit + 1)
    st.session_state.user_building = building
    st.session_state.validation_result = None


def increment_stage3_cell(row, column):
    building = [values[:] for values in st.session_state.stage3_building]
    building[row][column] = (building[row][column] + 1) % 9
    st.session_state.stage3_building = building


def receive_next_issue(level):
    receive_new_issue(level)
    st.session_state.screen = "request"


def submit_building():
    issue = st.session_state.current_issue
    building = st.session_state.user_building
    if issue.get("activity_type") == "drawing":
        st.session_state.validation_result = validate_stage1_drawing(
            building, issue
        )
    elif issue["mode"] == MODE_FREE:
        st.session_state.validation_result = validate_free_stage_submission(
            building, issue
        )
    else:
        st.session_state.validation_result = validate_submission(building, issue)
    if st.session_state.validation_result["valid"]:
        completed = set(st.session_state.get("completed_stages", []))
        completed.add(
            STAGE_FREE_BUILD
            if issue["mode"] == MODE_FREE
            else STAGE_UNIQUE_BUILD
        )
        st.session_state.completed_stages = sorted(completed)
    st.session_state.screen = "result"


def return_to_design():
    st.session_state.validation_result = None
    st.session_state.screen = "design"


def reset_to_home():
    st.session_state.screen = "home"
    st.session_state.selected_mode = MODE_FREE
    st.session_state.selected_difficulty = "하"
    st.session_state.current_stage = STAGE_FREE_BUILD
    # 처음으로와 다시 도전하기에서는 완료 기록을 지우지 않는다.
    st.session_state.answer_structure = None
    st.session_state.current_issue = None
    st.session_state.user_building = []
    st.session_state.user_building_request_id = None
    st.session_state.validation_result = None
    st.session_state.request_panel_open = False
    st.session_state.request_popup_open = False
    st.session_state.request_checklist = {}
    st.session_state.stage_access_message = None
    st.session_state.reset_3d_camera = uuid.uuid4().hex


def retry_current_issue():
    level = st.session_state.selected_difficulty
    receive_new_issue(level)
    st.session_state.screen = "request"


def go_to_stage_two_difficulty():
    if STAGE_FREE_BUILD not in st.session_state.get("completed_stages", []):
        st.session_state.stage_access_message = "도면 연습하기에서 한 문제 이상 성공하면 2단계로 이동할 수 있어요."
        st.session_state.screen = "result"
        return
    st.session_state.selected_mode = MODE_UNIQUE
    st.session_state.current_stage = STAGE_UNIQUE_BUILD
    st.session_state.stage_access_message = None
    st.session_state.screen = "difficulty"


def add_page_styles():
    st.markdown(
        """
        <style>
        .stApp {
            background:
                radial-gradient(circle at 8% 2%, rgba(245, 196, 94, .13), transparent 25rem),
                #f6f7f4;
            color: #23332f;
        }
        .block-container {
            max-width: 1120px;
            padding-top: 2rem;
            padding-bottom: 3rem;
        }
        h1, h2, h3, [data-testid="stMarkdownContainer"] {
            font-family: "Noto Sans KR", "Malgun Gothic", sans-serif;
        }
        h1, h2, h3 {
            color: #203b35;
        }
        .brand {
            display: flex;
            align-items: center;
            gap: .75rem;
            margin-bottom: 1.5rem;
        }
        .brand-mark {
            display: grid;
            place-items: center;
            width: 2.8rem;
            height: 2.8rem;
            border-radius: .9rem;
            background: #dcebe1;
            font-size: 1.5rem;
        }
        .brand-name {
            color: #203b35;
            font-family: "Noto Sans KR", "Malgun Gothic", sans-serif;
            font-size: 1.15rem;
        }
        .brand-caption {
            color: #71817b;
            font-size: .82rem;
        }
        .hero {
            position: relative;
            overflow: hidden;
            padding: clamp(2rem, 6vw, 4.5rem);
            border: 1px solid #e6e9e1;
            border-radius: 1.5rem;
            background:
                linear-gradient(115deg, rgba(255,255,255,.97) 0%, rgba(255,255,255,.92) 58%, rgba(226,239,228,.8) 100%);
            box-shadow: 0 16px 42px rgba(39, 62, 53, .07);
        }
        .eyebrow {
            display: inline-block;
            padding: .38rem .75rem;
            border-radius: 99px;
            background: #edf4ed;
            color: #4a705e;
            font-size: .86rem;
            font-weight: 700;
        }
        .hero h1 {
            max-width: 680px;
            margin: 1rem 0 .75rem;
            font-family: "Noto Sans KR", "Malgun Gothic", sans-serif;
            font-size: clamp(2.2rem, 6vw, 3.65rem);
            line-height: 1.2;
            letter-spacing: -.03em;
        }
        .hero-copy {
            max-width: 630px;
            color: #586a63;
            font-size: 1.12rem;
            line-height: 1.8;
        }
        .hero-art {
            position: absolute;
            right: 6%;
            bottom: 8%;
            color: rgba(57, 111, 84, .12);
            font-size: clamp(7rem, 18vw, 13rem);
            line-height: 1;
            pointer-events: none;
        }
        .info-card, .difficulty-card, .workspace-card {
            height: 100%;
            padding: 1.25rem;
            border: 1px solid #e5e9e2;
            border-radius: 1rem;
            background: rgba(255,255,255,.86);
        }
        .info-icon {
            margin-bottom: .65rem;
            font-size: 1.65rem;
        }
        .info-title, .difficulty-title {
            margin-bottom: .4rem;
            color: #29473d;
            font-family: "Noto Sans KR", "Malgun Gothic", sans-serif;
            font-size: 1.12rem;
        }
        .info-copy, .difficulty-copy {
            color: #64736d;
            font-size: .94rem;
            line-height: 1.65;
        }
        .section-kicker {
            margin: .2rem 0 .45rem;
            color: #6d8076;
            font-size: .9rem;
            font-weight: 700;
        }
        .section-title {
            margin: 0 0 .45rem;
            font-family: 'Jua', sans-serif;
            font-size: 1.85rem;
        }
        .muted-copy {
            margin-bottom: 1.5rem;
            color: #687870;
            line-height: 1.7;
        }
        .difficulty-card {
            min-height: 175px;
            margin-bottom: .65rem;
        }
        .difficulty-level {
            display: inline-block;
            margin-bottom: .75rem;
            padding: .25rem .65rem;
            border-radius: .5rem;
            background: #f3edda;
            color: #896b29;
            font-size: .84rem;
            font-weight: 700;
        }
        .workspace-card {
            min-height: 260px;
        }
        .blueprint {
            height: 190px;
            margin-top: 1rem;
            border: 1px solid #cfddd2;
            border-radius: .8rem;
            background-color: #f4f8f3;
            background-image:
                linear-gradient(rgba(89, 128, 104, .17) 1px, transparent 1px),
                linear-gradient(90deg, rgba(89, 128, 104, .17) 1px, transparent 1px);
            background-size: 26px 26px;
        }
        .preview {
            display: grid;
            min-height: 190px;
            margin-top: 1rem;
            place-items: center;
            border: 1px dashed #cbd7ce;
            border-radius: .8rem;
            background: linear-gradient(145deg, #f8faf7, #edf3ee);
            color: #73847a;
            text-align: center;
        }
        .preview-icon {
            display: block;
            margin-bottom: .5rem;
            font-size: 2.5rem;
        }
        .request-note {
            padding: 1rem 1.1rem;
            border-left: 4px solid #e5bd5b;
            border-radius: .25rem .75rem .75rem .25rem;
            background: #fffaf0;
            color: #665a3e;
            font-size: 1.05rem;
            line-height: 1.6;
        }
        .identity-card, .condition-card {
            height: 100%;
            padding: 1rem 1.1rem;
            border: 1px solid #e5e9e2;
            border-radius: .9rem;
            background: rgba(255,255,255,.9);
        }
        .identity-label, .condition-label {
            margin-bottom: .35rem;
            color: #71817b;
            font-size: .9rem;
        }
        .identity-value {
            color: #29473d;
            font-size: 1.2rem;
            font-weight: 700;
        }
        .condition-value {
            color: #29473d;
            font-size: 1.35rem;
            font-weight: 700;
        }
        .observation-help {
            margin-bottom: .65rem;
            color: #687870;
            line-height: 1.6;
        }
        .design-blueprint {
            height: 360px;
            background-size: 32px 32px;
        }
        .design-preview {
            min-height: 360px;
        }
        .unknown-model {
            display: grid;
            width: 168px;
            height: 168px;
            margin: .5rem auto;
            place-items: center;
            border: 1px solid #d5ded7;
            border-radius: 0;
            background: linear-gradient(145deg, #e6ece7, #dce5de);
            box-shadow: 0 12px 28px rgba(39, 62, 53, .12);
            color: #527362;
            font-size: 4rem;
            font-weight: 700;
            filter: blur(1px);
        }
        .unknown-caption {
            color: #71817b;
            text-align: center;
        }
        .direction-arrow {
            margin: .35rem 0;
            color: #527362;
            font-size: 1rem;
            font-weight: 700;
            text-align: center;
        }
        .condition-list {
            padding: 1rem 1.3rem;
            border: 1px solid #e5e9e2;
            border-radius: 1rem;
            background: rgba(255,255,255,.9);
            font-size: 1.02rem;
            line-height: 1.9;
        }
        .editor-caption {
            color: #71817b;
            font-size: .82rem;
            text-align: center;
        }
        .request-panel {
            margin: 0 0 1.25rem;
            border: 1px solid #dce5de;
            border-radius: 1rem;
            background: rgba(255, 255, 255, .92);
            box-shadow: 0 8px 20px rgba(39, 62, 53, .06);
            overflow: hidden;
        }
        .request-panel-header {
            display: flex;
            align-items: center;
            gap: .85rem;
            padding: .9rem 1rem;
        }
        .client-avatar {
            display: grid;
            flex: 0 0 3.2rem;
            width: 3.2rem;
            height: 3.2rem;
            place-items: center;
            border: 2px solid #d9e5dc;
            border-radius: 50%;
            background: #edf4ed;
            font-size: 1.9rem;
        }
        .request-panel-title {
            color: #29473d;
            font-size: 1.05rem;
            font-weight: 700;
        }
        .request-panel-summary {
            margin-top: .15rem;
            color: #71817b;
            font-size: .88rem;
        }
        .request-panel-body {
            padding: 0 1rem 1rem;
            border-top: 1px solid #edf1ed;
        }
        .request-dialog-card {
            padding: .9rem;
            border: 1px solid #e1e8e3;
            border-radius: .75rem;
            background: #f8faf7;
        }
        .building-grid div.stButton {
            display: flex;
            justify-content: center;
        }
        .building-grid div.stButton > button {
            width: 3.5rem;
            height: 3.5rem;
            padding: 0;
            border: 2px solid #90a79a;
            border-radius: .55rem;
            background: #fffdf7 !important;
            color: #111111 !important;
            -webkit-text-fill-color: #111111 !important;
            font-size: 1.15rem;
            font-weight: 700;
            line-height: 1;
        }
        .building-grid div.stButton > button *,
        .st-key-building_grid div.stButton > button *,
        [key*="cell_"] button *,
        [key*="stage3_cell_"] button * {
            color: #111111 !important;
            -webkit-text-fill-color: #111111 !important;
        }
        .st-key-building_grid div.stButton > button,
        [data-testid="stButton"] button {
            background: #fffdf7 !important;
            color: #111111 !important;
            -webkit-text-fill-color: #111111 !important;
        }
        [data-testid="stButton"]:has(button[kind="primary"]) button,
        [data-testid="stButton"] button[kind="primary"] {
            background: #32644f !important;
            color: #ffffff !important;
            -webkit-text-fill-color: #ffffff !important;
        }
        .building-grid div.stButton > button:hover {
            border-color: #32644f;
            color: #111111 !important;
            background: #e8f1ea !important;
        }
        .grid-direction {
            color: #527362;
            font-weight: 700;
            text-align: center;
        }
        .grid-axis-label {
            color: #71817b;
            font-size: .78rem;
            text-align: center;
        }
        .stage-next-message {
            margin: 1.2rem 0 .75rem;
            padding: .9rem 1rem;
            border: 2px solid #4f8a67;
            border-radius: .8rem;
            background: #edf7ef;
            color: #1f6a45;
            font-size: 1.15rem;
            font-weight: 800;
            text-align: center;
        }
        .stage3-shape-note {
            margin: .55rem 0 0;
            color: #1f6a45;
            font-size: 1rem;
            font-weight: 800;
            line-height: 1.55;
            text-align: left;
        }
        [data-testid="stTextInput"] label,
        [data-testid="stTextArea"] label {
            color: #111111 !important;
            -webkit-text-fill-color: #111111 !important;
            font-size: 1.05rem;
            font-weight: 800;
        }
        [data-testid="stTextInput"] input,
        [data-testid="stTextArea"] textarea {
            background: #dfe8e2 !important;
            color: #20332a !important;
            -webkit-text-fill-color: #20332a !important;
            border: 1px solid #b4c3b8 !important;
            border-radius: .65rem;
        }
        [data-testid="stTextInput"] input:focus,
        [data-testid="stTextArea"] textarea:focus {
            border: 2px solid #32644f !important;
            background: #e8efe9 !important;
            color: #20332a !important;
            -webkit-text-fill-color: #20332a !important;
        }
        [data-testid="stTextInput"] input {
            height: 3.25rem;
        }
        div.stButton > button {
            min-height: 2.8rem;
            border: 1px solid #aebcb4;
            border-radius: .75rem;
            background: #edf1ed;
            color: #203b35 !important;
            font-weight: 700;
            box-shadow: 0 2px 8px rgba(35, 51, 47, .08);
        }
        div.stButton > button:hover {
            border-color: #32644f;
            background: #dde7df;
            color: #203b35 !important;
        }
        div.stButton > button:focus-visible,
        div.stButton > button:active {
            outline: 3px solid rgba(50, 100, 79, .24);
            outline-offset: 2px;
            color: #203b35 !important;
        }
        div.stButton > button:disabled {
            border-color: #d4dad6;
            background: #eef0ee;
            color: #8a948f !important;
            box-shadow: none;
            cursor: not-allowed;
        }
        div.stButton > button[kind="primary"] {
            border: 0;
            background: #32644f;
            color: #ffffff !important;
        }
        div.stButton > button[kind="primary"]:hover {
            background: #244f3d;
            color: #ffffff !important;
        }
        div.stButton > button[kind="primary"]:focus-visible,
        div.stButton > button[kind="primary"]:active {
            color: #ffffff !important;
            outline-color: rgba(36, 79, 61, .35);
        }
        [data-testid="stRadio"] label {
            font-weight: 700;
            color: #111111 !important;
            -webkit-text-fill-color: #111111 !important;
            font-size: 1.08rem;
        }
        [data-testid="stRadio"] > div {
            gap: .65rem;
        }
        [data-testid="stRadio"] [role="radio"] {
            width: 1.35rem;
            height: 1.35rem;
            min-width: 1.35rem;
            min-height: 1.35rem;
            border: 2px solid #4f6659 !important;
            background: #ffffff !important;
            opacity: 1 !important;
        }
        [data-testid="stRadio"] [role="radio"][aria-checked="true"] {
            border: 2px solid #32644f !important;
            background: #32644f !important;
            box-shadow: inset 0 0 0 3px #ffffff;
            opacity: 1 !important;
        }
        [data-testid="stRadio"] [role="radiogroup"] label {
            margin: 0;
            padding: .65rem .9rem;
            border: 1px solid #aebcb4;
            border-radius: .75rem;
            background: #fffdf7;
            color: #111111 !important;
            -webkit-text-fill-color: #111111 !important;
            cursor: pointer;
        }
        [data-testid="stRadio"] [role="radiogroup"] label:has([aria-checked="true"]) {
            border: 2px solid #32644f;
            background: #e8f1ea;
            color: #111111 !important;
            -webkit-text-fill-color: #111111 !important;
        }
        [data-testid="stCheckbox"] {
            min-height: 2.8rem;
            padding: .35rem .55rem;
            border: 1px solid #dfe7e1;
            border-radius: .65rem;
            background: #f8faf7;
        }
        [data-testid="stCheckbox"] label {
            width: 100%;
            min-height: 2.2rem;
            align-items: center;
            color: #29473d;
            font-size: 1rem;
            cursor: pointer;
        }
        [data-testid="stMetric"] label,
        [data-testid="stMetricLabel"] {
            color: #000000 !important;
            font-size: 1.12rem;
            font-weight: 800;
        }
        [data-testid="stMetricValue"],
        [data-testid="stMetricValue"] * {
            color: #000000 !important;
            font-weight: 800;
        }
        @media (max-width: 700px) {
            .hero-art { right: 3%; bottom: 2%; opacity: .45; }
            .hero { padding: 2rem 1.4rem; }
        }
        </style>
        """,
        unsafe_allow_html=True,
    )


def go_to(screen):
    st.session_state.screen = screen


def render_brand():
    st.markdown(
        """
        <div class="brand">
            <div class="brand-mark">📐</div>
            <div>
                <div class="brand-name">공간 추론 건축소</div>
                <div class="brand-caption">어린이 건축가를 위한 설계 스튜디오</div>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_home():
    render_brand()
    st.markdown(
        """
        <section class="hero">
            <span class="eyebrow">오늘의 역할 · 꼬마 건축가</span>
            <h1>공간 추론<br>건축소</h1>
            <div class="hero-copy">
                보이지 않는 공간을 추론하고,<br>
                의뢰된 건축물을 완성해 보세요!
            </div>
            <div class="hero-art">⌂</div>
        </section>
        """,
        unsafe_allow_html=True,
    )
    st.write("")
    st.markdown(
        "### 🏢 건축사무소에 오신 걸 환영해요!",
        help="여러분은 의뢰인의 부탁을 듣고 쌓기나무 건축물을 설계하는 건축 담당자예요.",
    )
    st.markdown(
        "의뢰인이 알려 주는 단서를 살펴보고, 머릿속으로 입체 모양을 그려 보세요. "
        "차근차근 생각하면 멋진 건축물을 완성할 수 있어요."
    )
    with st.container():
        left, middle, right = st.columns(3)
        cards = [
            (left, "📝", "의뢰 확인", "의뢰인이 원하는 건축물의 단서를 살펴봐요."),
            (middle, "🧠", "공간 추리", "보이는 모습으로 숨은 모양을 생각해요."),
            (right, "🏗️", "설계 시작", "정리한 정보로 건축가의 도전을 시작해요."),
        ]
        for column, icon, title, copy in cards:
            with column:
                st.markdown(
                    f"""
                    <div class="info-card">
                        <div class="info-icon">{icon}</div>
                        <div class="info-title">{title}</div>
                        <div class="info-copy">{copy}</div>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )
    st.write("")
    st.markdown("### 🧭 3단계 건축 프로그램")
    completed = set(st.session_state.get("completed_stages", []))
    stage1_done = STAGE_FREE_BUILD in completed
    stage2_done = STAGE_UNIQUE_BUILD in completed
    stage3_unlocked = stage1_done and stage2_done
    access_message = st.session_state.get("stage_access_message")
    if access_message:
        st.info(access_message)
    free_column, unique_column, locked_column = st.columns(3)
    with free_column:
        status = "완료" if stage1_done else "이용 가능"
        st.markdown(
            '<div class="info-card"><div class="info-title">1단계 도면 연습하기</div>'
            f'<div class="info-copy">상태: {status}<br>사선 그림을 보고 쌓기나무의 높이를 격자에 표현해요.</div></div>',
            unsafe_allow_html=True,
        )
        st.button(
            "도면 연습하기 시작  →" if not stage1_done else "도면 연습하기 다시 이용  →",
            use_container_width=True,
            on_click=choose_mode,
            args=(MODE_FREE,),
            key="choose_free_mode",
        )
    with unique_column:
        status = "완료" if stage2_done else "이용 가능" if stage1_done else "잠금 상태"
        lock_reason = "" if stage1_done else "<br>1단계에서 한 문제 이상 성공하면 이용할 수 있어요."
        st.markdown(
            '<div class="info-card"><div class="info-title">2단계 조건 건축</div>'
            f'<div class="info-copy">상태: {status}{lock_reason}<br>도면과 조건을 분석해 정답이 하나뿐인 건축물을 찾아요.</div></div>',
            unsafe_allow_html=True,
        )
        st.button(
            "2단계 조건 건축 시작  →" if stage1_done else "잠금 해제 대기",
            type="primary",
            use_container_width=True,
            on_click=choose_mode,
            args=(MODE_UNIQUE,),
            key="choose_unique_mode",
            disabled=not stage1_done,
        )
    with locked_column:
        status = "이용 가능" if stage3_unlocked else "잠금 상태"
        lock_reason = "" if stage3_unlocked else "<br>1단계와 2단계에서 각각 한 문제 이상 성공해야 이용할 수 있어요."
        st.markdown(
            '<div class="info-card"><div class="info-title">3단계 완전 자유 건축</div>'
            f'<div class="info-copy">상태: {status}{lock_reason}<br>완전 자유 건축과 발표 준비를 하는 심화 단계예요.</div></div>',
            unsafe_allow_html=True,
        )
        st.button(
            "3단계 열기  →" if stage3_unlocked else "잠금 해제 대기",
            use_container_width=True,
            on_click=enter_stage_three,
            key="stage_complete_locked",
            disabled=not stage3_unlocked,
        )

    st.write("")
    admin_left, admin_right = st.columns([1, 4])
    with admin_left:
        st.button(
            "관리자 전환",
            use_container_width=True,
            on_click=toggle_admin_login,
            key="toggle_admin_login",
        )
    with admin_right:
        if st.session_state.get("admin_login_open", False):
            password_columns = st.columns([3, 1])
            with password_columns[0]:
                password = st.text_input(
                    "관리자 비밀번호",
                    type="password",
                    key="admin_password_input",
                )
            with password_columns[1]:
                st.write("")
                st.button(
                    "확인",
                    type="primary",
                    use_container_width=True,
                    on_click=verify_admin_password,
                    args=(password,),
                    key="verify_admin_password",
                )
            if st.session_state.get("admin_error"):
                st.error(st.session_state.admin_error)


def render_difficulty():
    render_brand()
    st.markdown('<div class="section-kicker">STEP 01 · 도전 준비</div>', unsafe_allow_html=True)
    st.markdown('<div class="section-title">어떤 의뢰에 도전해 볼까요?</div>', unsafe_allow_html=True)
    stage_name = "2단계 조건 건축" if st.session_state.get("selected_mode") == MODE_UNIQUE else "1단계 도면 연습하기"
    st.markdown(
        f'<div class="muted-copy">{stage_name}에서 도전할 난이도를 골라 주세요.</div>',
        unsafe_allow_html=True,
    )
    columns = st.columns(3)
    is_drawing_stage = st.session_state.get("selected_mode") == MODE_FREE
    level_settings = STAGE1_DIFFICULTIES if is_drawing_stage else DIFFICULTIES
    for column, (level, settings) in zip(columns, level_settings.items()):
        if is_drawing_stage:
            detail = (
                "점유 칸은 1층 또는 2층이에요."
                if level == "하"
                else "1~3층을 관찰해요."
                if level == "중"
                else "1~4층과 가려진 블록을 관찰해요."
            )
            complexity = "배치 관찰"
            if level == "중":
                complexity = "높이 차이 관찰"
            if level == "상":
                complexity = "가려진 부분 추리"
        else:
            detail = f'{settings["complexity"]} · 목표 조건 {settings["condition_range"][0]}~{settings["condition_range"][1]}개'
            complexity = settings["complexity"]
        with column:
            st.markdown(
                f"""
                <div class="difficulty-card">
                    <div class="difficulty-level">{level} 난이도</div>
                    <div class="difficulty-title">{level} 단계 건축 의뢰</div>
                    <div class="difficulty-copy">{detail}</div>
                    <div class="difficulty-copy">격자 {settings["size"]}×{settings["size"]} · 최대 {settings["height"]}층 · {complexity}</div>
                </div>
                """,
                unsafe_allow_html=True,
            )
    saved_level = st.session_state.get("selected_difficulty", "하")
    default_index = list(level_settings).index(saved_level)
    st.radio(
        "도전할 난이도",
        options=list(level_settings),
        format_func=lambda level: f"{level} 난이도",
        index=default_index,
        horizontal=True,
        key="difficulty_choice",
    )
    st.markdown(
        f'<div class="request-panel-summary">선택됨: {st.session_state.difficulty_choice} 난이도 · 격자 {level_settings[st.session_state.difficulty_choice]["size"]}×{level_settings[st.session_state.difficulty_choice]["size"]} · 최대 {level_settings[st.session_state.difficulty_choice]["height"]}층</div>',
        unsafe_allow_html=True,
    )
    left, right = st.columns([1, 2])
    with left:
        st.button(
            "← 처음으로",
            use_container_width=True,
            on_click=go_to,
            args=("home",),
            key="back_home",
        )
    with right:
        st.button(
            "이 난이도로 의뢰 받기  →",
            type="primary",
            use_container_width=True,
            on_click=choose_difficulty,
            key="open_studio",
        )


def render_height_observation(title, direction, heights, chart_key):
    st.markdown(f"#### {title}")
    st.caption(direction)
    render_observation_grid(make_height_cells(heights), chart_key)


def make_height_cells(heights):
    top_level = max(heights, default=0)
    return [
        [height >= level for height in heights]
        for level in range(top_level, 0, -1)
    ]


def render_top_observation(top_view, chart_key):
    st.markdown("#### 위에서 본 모습")
    st.caption("앞쪽이 아래에 오도록 표시했어요. 색이 채워진 칸에 블록이 있어요.")
    st.caption("위쪽: 뒤쪽")
    render_observation_grid(make_top_cells(top_view), chart_key)
    st.caption("아래쪽: 앞쪽")


def render_issue_observations(issue):
    observations = issue["observations"]
    top_column = st.columns([1, 1, 1])[1]
    with top_column:
        st.markdown('<div class="direction-arrow">↑ 평면도</div>', unsafe_allow_html=True)
        render_top_observation(observations["top"], "top_observation")
    front_column, center_column, side_column = st.columns([1, 0.8, 1])
    with front_column:
        render_height_observation(
            "정면도",
            "앞쪽에서 바라보기 · 왼쪽에서 오른쪽 순서",
            observations["front"],
            "front_observation",
        )
    with center_column:
        st.markdown('<div class="unknown-model">?</div>', unsafe_allow_html=True)
        st.markdown('<div class="unknown-caption">미지의 건축물</div>', unsafe_allow_html=True)
        st.markdown('<div class="direction-arrow">← 정면도　측면도 →</div>', unsafe_allow_html=True)
    with side_column:
        render_height_observation(
            "측면도",
            "오른쪽에서 바라보기 · 앞쪽에서 뒤쪽 순서",
            observations["side"],
            "side_observation",
        )


def make_top_cells(top_view):
    return [
        [bool(occupied) for occupied in row]
        for row in reversed(top_view)
    ]


def build_observation_figure(cells):
    """Plotly로 정사각형 블록 격자를 만들고 축과 그래프 장식을 숨긴다."""
    row_count = len(cells)
    column_count = len(cells[0]) if row_count else 0
    figure = go.Figure(
        go.Heatmap(
            z=[[int(filled) for filled in row] for row in cells],
            x=list(range(column_count)),
            y=list(range(row_count)),
            zmin=0,
            zmax=1,
            colorscale=[[0, "#ffffff"], [0.499, "#ffffff"], [0.5, "#80ad91"], [1, "#80ad91"]],
            showscale=False,
            xgap=3,
            ygap=3,
            hoverinfo="skip",
        )
    )
    figure.update_layout(
        width=max(180, column_count * 58 + 28),
        height=max(110, row_count * 58 + 28),
        margin={"l": 8, "r": 8, "t": 8, "b": 8},
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="#d6e0d8",
        xaxis={
            "visible": False,
            "fixedrange": True,
            "range": [-0.5, column_count - 0.5],
            "constrain": "domain",
        },
        yaxis={
            "visible": False,
            "fixedrange": True,
            "range": [row_count - 0.5, -0.5],
            "scaleanchor": "x",
            "scaleratio": 1,
        },
        showlegend=False,
    )
    return figure


def build_3d_building(building, uirevision="default-camera"):
    """입력 배열의 각 높이만큼 동일한 정육면체 큐브를 하나씩 만든다."""
    size = len(building)
    traces = []
    block_colors = [
        "#ead49a",
        "#dfbb78",
        "#d39f61",
        "#c58a4e",
        "#b47640",
        "#a26638",
        "#90572f",
        "#7f4928",
    ]

    for row in range(size):
        for column in range(size):
            height = building[row][column]
            if height == 0:
                continue
            for level in range(height):
                x = column
                y = row
                z = level
                traces.append(
                    go.Mesh3d(
                        x=[x - 0.5, x + 0.5, x + 0.5, x - 0.5,
                           x - 0.5, x + 0.5, x + 0.5, x - 0.5],
                        y=[y - 0.5, y - 0.5, y + 0.5, y + 0.5,
                           y - 0.5, y - 0.5, y + 0.5, y + 0.5],
                        z=[z, z, z, z,
                           z + 1, z + 1, z + 1, z + 1],
                        i=[7, 0, 0, 0, 4, 4, 6, 6, 4, 0, 3, 2],
                        j=[3, 4, 1, 2, 5, 6, 5, 2, 0, 1, 6, 3],
                        k=[0, 7, 2, 3, 6, 7, 1, 1, 5, 5, 7, 6],
                        color=block_colors[min(level, len(block_colors) - 1)],
                        opacity=1,
                        flatshading=True,
                        hovertemplate=(
                            f"앞에서 {row + 1}번째 줄"
                            f"<br>왼쪽에서 {column + 1}번째 칸"
                            f"<br>{level + 1}층"
                            "<extra></extra>"
                        ),
                        showscale=False,
                    )
                )
                cube_vertices = [
                    (x - 0.5, y - 0.5, z),
                    (x + 0.5, y - 0.5, z),
                    (x + 0.5, y + 0.5, z),
                    (x - 0.5, y + 0.5, z),
                    (x - 0.5, y - 0.5, z + 1),
                    (x + 0.5, y - 0.5, z + 1),
                    (x + 0.5, y + 0.5, z + 1),
                    (x - 0.5, y + 0.5, z + 1),
                ]
                edge_pairs = [
                    (0, 1), (1, 2), (2, 3), (3, 0),
                    (4, 5), (5, 6), (6, 7), (7, 4),
                    (0, 4), (1, 5), (2, 6), (3, 7),
                ]
                for start, end in edge_pairs:
                    start_vertex = cube_vertices[start]
                    end_vertex = cube_vertices[end]
                    traces.append(
                        go.Scatter3d(
                            x=[start_vertex[0], end_vertex[0]],
                            y=[start_vertex[1], end_vertex[1]],
                            z=[start_vertex[2], end_vertex[2]],
                            mode="lines",
                            line={
                                "color": "#785b3a",
                                "width": 2,
                                "dash": "dot",
                            },
                            hoverinfo="skip",
                            showlegend=False,
                        )
                    )

    figure = go.Figure(data=traces)
    figure.update_layout(
        height=560,
        margin={"l": 10, "r": 10, "t": 38, "b": 10},
        paper_bgcolor="#f4f7f2",
        plot_bgcolor="#f4f7f2",
        scene={
            "xaxis": {
                "visible": False,
                "range": [-0.75, size - 0.25],
            },
            "yaxis": {
                "visible": False,
                "range": [-0.75, size - 0.25],
            },
            "zaxis": {
                "visible": False,
                "range": [-0.75, max(2, max(map(max, building)) + 0.75)],
            },
            "camera": {
                "eye": {"x": 1.35, "y": -1.35, "z": 1.05},
                "center": {"x": 0, "y": 0, "z": 0},
                "up": {"x": 0, "y": 0, "z": 1},
            },
            "aspectmode": "cube",
        },
        legend={"visible": False},
        uirevision=uirevision,
        title={
            "text": "실시간 쌓기나무 건축물",
            "x": 0.5,
            "font": {"size": 18, "color": "#29473d"},
        },
    )

    blue = "#277da1"
    green = "#43aa8b"
    orange = "#f4a261"
    center_x = (size - 1) / 2
    center_y = (size - 1) / 2
    top_z = max(2, max(map(max, building)) + 1)
    arrow_z = min(top_z - 0.15, max(1.5, max(map(max, building)) + 0.35))

    def add_direction_line(points_x, points_y, points_z, color, name):
        figure.add_trace(
            go.Scatter3d(
                x=points_x,
                y=points_y,
                z=points_z,
                mode="lines",
                line={"color": color, "width": 7},
                hovertemplate=f"{name}<extra></extra>",
                showlegend=False,
            )
        )

    add_direction_line(
        [center_x, center_x],
        [-0.75, size - 0.75],
        [0.05, 0.05],
        blue,
        "앞·뒤 방향",
    )
    add_direction_line(
        [-0.75, size - 0.75],
        [center_y, center_y],
        [0.05, 0.05],
        green,
        "왼쪽·오른쪽 방향",
    )
    add_direction_line(
        [center_x, center_x],
        [center_y, center_y],
        [0, arrow_z],
        orange,
        "위쪽 방향",
    )

    cone_scale = 0.32
    figure.add_trace(
        go.Cone(
            x=[center_x, center_x],
            y=[-0.75, size - 0.75],
            z=[0.05, 0.05],
            u=[0, 0],
            v=[1, -1],
            w=[0, 0],
            sizemode="absolute",
            sizeref=cone_scale,
            showscale=False,
            colorscale=[[0, blue], [1, blue]],
            showlegend=False,
        )
    )
    figure.add_trace(
        go.Cone(
            x=[-0.75, size - 0.75],
            y=[center_y, center_y],
            z=[0.05, 0.05],
            u=[1, -1],
            v=[0, 0],
            w=[0, 0],
            sizemode="absolute",
            sizeref=cone_scale,
            showscale=False,
            colorscale=[[0, green], [1, green]],
            showlegend=False,
        )
    )
    figure.add_trace(
        go.Cone(
            x=[center_x],
            y=[center_y],
            z=[arrow_z],
            u=[0],
            v=[0],
            w=[1],
            sizemode="absolute",
            sizeref=cone_scale,
            showscale=False,
            colorscale=[[0, orange], [1, orange]],
            showlegend=False,
        )
    )
    figure.add_trace(
        go.Scatter3d(
            x=[center_x, center_x, -0.75, size - 0.75, center_x],
            y=[-0.75, size - 0.75, center_y, center_y, center_y],
            z=[0.25, 0.25, 0.25, 0.25, arrow_z + 0.25],
            mode="text",
            text=["앞쪽", "뒤쪽", "왼쪽", "오른쪽", "위쪽"],
            textfont={
                "size": 13,
                "color": [blue, blue, green, green, orange],
            },
            showlegend=False,
            hoverinfo="skip",
        )
    )

    return figure


def reset_3d_camera():
    st.session_state.reset_3d_camera = uuid.uuid4().hex


def toggle_request_panel():
    st.session_state.request_panel_open = not st.session_state.get(
        "request_panel_open", False
    )


def open_request_popup():
    st.session_state.request_popup_open = True


def close_request_popup():
    st.session_state.request_popup_open = False
    st.rerun()


def set_request_checklist(key, checked=None):
    checklist = st.session_state.setdefault("request_checklist", {})
    if checked is None:
        checked = st.session_state.get(key, False)
    checklist[key] = bool(checked)


def render_observation_grid(cells, chart_key):
    figure = build_observation_figure(cells)
    st.plotly_chart(
        figure,
        width="content",
        config={"displayModeBar": False, "staticPlot": True},
        key=chart_key,
    )


def render_request_details(issue, key_prefix):
    observations = issue["observations"]
    st.markdown(
        f"""
        <div class="request-dialog-card">
            <b>📬 의뢰 내용</b><br>
            안녕하세요, 의뢰인 {issue["client"]}입니다.
            {with_object_particle(issue["place"])} 쌓기나무로 만들어 주세요.
            부지는 {issue["size"]}×{issue["size"]}칸이고,
            최대 높이는 {issue["height_limit"]}층이에요.
        </div>
        """,
        unsafe_allow_html=True,
    )
    st.write("")
    condition_columns = st.columns(4)
    condition_values = [
        ("난이도", f'{issue["level"]}'),
        ("부지", f'{issue["size"]}×{issue["size"]}'),
        ("최대 높이", f'{issue["height_limit"]}층'),
    ]
    if issue.get("activity_type") != "drawing":
        condition_values.append(("전체 블록", f'{observations["block_count"]}개'))
    for column, (label, value) in zip(condition_columns, condition_values):
        with column:
            st.markdown(
                f"""
                <div class="condition-card">
                    <div class="condition-label">{label}</div>
                    <div class="condition-value">{value}</div>
                </div>
                """,
                unsafe_allow_html=True,
            )
    st.write("")
    if issue.get("activity_type") == "drawing":
        st.markdown("### 사선 그림")
        st.caption("앞쪽과 오른쪽 면이 보이는 기본 시점입니다.")
        drawing = build_3d_building(
            issue["answer"],
            uirevision=f'drawing_{issue["request_id"]}',
        )
        st.plotly_chart(
            drawing,
            width="stretch",
            config={"scrollZoom": True, "displayModeBar": True},
            key=f"{key_prefix}_drawing",
        )
        st.markdown("### 도면 연습 과제")
        st.markdown("격자에 각 칸의 쌓기나무 높이를 입력한 뒤 제출해 주세요.")
        return
    st.markdown("### 관찰 도면")
    view_columns = st.columns(3)
    with view_columns[0]:
        render_height_observation(
            "앞에서 본 모습",
            "왼쪽에서 오른쪽 순서",
            observations["front"],
            f"{key_prefix}_front",
        )
    with view_columns[1]:
        render_height_observation(
            "오른쪽에서 본 모습",
            "앞쪽에서 뒤쪽 순서",
            observations["side"],
            f"{key_prefix}_side",
        )
    with view_columns[2]:
        render_top_observation(
            observations["top"],
            f"{key_prefix}_top",
        )
    st.write("")
    st.markdown("### 건축 조건")
    if issue["mode"] == MODE_FREE:
        st.markdown("**필수 조건**")
        for index, condition in enumerate(issue["required_conditions"], start=1):
            st.markdown(f"{index}. {condition['text']}")
        if issue["bonus_conditions"]:
            st.markdown("**추가 도전 조건**")
            for index, condition in enumerate(issue["bonus_conditions"], start=1):
                st.markdown(f"+{index}. {condition['text']}")
    else:
        for index, condition in enumerate(issue["conditions"], start=1):
            st.markdown(f"{index}. {condition['text']}")


@st.dialog("건축 의뢰서", width="large", dismissible=True, on_dismiss=close_request_popup)
def render_request_popup():
    issue = st.session_state.current_issue
    request_id = issue["request_id"]
    render_request_details(issue, f"dialog_{request_id}")
    st.write("")
    st.markdown("### 조건 확인 체크리스트")
    for index, condition in enumerate(issue["conditions"], start=1):
        checklist_key = f"request_check_{request_id}_{index}"
        st.checkbox(
            condition["text"],
            value=st.session_state.request_checklist.get(checklist_key, False),
            key=checklist_key,
            on_change=set_request_checklist,
            args=(checklist_key,),
        )
    st.button(
        "닫기",
        type="primary",
        use_container_width=True,
        on_click=close_request_popup,
        key=f"close_request_popup_{request_id}",
    )


def render_request_panel(issue):
    panel_open = st.session_state.get("request_panel_open", False)
    st.markdown('<div class="request-panel">', unsafe_allow_html=True)
    st.markdown(
        f"""
        <div class="request-panel-header">
            <div class="client-avatar">👷</div>
            <div>
                <div class="request-panel-title">{issue["client"]} 님의 건축 의뢰</div>
                <div class="request-panel-summary">{issue["level"]} 난이도 · {issue["size"]}×{issue["size"]} 부지 · 최대 {issue["height_limit"]}층</div>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )
    st.markdown("</div>", unsafe_allow_html=True)
    action_left, action_right = st.columns([1, 2])
    with action_left:
        st.button(
            "의뢰서 접기" if panel_open else "의뢰서 펼치기",
            use_container_width=True,
            on_click=toggle_request_panel,
            key=f"toggle_request_panel_{issue['request_id']}",
        )
    with action_right:
        st.button(
            "의뢰서 크게 보기",
            type="primary",
            use_container_width=True,
            on_click=open_request_popup,
            key=f"open_request_popup_{issue['request_id']}",
        )
    if panel_open:
        with st.container(border=True):
            render_request_details(
                issue,
                f"panel_{issue['request_id']}",
            )


def render_request():
    render_brand()
    issue = st.session_state.current_issue
    observations = issue["observations"]
    st.markdown('<div class="section-kicker">STEP 02 · 의뢰 확인</div>', unsafe_allow_html=True)
    st.markdown(
        '<div class="section-title">새로운 건축 의뢰가 도착했습니다!</div>',
        unsafe_allow_html=True,
    )
    st.markdown(
        '<div class="muted-copy">의뢰 내용을 읽고 관찰 단서를 살펴본 다음, 건축을 시작해 보세요.</div>',
        unsafe_allow_html=True,
    )
    mode_name = "2단계 조건 건축 · 정밀 설계" if issue["mode"] == MODE_UNIQUE else "1단계 도면 연습하기"
    st.caption(mode_name)
    identity_columns = st.columns(2)
    identity = [
        ("의뢰인", f'{issue["client"]} 님'),
        ("선택한 난이도", f'{issue["level"]} 난이도'),
    ]
    for column, (label, value) in zip(identity_columns, identity):
        with column:
            st.markdown(
                f"""
                <div class="identity-card">
                    <div class="identity-label">{label}</div>
                    <div class="identity-value">{value}</div>
                </div>
                """,
                unsafe_allow_html=True,
            )

    st.write("")
    st.markdown("### 📋 건축 조건")
    conditions = [
        ("부지 크기", f'{issue["size"]} × {issue["size"]} 칸'),
        ("최대 높이", f'{issue["height_limit"]}층'),
    ]
    if issue.get("activity_type") != "drawing":
        conditions.append(("전체 블록 수", f'{observations["block_count"]}개'))
    condition_columns = st.columns(len(conditions))
    for column, (label, value) in zip(condition_columns, conditions):
        with column:
            st.markdown(
                f"""
                <div class="condition-card">
                    <div class="condition-label">{label}</div>
                    <div class="condition-value">{value}</div>
                </div>
                """,
                unsafe_allow_html=True,
            )

    st.write("")
    st.markdown("### 💬 의뢰인의 설명")
    st.markdown(
        f"""
        <div class="request-note">
            안녕하세요, 의뢰인 {issue["client"]}입니다.
            {with_object_particle(issue["place"])} 쌓기나무로 만들어 주세요.
            부지는 {issue["size"]}×{issue["size"]}칸이고, 높이는 최대 {issue["height_limit"]}층까지예요.
        </div>
        """,
        unsafe_allow_html=True,
    )

    st.write("")
    if issue.get("activity_type") == "drawing":
        st.markdown("### 🧊 사선 그림")
        st.markdown(
            '<div class="observation-help">앞쪽과 오른쪽 면이 보이는 사선 그림이에요. 가려진 쌓기나무까지 추리해 격자에 높이를 표현해 주세요.</div>',
            unsafe_allow_html=True,
        )
        drawing = build_3d_building(
            issue["answer"],
            uirevision=f'drawing_request_{issue["request_id"]}',
        )
        st.plotly_chart(
            drawing,
            width="stretch",
            config={"scrollZoom": True, "displayModeBar": True},
            key=f'drawing_request_{issue["request_id"]}',
        )
    else:
        st.markdown("### 🔎 방향별 관찰 자료")
        st.markdown(
            '<div class="observation-help">블록 한 칸은 1층이에요. 정사각형의 개수와 색이 채워진 칸을 살펴보고 전체 구조를 추리해 보세요.</div>',
            unsafe_allow_html=True,
        )
        render_issue_observations(issue)

    st.write("")
    st.markdown("### 🗒️ 의뢰 과제")
    if issue.get("activity_type") == "drawing":
        st.markdown(
            '<div class="condition-list">사선 그림을 보고 격자에 높이를 입력해 주세요. 제출하면 틀린 칸을 알려 드릴게요.</div>',
            unsafe_allow_html=True,
        )
    elif issue["mode"] == MODE_FREE:
        required = "".join(
            f"<li>{condition['text']}</li>"
            for condition in issue["required_conditions"]
        )
        bonus = "".join(
            f"<li>{condition['text']}</li>"
            for condition in issue["bonus_conditions"]
        )
        st.markdown(
            f'<div class="condition-list"><b>필수 조건</b><ol>{required}</ol>'
            f'<b>추가 도전 조건</b><ol>{bonus}</ol></div>',
            unsafe_allow_html=True,
        )
    else:
        conditions = "".join(
            f"<li>{condition['text']}</li>"
            for condition in issue["conditions"]
        )
        st.markdown(
            f'<div class="condition-list"><ol>{conditions}</ol></div>',
            unsafe_allow_html=True,
        )

    st.write("")
    again_column, design_column, retry_column, reset_column = st.columns(4)
    with again_column:
        st.button(
            "🔄 의뢰 다시 받기",
            use_container_width=True,
            on_click=receive_new_issue,
            args=(issue["level"],),
            key="new_issue",
        )
    with design_column:
        st.button(
            "건축하러 가기  →",
            type="primary",
            use_container_width=True,
            on_click=go_to,
            args=("design",),
            key="go_to_design",
        )
    with retry_column:
        st.button(
            "다시 도전하기",
            use_container_width=True,
            on_click=retry_current_issue,
            key="retry_from_request",
        )
    with reset_column:
        st.button(
            "처음으로",
            use_container_width=True,
            on_click=reset_to_home,
            key="reset_home_request",
        )


def render_design_studio():
    render_brand()
    issue = st.session_state.current_issue
    st.markdown('<div class="section-kicker">STEP 03 · 나의 건축</div>', unsafe_allow_html=True)
    st.markdown('<div class="section-title">건축 설계실</div>', unsafe_allow_html=True)
    st.markdown(
        f'<div class="muted-copy">{("2단계 조건 건축" if issue["mode"] == MODE_UNIQUE else "1단계 도면 연습하기")} · 사선 그림을 보고 격자에 높이를 표현해 보세요.</div>',
        unsafe_allow_html=True,
    )
    render_request_panel(issue)
    if st.session_state.get("request_popup_open", False):
        render_request_popup()

    if issue.get("activity_type") == "drawing":
        st.markdown("### 🧊 출제 사선 그림")
        target_figure = build_3d_building(
            issue["answer"],
            uirevision=f'target_{issue["request_id"]}',
        )
        st.plotly_chart(
            target_figure,
            width="stretch",
            config={"scrollZoom": False, "displayModeBar": False},
            key=f'target_drawing_{issue["request_id"]}',
        )

    summary_columns = st.columns(3)
    summary = [
        ("난이도", f'{issue["level"]} 난이도'),
        ("부지 크기", f'{issue["size"]} × {issue["size"]} 칸'),
        ("최대 높이", f'{issue["height_limit"]}층'),
    ]
    for column, (label, value) in zip(summary_columns, summary):
        with column:
            st.markdown(
                f"""
                <div class="condition-card">
                    <div class="condition-label">{label}</div>
                    <div class="condition-value">{value}</div>
                </div>
                """,
                unsafe_allow_html=True,
            )

    st.write("")
    st.markdown("### 🏗️ 나의 건축 공간")
    st.markdown(
        f'각 숫자는 그 칸에 쌓을 블록 층수예요. 0부터 {issue["height_limit"]}까지 입력할 수 있어요.',
        help="내부 배열의 첫 번째 줄은 앞쪽이고 마지막 줄은 뒤쪽이에요. 화면은 뒤쪽을 위로 하여 보여 줘요.",
    )
    student_building = st.session_state.user_building
    size = issue["size"]
    board = st.columns([1, 4, 1])[1]
    with board:
        with st.container(border=True, key="building_grid"):
            st.markdown(
                '<div class="grid-direction">↑ 뒤쪽</div>',
                unsafe_allow_html=True,
            )
            st.markdown('<div class="grid-axis-label">칸 번호</div>', unsafe_allow_html=True)
            headers = st.columns([0.9] + [1] * size)
            headers[0].markdown("<div class='grid-axis-label'>줄</div>", unsafe_allow_html=True)
            for column, header in enumerate(headers[1:], start=1):
                header.markdown(
                    f"<div class='grid-axis-label'>{column}</div>",
                    unsafe_allow_html=True,
                )

            for display_row in range(size):
                row = size - 1 - display_row
                columns = st.columns([0.9] + [1] * size)
                row_number = row + 1
                columns[0].markdown(
                    f"<div class='grid-axis-label'>앞에서<br>{row_number}번째<br>줄</div>",
                    unsafe_allow_html=True,
                )
                for column in range(size):
                    height = student_building[row][column]
                    columns[column + 1].button(
                        str(height),
                        key=f'cell_{issue["request_id"]}_{row}_{column}',
                        help=(
                            f"앞에서 {row_number}번째 줄, 왼쪽에서 {column + 1}번째 칸 · "
                            f"현재 {height}층. 눌러서 높이 바꾸기"
                        ),
                        on_click=increment_building_cell,
                        args=(issue["request_id"], row, column, issue["height_limit"]),
                    )
            st.markdown(
                '<div class="grid-direction">↓ 앞쪽　　왼쪽 ←　　　　　　　　　→ 오른쪽</div>',
                unsafe_allow_html=True,
            )
    block_count = sum(sum(row) for row in student_building)
    st.metric("내가 쌓은 블록", f"{block_count}개")

    st.write("")
    st.button(
        "건축 완성하고 확인하기",
        type="primary",
        use_container_width=True,
        on_click=submit_building,
        key="check_building",
    )

    with st.container(border=True):
        st.markdown("#### 🧊 실시간 3D 미리 보기")
        st.caption("격자에 입력한 높이가 정육면체 블록으로 즉시 나타나요.")
        model = build_3d_building(
            student_building,
            uirevision=st.session_state.reset_3d_camera,
        )
        st.plotly_chart(
            model,
            width="stretch",
            config={
                "scrollZoom": True,
                "displayModeBar": True,
                "doubleClick": "reset",
                "modeBarButtonsToRemove": ["select2d", "lasso2d"],
            },
            key=f"building_3d_{issue['request_id']}",
        )
        st.button(
            "제자리",
            use_container_width=True,
            on_click=reset_3d_camera,
            key=f"reset_3d_{issue['request_id']}",
        )
    st.write("")
    request_column, retry_column, reset_column = st.columns(3)
    with request_column:
        st.button(
            "← 의뢰서 다시 보기",
            use_container_width=True,
            on_click=go_to,
            args=("request",),
            key="back_to_request",
        )
    with retry_column:
        st.button(
            "다시 도전하기",
            use_container_width=True,
            on_click=retry_current_issue,
            key="retry_from_design",
        )
    with reset_column:
        st.button(
            "처음으로",
            use_container_width=True,
            on_click=reset_to_home,
            key="reset_home_design",
        )


def render_result():
    render_brand()
    issue = st.session_state.current_issue
    result = st.session_state.validation_result
    st.markdown('<div class="section-kicker">STEP 04 · 건축 결과</div>', unsafe_allow_html=True)
    st.markdown('<div class="section-title">건축 결과 확인</div>', unsafe_allow_html=True)
    if result["valid"]:
        st.success("🎉 훌륭해요! 의뢰를 완성했어요.")
    else:
        st.warning("조금 더 확인해 봐요. 아래 결과를 보고 다시 설계할 수 있어요.")

    if issue.get("activity_type") == "drawing":
        st.write(
            f'{"✅" if result["valid"] else "🔎"} 격자 전체 높이: '
            f'{"모든 칸이 정답과 일치해요" if result["valid"] else "틀린 칸을 확인해 주세요"}'
        )
        if result["mismatches"]:
            st.markdown("### 틀린 칸")
            for row, column, answer_height, student_height in result["mismatches"]:
                st.write(
                    f"앞에서 {row + 1}번째 줄, 왼쪽에서 {column + 1}번째 칸: "
                    f"내가 입력한 {student_height}층"
                )
    elif issue["mode"] == MODE_FREE:
        st.write(
            f'{"✅" if result["height_rule"] else "🔎"} 난이도별 높이 조건: '
            f'{"통과" if result["height_rule"] else "중·상 난이도는 2층 이상 블록이 필요해요."}'
        )
        st.markdown("### 필수 조건")
        for index, (text, passed) in enumerate(result["required"], start=1):
            st.write(f'{"✅" if passed else "🔎"} 필수 조건 {index}: {text}')
        if result["bonus"]:
            st.markdown("### 추가 도전 달성")
            for index, (text, passed) in enumerate(result["bonus"], start=1):
                st.write(f'{"⭐" if passed else "⚪"} 보너스 {index}: {text}')
    else:
        st.markdown("### 관찰 도면 확인")
        for label, passed in result["views"].items():
            st.write(f'{"✅" if passed else "🔎"} {label}: {"통과" if passed else "다시 살펴보기"}')
        st.markdown("### 의뢰인의 조건 확인")
        for index, (text, passed) in enumerate(result["conditions"], start=1):
            st.write(f'{"✅" if passed else "🔎"} 조건 {index}: {text}')
        if result["valid"]:
            st.markdown(
                '<div class="stage-next-message">문제를 더 풀거나, 나만의 건축물을 만들어 봐요</div>',
                unsafe_allow_html=True,
            )

    retry_column, next_column, reset_column, challenge_column = st.columns(4)
    with retry_column:
        st.button(
            "다시 건축하기",
            use_container_width=True,
            on_click=return_to_design,
            key="retry_building",
        )
    with next_column:
        st.button(
            "다음 의뢰 받기  →",
            type="primary",
            use_container_width=True,
            on_click=receive_next_issue,
            args=(issue["level"],),
            key="next_issue",
        )
    with reset_column:
        st.button(
            "처음으로",
            use_container_width=True,
            on_click=reset_to_home,
            key="reset_home_result",
        )
    with challenge_column:
        if issue.get("activity_type") == "drawing":
            st.button(
                "다음 단계",
                use_container_width=True,
                type="primary",
                on_click=go_to_stage_two_difficulty,
                key="go_stage_two",
                disabled=not result["valid"],
            )
        else:
            if result["valid"]:
                st.button(
                    "자유건축하러 가기",
                    use_container_width=True,
                    type="primary",
                    on_click=enter_stage_three,
                    key="go_free_build_stage",
                )
            else:
                st.button(
                    "다시 도전하기",
                    use_container_width=True,
                    on_click=retry_current_issue,
                    key="retry_new_request",
                )


def render_stage_three():
    render_brand()
    if st.session_state.get("stage3_reset_confirm_open", False):
        render_stage3_reset_dialog()
    if st.session_state.get("admin_authenticated", False):
        st.caption("🔐 관리자 모드")
    st.markdown('<div class="section-kicker">STEP 03 · 심화 활동</div>', unsafe_allow_html=True)
    st.markdown('<div class="section-title">나만의 건축하기</div>', unsafe_allow_html=True)
    st.markdown(
        '<div class="muted-copy">8×8 격자에 높이를 자유롭게 설정해 나만의 건축물을 만들어 보세요.</div>',
        unsafe_allow_html=True,
    )
    if "stage3_building" not in st.session_state:
        st.session_state.stage3_building = [[0] * 8 for _ in range(8)]
    building = st.session_state.stage3_building
    st.markdown("### 🏗️ 나만의 건축 공간")
    grid_column, model_column = st.columns([1, 1.35])
    with grid_column:
        st.markdown("#### 8×8 높이 격자")
        st.caption("한 칸을 누르면 0부터 8층까지 순서대로 높이가 바뀌어요.")
        headers = st.columns([0.8] + [1] * 8)
        headers[0].markdown("<div class='grid-axis-label'>줄</div>", unsafe_allow_html=True)
        for column, header in enumerate(headers[1:], start=1):
            header.markdown(
                f"<div class='grid-axis-label'>{column}</div>",
                unsafe_allow_html=True,
            )
        for display_row in range(8):
            row = 7 - display_row
            columns = st.columns([0.8] + [1] * 8)
            if row == 0:
                row_label = "앞부분"
            elif row == 7:
                row_label = "뒷부분"
            else:
                row_label = f"{row + 1}번째 줄"
            columns[0].markdown(
                f"<div class='grid-axis-label'>{row_label}</div>",
                unsafe_allow_html=True,
            )
            for column in range(8):
                height = building[row][column]
                columns[column + 1].button(
                    f"{height}",
                    key=f"stage3_cell_{row}_{column}",
                    help=f"앞에서 {row + 1}번째 줄, 왼쪽에서 {column + 1}번째 칸",
                    on_click=increment_stage3_cell,
                    args=(row, column),
                )
        block_count = sum(sum(row) for row in building)
        st.metric("내가 쌓은 블록", f"{block_count}개")
    with model_column:
        st.markdown("#### 🧊 실시간 3D 미리 보기")
        model = build_3d_building(
            building,
            uirevision=st.session_state.reset_3d_camera,
        )
        st.plotly_chart(
            model,
            width="stretch",
            config={
                "scrollZoom": True,
                "displayModeBar": True,
                "doubleClick": "reset",
                "modeBarButtonsToRemove": ["select2d", "lasso2d"],
            },
            key="stage3_building_3d",
        )
        st.button(
            "제자리",
            use_container_width=True,
            on_click=reset_3d_camera,
            key="reset_stage3_3d",
        )
        st.button(
            "블록 초기화하기",
            use_container_width=True,
            on_click=open_stage3_reset_dialog,
            key="open_stage3_reset",
        )
        st.markdown(
            '<div class="stage3-shape-note">처음에는 블록이 직사각형처럼 보이지만 층수를 추가할 수록 정사각형으로 변해요</div>',
            unsafe_allow_html=True,
        )

    st.write("")
    st.markdown("### 작품 정보")
    st.text_input("학생 이름", key="stage3_student_name")
    st.text_input("건축물 이름", key="stage3_building_name")
    st.text_input("건축물의 용도", key="stage3_building_purpose")
    st.text_area("설계 의도 및 설명", key="stage3_building_description", height=100)
    st.session_state.stage3_work = {
        "building": [row[:] for row in building],
        "student_name": st.session_state.stage3_student_name,
        "name": st.session_state.stage3_building_name,
        "purpose": st.session_state.stage3_building_purpose,
        "description": st.session_state.stage3_building_description,
    }

    action_columns = st.columns(3)
    with action_columns[0]:
        st.button(
            "처음으로",
            use_container_width=True,
            on_click=reset_to_home,
            key="reset_home_stage3",
        )
    with action_columns[1]:
        st.button(
            "선생님께 제출하기",
            type="primary",
            use_container_width=True,
            on_click=submit_stage3_artwork,
            key="submit_stage3_artwork",
        )
    with action_columns[2]:
        if st.session_state.get("admin_authenticated", False):
            st.button(
                "관리자 모드 종료",
                type="primary",
                use_container_width=True,
                on_click=logout_admin,
                key="logout_admin",
            )
    if st.session_state.get("stage3_submitted", False):
        st.success("✓ 선생님께 전송했어요")


def main():
    st.set_page_config(
        page_title="공간 추론 건축소",
        page_icon="📐",
        layout="wide",
        initial_sidebar_state="collapsed",
    )
    add_page_styles()
    st.session_state.setdefault("screen", "home")
    st.session_state.setdefault("selected_difficulty", "하")
    st.session_state.setdefault("selected_mode", MODE_FREE)
    st.session_state.setdefault("current_stage", STAGE_FREE_BUILD)
    st.session_state.setdefault("completed_stages", [])
    st.session_state.setdefault("stage_access_message", None)
    st.session_state.setdefault("request_checklist", {})
    st.session_state.setdefault("validation_result", None)
    st.session_state.setdefault("reset_3d_camera", "default-camera")
    st.session_state.setdefault("request_panel_open", False)
    st.session_state.setdefault("request_popup_open", False)
    st.session_state.setdefault("admin_authenticated", False)
    st.session_state.setdefault("admin_login_open", False)
    st.session_state.setdefault("admin_error", None)
    st.session_state.setdefault("stage3_building", [[0] * 8 for _ in range(8)])
    st.session_state.setdefault("stage3_student_name", "")
    st.session_state.setdefault("stage3_building_name", "")
    st.session_state.setdefault("stage3_building_purpose", "")
    st.session_state.setdefault("stage3_building_description", "")
    st.session_state.setdefault("stage3_submitted", False)
    st.session_state.setdefault("stage3_reset_confirm_open", False)
    st.session_state.setdefault("stage3_work", {
        "building": [[0] * 8 for _ in range(8)],
        "student_name": "",
        "name": "",
        "purpose": "",
        "description": "",
    })

    screens = {
        "home": render_home,
        "difficulty": render_difficulty,
        "request": render_request,
        "design": render_design_studio,
        "result": render_result,
        "stage3": render_stage_three,
    }
    screens[st.session_state.screen]()


if __name__ == "__main__":
    main()