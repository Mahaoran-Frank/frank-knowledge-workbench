from dataclasses import dataclass
import re


HEADING_PATTERN = re.compile(r"^(#{1,6})[ \t]+(.+?)\s*$")
FENCE_PATTERN = re.compile(r"^\s*(```+|~~~+)")


@dataclass(frozen=True)
class MarkdownSection:
    key: str
    title: str
    level: int
    start_line: int
    end_line: int

    @property
    def label(self) -> str:
        prefix = "↳ " * max(0, self.level - 2)
        return f"{prefix}{self.title}"


def extract_markdown_sections(markdown: str) -> list[MarkdownSection]:
    """Find selectable H2-H6 sections while ignoring headings inside code fences."""
    lines = markdown.splitlines(keepends=True)
    headings: list[tuple[int, int, str]] = []
    active_fence = ""

    for line_index, line in enumerate(lines):
        fence_match = FENCE_PATTERN.match(line)
        if fence_match:
            marker = fence_match.group(1)
            marker_character = marker[0]
            if not active_fence:
                active_fence = marker_character
            elif active_fence == marker_character:
                active_fence = ""
            continue
        if active_fence:
            continue

        heading_match = HEADING_PATTERN.match(line.rstrip("\r\n"))
        if not heading_match:
            continue
        level = len(heading_match.group(1))
        if level < 2:
            continue
        title = heading_match.group(2).strip().rstrip("#").strip()
        if title:
            headings.append((line_index, level, title))

    sections: list[MarkdownSection] = []
    for heading_position, (start_line, level, title) in enumerate(headings):
        end_line = len(lines)
        for next_start, next_level, _ in headings[heading_position + 1 :]:
            if next_level <= level:
                end_line = next_start
                break
        sections.append(
            MarkdownSection(
                key=f"line-{start_line}-h{level}",
                title=title,
                level=level,
                start_line=start_line,
                end_line=end_line,
            )
        )
    return sections


def build_selected_context(
    markdown: str,
    sections: list[MarkdownSection],
    selected_keys: list[str],
) -> str:
    """Combine selected section ranges and remove overlap from parent/child choices."""
    if not selected_keys:
        return ""

    section_by_key = {section.key: section for section in sections}
    ranges = sorted(
        (
            (section_by_key[key].start_line, section_by_key[key].end_line)
            for key in selected_keys
            if key in section_by_key
        ),
        key=lambda item: item[0],
    )
    if not ranges:
        return ""

    merged_ranges: list[list[int]] = []
    for start_line, end_line in ranges:
        if not merged_ranges or start_line > merged_ranges[-1][1]:
            merged_ranges.append([start_line, end_line])
        else:
            merged_ranges[-1][1] = max(merged_ranges[-1][1], end_line)

    lines = markdown.splitlines(keepends=True)
    selected_parts = [
        "".join(lines[start_line:end_line]).strip()
        for start_line, end_line in merged_ranges
    ]
    return "\n\n".join(part for part in selected_parts if part).strip()
