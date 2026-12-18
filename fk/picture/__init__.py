"""fk.picture: a layout drawn as the game draws it (SPEC part 14).

- ``picture``  the ``picture`` call and ``fk picture`` (V1, V3-V9)
- ``viewer``   the viewer: a private game that shows no window and talks to no account or
               outside service, holding only the layout being drawn (V2)

A picture is a report: no step takes one as input, so reuse does not apply to pictures (V9).
"""
from .picture import Picture, picture

__all__ = ["Picture", "picture"]
