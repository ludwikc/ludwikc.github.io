"""Renderer-independent eligibility for a single parsed publication marker."""

from enum import Enum

MISSING = object()


class Decision(Enum):
    """Stable machine codes. Only explicit consent is affirmative."""

    OPTED_IN = "opted_in"
    OPTED_OUT = "opted_out"
    MISSING = "missing_publish"
    INVALID_PUBLISH = "invalid_publish"
    INVALID_METADATA = "invalid_metadata"
    ANCESTOR_DENIED = "ancestor_denied"
    AUTHORIZATION_REQUIRED = "authorization_required"

    @property
    def allowed(self) -> bool:
        return self is Decision.OPTED_IN

    def __bool__(self) -> bool:
        return self.allowed

    def with_authorization(self, authorized: bool) -> "Decision":
        """An external gate may narrow eligibility, never expand it."""
        if self.allowed and authorized is not True:
            return Decision.AUTHORIZATION_REQUIRED
        return self

    def as_dict(self) -> dict[str, bool | str]:
        return {"allowed": self.allowed, "reason": self.value}


def decide_publication(
    publish: object = MISSING, *, metadata_valid: bool, ancestor_denied: bool
) -> Decision:
    """Check trusted context first. Never coerce an untrusted marker to bool."""
    if ancestor_denied is not False:
        return Decision.ANCESTOR_DENIED
    if metadata_valid is not True:
        return Decision.INVALID_METADATA
    if publish is MISSING:
        return Decision.MISSING
    if publish is True:
        return Decision.OPTED_IN
    if publish is False:
        return Decision.OPTED_OUT
    return Decision.INVALID_PUBLISH
