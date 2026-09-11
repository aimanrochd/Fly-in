#!/usr/bin/env python3
"""Madness parsing test suite for the Fly-in project.

Creates a folder of malformed/edge-case maps, runs each through main.py,
and checks that the program produces the expected error (or succeeds).

Run from the project root:
    python3 madness_suite.py
"""

import subprocess
import sys
import shutil
from pathlib import Path

TESTS_DIR = Path("maps/madness")
MAIN = "main.py"

# Each entry: filename -> (content, expected)
# expected = None  → should parse and run
# expected = "..." → stderr must contain this substring
TESTS: dict[str, tuple[str, str | None]] = {

    # ---------- Category 1: structure & colons ----------
    "01_no_colon.txt": (
        "nb_drones 3\nstart_hub: S 0 0\n",
        "missing ':'"),
    "02_space_before_colon_drones.txt": (
        "nb_drones : 1\nstart_hub: S 0 0\nend_hub: E 1 0\nconnection: S-E\n",
        "unexpected space before ':'"),
    "03_space_before_colon_connection.txt": (
        "nb_drones: 1\nstart_hub: S 0 0\nend_hub: E 1 0\nconnection : S-E\n",
        "unexpected space before ':'"),
    "04_no_space_after_colon.txt": (
        "nb_drones:1\nstart_hub: S 0 0\nend_hub: E 1 0\nconnection: S-E\n",
        "missing space after colon"),
    "05_unknown_tag.txt": (
        "nb_drones: 1\nstart_hub: S 0 0\nend_hub: E 1 0\nbanana: 5\nconnection: S-E\n",
        "unknown line tag"),
    "06_empty_file.txt": (
        "",
        "missing 'nb_drones:'"),

    # ---------- Category 2: nb_drones rules ----------
    "07_nb_drones_not_first.txt": (
        "# comment\nhub: A 0 0\nnb_drones: 2\nstart_hub: S 0 0\nend_hub: E 1 0\nconnection: S-E\n",
        "nb_drones must be the first line"),
    "08_nb_drones_zero.txt": (
        "nb_drones: 0\nstart_hub: S 0 0\nend_hub: E 1 0\nconnection: S-E\n",
        "nb_drones must be a positive integer"),
    "09_nb_drones_negative.txt": (
        "nb_drones: -5\nstart_hub: S 0 0\nend_hub: E 1 0\nconnection: S-E\n",
        "nb_drones must be a positive integer"),
    "10_nb_drones_word.txt": (
        "nb_drones: three\nstart_hub: S 0 0\nend_hub: E 1 0\nconnection: S-E\n",
        "nb_drones must be a positive integer"),
    "11_nb_drones_missing.txt": (
        "start_hub: S 0 0\nend_hub: E 1 0\nconnection: S-E\n",
        "missing 'nb_drones:'"),

    # ---------- Category 3: zone fields ----------
    "12_zone_two_fields.txt": (
        "nb_drones: 1\nstart_hub: S 0\nend_hub: E 1 0\nconnection: S-E\n",
        "expected '<name> <x> <y>'"),
    "13_zone_four_fields.txt": (
        "nb_drones: 1\nstart_hub: S 0 0 0\nend_hub: E 1 0\nconnection: S-E\n",
        "expected a metadata block"),
    "14_zone_dash_in_name.txt": (
        "nb_drones: 1\nstart_hub: my-zone 0 0\nend_hub: E 1 0\nconnection: my-zone-E\n",
        "must not contain '-'"),
    "15_zone_float_coord.txt": (
        "nb_drones: 1\nstart_hub: S 0.5 0\nend_hub: E 1 0\nconnection: S-E\n",
        "coordinates must be integers"),
    "16_zone_word_coord.txt": (
        "nb_drones: 1\nstart_hub: S zero 0\nend_hub: E 1 0\nconnection: S-E\n",
        "coordinates must be integers"),
    "17_zone_negative_coord.txt": (
        "nb_drones: 1\nstart_hub: S -1 0\nend_hub: E 1 0\nconnection: S-E\n",
        None),  # negative coords are allowed
    "19_zone_bracket_in_name.txt": (
        "nb_drones: 1\nstart_hub: S[1] 0 0\nend_hub: E 1 0\nconnection: S[1]-E\n",
        None),  # brackets in names are OK

    # ---------- Category 4: metadata ----------
    "20_meta_unclosed_bracket.txt": (
        "nb_drones: 1\nstart_hub: S 0 0 [color=red\nend_hub: E 1 0\nconnection: S-E\n",
        "expected a metadata block"),
    "21_meta_no_equals.txt": (
        "nb_drones: 1\nstart_hub: S 0 0 [color red]\nend_hub: E 1 0\nconnection: S-E\n",
        "must be written 'key=value'"),
    "22_meta_empty_key.txt": (
        "nb_drones: 1\nstart_hub: S 0 0 [=red]\nend_hub: E 1 0\nconnection: S-E\n",
        "has an empty key"),
    "23_meta_empty_value.txt": (
        "nb_drones: 1\nstart_hub: S 0 0 [color=]\nend_hub: E 1 0\nconnection: S-E\n",
        "has an empty value"),
    "24_meta_duplicate_key.txt": (
        "nb_drones: 1\nstart_hub: S 0 0 [color=red color=blue]\nend_hub: E 1 0\nconnection: S-E\n",
        "given more than once"),
    "25_meta_unknown_key.txt": (
        "nb_drones: 1\nstart_hub: S 0 0 [banana=yellow]\nend_hub: E 1 0\nconnection: S-E\n",
        "unknown metadata key"),
    "26_meta_nested_brackets.txt": (
        "nb_drones: 1\nstart_hub: S 0 0 [[color=red]]\nend_hub: E 1 0\nconnection: S-E\n",
        "single '[...]' group"),
    "27_meta_invalid_zone_type.txt": (
        "nb_drones: 1\nstart_hub: S 0 0 [zone=weird]\nend_hub: E 1 0\nconnection: S-E\n",
        "invalid zone type"),
    "28_meta_max_drones_zero.txt": (
        "nb_drones: 1\nstart_hub: S 0 0\nend_hub: E 1 0\nhub: A 0 1 [max_drones=0]\nconnection: S-A\nconnection: A-E\n",
        "max_drones must be a positive integer"),
    "29_meta_max_link_zero.txt": (
        "nb_drones: 1\nstart_hub: S 0 0\nend_hub: E 1 0\nconnection: S-E [max_link_capacity=0]\n",
        "max_link_capacity must be a positive integer"),

    # ---------- Category 5: graph validation ----------
    "30_duplicate_zone_name.txt": (
        "nb_drones: 1\nstart_hub: S 0 0\nhub: A 1 0\nhub: A 2 0\nend_hub: E 3 0\nconnection: S-A\nconnection: A-E\n",
        "duplicate zone name"),
    "31_duplicate_start_hub.txt": (
        "nb_drones: 1\nstart_hub: S 0 0\nstart_hub: S2 1 0\nend_hub: E 2 0\nconnection: S-E\n",
        "duplicate 'start_hub:'"),
    "32_duplicate_end_hub.txt": (
        "nb_drones: 1\nstart_hub: S 0 0\nend_hub: E 1 0\nend_hub: E2 2 0\nconnection: S-E\n",
        "duplicate 'end_hub:'"),
    "33_missing_start_hub.txt": (
        "nb_drones: 1\nhub: A 0 0\nend_hub: E 1 0\nconnection: A-E\n",
        "missing 'start_hub:'"),
    "34_missing_end_hub.txt": (
        "nb_drones: 1\nstart_hub: S 0 0\nhub: A 1 0\nconnection: S-A\n",
        "missing 'end_hub:'"),
    "35_undefined_endpoint.txt": (
        "nb_drones: 1\nstart_hub: S 0 0\nend_hub: E 1 0\nconnection: S-X\n",
        "is not a defined zone"),
    "36_typo_suggestion.txt": (
        "nb_drones: 1\nstart_hub: S 0 0\nhub: hub 1 0\nend_hub: E 2 0\nconnection: S-hub\nconnection: hubb-E\n",
        "did you mean"),
    "37_duplicate_connection_same.txt": (
        "nb_drones: 1\nstart_hub: S 0 0\nend_hub: E 1 0\nconnection: S-E\nconnection: S-E\n",
        "was already declared"),
    "38_duplicate_connection_reverse.txt": (
        "nb_drones: 1\nstart_hub: S 0 0\nhub: A 0 1\nend_hub: E 1 0\nconnection: S-A\nconnection: A-S\nconnection: A-E\n",
        "was already declared"),
    "39_connection_no_dash.txt": (
        "nb_drones: 1\nstart_hub: S 0 0\nend_hub: E 1 0\nconnection: SE\n",
        "expected '<zone1>-<zone2>'"),
    "40_connection_three_zones.txt": (
        "nb_drones: 1\nstart_hub: S 0 0\nhub: A 0 1\nend_hub: E 1 0\nconnection: S-A-E\n",
        "expected exactly two zone names"),

    # ---------- Category 6: sneak attacks ----------
    "41_leading_dash.txt": (
        "nb_drones: 1\nstart_hub: S 0 0\nend_hub: E 1 0\nconnection: -S\n",
        "missing its first zone name"),
    "42_trailing_dash.txt": (
        "nb_drones: 1\nstart_hub: S 0 0\nend_hub: E 1 0\nconnection: S-\n",
        "missing its second zone name"),
    "43_comment_everywhere.txt": (
        "# comment\nnb_drones: 1 # inline\nstart_hub: S 0 0 # start\nend_hub: E 1 0\nconnection: S-E\n",
        None),
    "44_only_comments.txt": (
        "# nothing here\n# just comments\n",
        "missing 'nb_drones:'"),
    "45_blank_lines.txt": (
        "\nnb_drones: 1\n\nstart_hub: S 0 0\n\nend_hub: E 1 0\n\nconnection: S-E\n\n",
        None),
    "48_start_hub_zone_blocked.txt": (
        "nb_drones: 1\nstart_hub: S 0 0 [zone=blocked]\nend_hub: E 1 0\nconnection: S-E\n",
        None),
    "49_start_hub_max_drones.txt": (
        "nb_drones: 1\nstart_hub: S 0 0 [max_drones=3]\nend_hub: E 1 0\nconnection: S-E\n",
        None),
    "50_priority_zone.txt": (
        "nb_drones: 1\nstart_hub: S 0 0\nhub: P 1 0 [zone=priority]\nend_hub: E 2 0\nconnection: S-P\nconnection: P-E\n",
        None),
    "51_restricted_zone.txt": (
        "nb_drones: 1\nstart_hub: S 0 0\nhub: R 1 0 [zone=restricted]\nend_hub: E 2 0\nconnection: S-R\nconnection: R-E\n",
        None),

    # ---------- combo attacks ----------
    "53_meta_space_in_value.txt": (
        "nb_drones: 1\nstart_hub: S 0 0 [color=dark red]\nend_hub: E 1 0\nconnection: S-E\n",
        "must be written 'key=value'"),
    "54_multiple_metadata_blocks.txt": (
        "nb_drones: 1\nstart_hub: S 0 0 [color=red] [zone=normal]\nend_hub: E 1 0\nconnection: S-E\n",
        "single '[...]' group"),
    "55_zone_name_with_space.txt": (
        "nb_drones: 1\nstart_hub: my zone 0 0\nend_hub: E 1 0\nconnection: S-E\n",
        "expected '<name> <x> <y>'"),
    "58_zero_coords.txt": (
        "nb_drones: 1\nstart_hub: S 0 0\nend_hub: E 0 0\nconnection: S-E\n",
        None),
    "59_huge_coords.txt": (
        "nb_drones: 1\nstart_hub: S 99999999999 99999999999\nend_hub: E 1 0\nconnection: S-E\n",
        None),
    "60_only_whitespace.txt": (
        "   \n\t\n  \n",
        "missing 'nb_drones:'"),
}


def run_one(path: Path, expected: str | None) -> tuple[bool, str]:
    """Run main.py on one file. Return (passed, message)."""
    try:
        result = subprocess.run(
            [sys.executable, MAIN, str(path)],
            capture_output=True, text=True, timeout=10,
        )
    except subprocess.TimeoutExpired:
        return False, "TIMEOUT (possible infinite loop)"

    combined = result.stdout + result.stderr

    if expected is None:
        # Should succeed
        if result.returncode == 0:
            return True, "OK (parsed and ran)"
        return False, f"expected success, got rc={result.returncode}: {combined.strip()[:200]}"

    # Should fail with expected substring
    if expected in combined:
        return True, f"OK (matched: {expected!r})"
    return False, (f"expected {expected!r} in output, "
                   f"got rc={result.returncode}: {combined.strip()[:200]}")


def main() -> int:
    if not Path(MAIN).exists():
        print(f"ERROR: {MAIN} not found. Run from the project root.")
        return 2

    if TESTS_DIR.exists():
        shutil.rmtree(TESTS_DIR)
    TESTS_DIR.mkdir(parents=True)

    passed = 0
    failed: list[tuple[str, str]] = []

    for name, (content, expected) in TESTS.items():
        path = TESTS_DIR / name
        path.write_text(content)

        ok, msg = run_one(path, expected)
        status = "\033[32mPASS\033[0m" if ok else "\033[31mFAIL\033[0m"
        print(f"  {status}  {name:45s}  {msg}")

        if ok:
            passed += 1
        else:
            failed.append((name, msg))

    total = len(TESTS)
    print()
    print(f"{'=' * 60}")
    print(f"Result: {passed}/{total} passed")
    if failed:
        print()
        print("Failures:")
        for name, msg in failed:
            print(f"  - {name}: {msg}")
    print(f"{'=' * 60}")

    return 0 if not failed else 1


if __name__ == "__main__":
    sys.exit(main())
