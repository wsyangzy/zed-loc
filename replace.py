import argparse
import json
import re
from pathlib import Path, PurePosixPath


def normalize_source_strings(file_path, content):
    relative_path = PurePosixPath(file_path.replace("\\", "/"))
    if relative_path.parts and relative_path.parts[0].lower() == "zed":
        relative_path = PurePosixPath(*relative_path.parts[1:])

    normalization_count = 0
    if relative_path.as_posix() == "crates/diagnostics/src/items.rs":
        # Complete sentences let each language handle plurals without English suffixes.
        for count_name, noun in (("errors", "error"), ("warnings", "warning")):
            pattern = (
                rf'format!\(\s*"\{{{count_name}\}} {noun}\{{\}}",\s*'
                rf'if {count_name} == 1 \{{ "" \}} else \{{ "s" \}}\s*\)'
            )
            replacement = (
                f'if {count_name} == 1 {{ format!("{{{count_name}}} {noun}") }} '
                f'else {{ format!("{{{count_name}}} {noun}s") }}'
            )
            content, count = re.subn(pattern, lambda _: replacement, content)
            normalization_count += count
    elif relative_path.as_posix() == "crates/git_ui/src/conflict_view.rs":
        pattern = (
            r'format!\(\s*"Resolve Merge Conflict\{\} with Agent",\s*'
            r'if file_count == 1 \{ "" \} else \{ "s" \}\s*\)'
        )
        replacement = (
            '(if file_count == 1 { "Resolve Merge Conflict with Agent" } '
            'else { "Resolve Merge Conflicts with Agent" })'
        )
        content, count = re.subn(pattern, lambda _: replacement, content)
        normalization_count += count
        pattern = (
            r'format!\(\s*"Found \{\} \{\} across the codebase",\s*file_count,\s*'
            r'if file_count == 1 \{\s*"conflict"\s*\} '
            r'else \{\s*"conflicts"\s*\}\s*\)'
        )
        replacement = (
            '(if file_count == 1 { format!("Found {} conflict across the codebase", file_count) } '
            'else { format!("Found {} conflicts across the codebase", file_count) })'
        )
        content, count = re.subn(pattern, lambda _: replacement, content)
        normalization_count += count
    return content, normalization_count


def parse_arguments():
    parser = argparse.ArgumentParser(description="Apply a Zed translation file to a source checkout.")
    parser.add_argument(
        "translation",
        nargs="?",
        type=Path,
        default=Path("zh.json"),
        help="Translation JSON file (default: zh.json)",
    )
    parser.add_argument(
        "--zed-dir",
        type=Path,
        default=Path("zed"),
        help="Path to the Zed source checkout (default: zed)",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Report replacements without changing source files",
    )
    parser.add_argument(
        "--strict",
        action="store_true",
        help="Fail when a translation points to a missing source file",
    )
    return parser.parse_args()


def source_path_from_key(file_path, zed_directory):
    parts = PurePosixPath(file_path.replace("\\", "/")).parts
    if parts and parts[0].lower() == "zed":
        parts = parts[1:]
    return zed_directory.joinpath(*parts)


def apply_replacements(content, replacements):
    replacement_count = 0
    for original, new_value in replacements.items():
        if not new_value or original == new_value:
            continue

        pattern = re.compile(rf'"{re.escape(original)}"')
        replacement = json.dumps(new_value, ensure_ascii=False)
        content, count = pattern.subn(lambda _: replacement, content)
        replacement_count += count
    return content, replacement_count


def main():
    arguments = parse_arguments()
    zed_directory = arguments.zed_dir.expanduser().resolve()
    with arguments.translation.expanduser().open("r", encoding="utf-8") as json_file:
        json_data = json.load(json_file)

    missing_files = []
    changed_files = 0
    replacement_count = 0
    normalization_count = 0
    for file_path, replacements in json_data.items():
        source_path = source_path_from_key(file_path, zed_directory)
        if not source_path.is_file():
            missing_files.append(file_path)
            continue

        with source_path.open("r", encoding="utf-8", newline="") as source_file:
            content = source_file.read()
        prepared_content, file_normalizations = normalize_source_strings(file_path, content)
        updated_content, file_replacements = apply_replacements(prepared_content, replacements)
        replacement_count += file_replacements
        normalization_count += file_normalizations
        if updated_content != content:
            changed_files += 1
            if not arguments.dry_run:
                with source_path.open("w", encoding="utf-8", newline="") as source_file:
                    source_file.write(updated_content)

    action = "Would replace" if arguments.dry_run else "Replaced"
    print(f"{action} {replacement_count} strings in {changed_files} files")
    if normalization_count:
        print(f"Prepared {normalization_count} plural expressions for translation")
    if missing_files:
        print(f"Skipped {len(missing_files)} translation files that were not found under {zed_directory}")
        if arguments.strict:
            return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
