"""Public inputs to route planning."""

from dataclasses import dataclass, field

from .frontmatter import Note


@dataclass(frozen=True, slots=True)
class PublicDocument:
    source_id: str
    note: Note = field(repr=False)
    is_folder_note: bool = False
